"""Offline workbench and auditable pixel -> SI extraction for R3 figures.

python tools/digitize_experiment.py workbench --output <private>/workbench.html
python tools/digitize_experiment.py extract --image figure.png \
  --calibration calibration.json --points picked_points.csv \
  --metadata source_metadata.json --output <new-private-directory>

All numerical points come from supplied picks. A new output directory is
required; an existing extraction is never silently replaced.
"""
from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluator.digitization import (map_pixels, extraction_uncertainty, classify_quality,
                                    table_crosscheck, curve_summary)
from evaluator.task_loader import sha256, dump


def render(image_path, points, calibration, rows, output):
    from PIL import Image, ImageDraw
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    img = Image.open(image_path).convert('RGB')
    draw = ImageDraw.Draw(img)
    for axis, vertical in [('x_axis', False), ('y_axis', True)]:
        for a in calibration[axis]['anchors']:
            x, y = (calibration['plot_bounds_px'][0], a['pixel']) if vertical else (a['pixel'], calibration['plot_bounds_px'][3])
            draw.ellipse((x-5, y-5, x+5, y+5), outline='blue', width=2)
            draw.text((x+6, y+3), str(a['value']), fill='blue')
    for region in calibration.get('excluded_regions', []):
        draw.rectangle(region['bounds_px'], outline='orange', width=2)
    for p in points:
        x, y = p['x_px'], p['y_px']
        draw.ellipse((x-2, y-2, x+2, y+2), outline='red', width=1)
    img.save(output/'digitization_overlay.png')
    fig, ax = plt.subplots(figsize=(9, 4))
    for segment in dict.fromkeys(r['segment_id'] for r in rows):
        values = [r for r in rows if r['segment_id'] == segment]
        ax.plot([r['time_s'] for r in values], [r['pressure_pa'] for r in values], '.-', markersize=2)
    ax.set(xlabel='Published figure time (s)', ylabel='Published figure pressure (Pa)',
           title='R3 figure extraction: ' + rows[0]['sensor_id'] + ' (independent review pending)')
    ax.grid(alpha=.2)
    fig.tight_layout()
    fig.savefig(output/'digitized_curve_review.png', dpi=180)
    plt.close(fig)


def extract(args):
    calibration = json.loads(args.calibration.read_text(encoding='utf-8-sig'))
    meta = json.loads(args.metadata.read_text(encoding='utf-8-sig'))
    expected_image = calibration.get('source_image_sha256', meta.get('source_image_sha256'))
    if not expected_image or expected_image != sha256(args.image):
        raise ValueError('calibration_source_image_hash_missing_or_mismatched')
    with args.points.open(encoding='utf-8-sig', newline='') as f:
        points = list(csv.DictReader(f))
    for p in points:
        for key in ('x_px', 'y_px'):
            p[key] = float(p[key])
    rows, models = map_pixels(calibration, points, meta['sensor_id'], meta['curve_id'])
    uncertainty = extraction_uncertainty(models, rows, line_width_px=meta['line_width_px'], localization_px=meta['localization_px'])
    quality = {'quality_status': classify_quality(models=models, uncertainty=uncertainty,
                       policy=meta.get('extraction_quality_policy'), repeated=False),
               'uncertainty': uncertainty, 'models': models,
               'repeat_trace': {'status': 'pending', 'reason': 'independent_repeated_picks_not_supplied'},
               'human_review': {'status': 'pending', 'reviewer': None},
               'formal_scoring_eligible': False,
               'physical_match': meta.get('physical_match', {'status': 'pending'}),
               'pressure_basis': meta.get('pressure_basis', {'status': 'pending'}),
               'time_basis': meta.get('time_basis', {'status': 'pending'}),
               'summary': curve_summary(rows)}
    if meta.get('table_peak_pa') is not None:
        quality['table_crosscheck'] = table_crosscheck(rows, meta['table_peak_pa'], meta['table_crosscheck_tolerance_pa'])
    # No files written until calibration, identity and bounds checks succeeded.
    args.output.mkdir(parents=True, exist_ok=False)
    image_name = 'source_figure' + args.image.suffix.lower()
    for source, name in [(args.image, image_name), (args.calibration, 'calibration.json'),
                         (args.points, 'picked_points.csv'), (args.metadata, 'source_metadata.json')]:
        shutil.copyfile(source, args.output/name)
    with (args.output/'digitized_curve.csv').open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=['time', 'pressure', 'time_unit', 'pressure_unit',
                        'sensor_id', 'source_figure', 'extraction_method', 'curve_id', 'segment_id'])
        writer.writeheader()
        for r in rows:
            writer.writerow({'time': r['time_s'], 'pressure': r['pressure_pa'], 'time_unit': 's',
                'pressure_unit': 'Pa', 'sensor_id': r['sensor_id'], 'source_figure': meta['source_figure'],
                'extraction_method': meta['extraction_method'], 'curve_id': r['curve_id'], 'segment_id': r['segment_id']})
    render(args.image, points, calibration, rows, args.output)
    dump(args.output/'digitization_quality.json', quality)
    roles = {image_name: 'source_image', 'calibration.json': 'calibration', 'picked_points.csv': 'picked_points',
             'digitized_curve.csv': 'digitized_csv', 'digitization_overlay.png': 'overlay'}
    files = [{'path': p.name, 'sha256': sha256(p), 'role': roles.get(p.name, 'supporting_evidence')}
             for p in sorted(args.output.iterdir()) if p.is_file()]
    dump(args.output/'extraction_provenance.json', {'data_tier': 'R3', 'created_utc': datetime.now(timezone.utc).isoformat(),
         'command': sys.argv, 'files': files, 'tools': [{'path': str(Path(__file__).resolve()), 'sha256': sha256(Path(__file__))},
                          {'path': str(ROOT/'evaluator/digitization.py'), 'sha256': sha256(ROOT/'evaluator/digitization.py')}],
         'raw_instrument_record': False, 'redistribution_policy': meta.get('redistribution_policy', 'private_review_only_source_license_not_assumed'),
         'human_approval': None})
    print(json.dumps({'output': str(args.output), 'points': len(rows), 'quality': quality['quality_status'],
                      'formal_scoring_eligible': False}))


WORKBENCH = r'''<!doctype html><html lang="en"><meta charset="utf-8">
<title>Experimental figure digitization — private review workbench</title>
<style>body{font:15px system-ui;margin:22px;color:#172b3c;background:#f4f7fa}header,aside{background:white;padding:16px;border:1px solid #ccd7e0;border-radius:8px;margin-bottom:12px}button,input,select{padding:7px;margin:4px}canvas{max-width:100%;height:auto;background:white;cursor:crosshair;border:1px solid #abc}label{display:inline-block}#status{white-space:pre-wrap}small{display:block;color:#526675}button{cursor:pointer}details{margin:10px 0}</style>
<header><h2>Experimental figure digitization</h2>
<p>Load a legally obtained figure. Confirm its experimental curve identity and tick values before selecting points. All coordinates use original image pixels. No network requests are made.</p>
<label>Figure <input id="image" type="file" accept="image/*"></label>
<label>Load saved session <input id="load" type="file" accept=".json"></label>
<label>Sensor <input id="sensor" value=""></label><label>Curve identity <input id="curve" value=""></label>
<label>Mode <select id="mode"><option value="point">Experimental curve point</option><option value="x">X tick anchor</option><option value="y">Y tick anchor</option><option value="bounds">Plot bounds (two corners)</option><option value="mask">Excluded region (two corners)</option></select></label>
<label>Tick value / mask reason <input id="value"></label>
<label>X scale <select id="xs"><option>linear</option><option>log10</option></select></label>
<label>X unit <select id="xu"><option>ms</option><option>s</option><option>us</option></select></label>
<label>Y scale <select id="ys"><option>linear</option><option>log10</option></select></label>
<label>Y unit <select id="yu"><option>kPa</option><option>Pa</option><option>MPa</option><option>bar</option><option>psi</option></select></label>
<label>Anchor residual limit (px)<input id="residual" type="number" value="1" min="0" step="0.1"></label>
<label>Segment <input id="segment" type="number" value="0" min="0"></label>
<button id="undo">Undo last operation</button><button id="download">Save session JSON</button><button id="csv">Save picked_points.csv</button><button id="calibration">Save calibration.json</button>
<details><summary>Review procedure and required records</summary>
<ol><li>Record paper, DOI, page, figure, experimental condition, pressure definition, sensor position/orientation, time basis and source hash in source_metadata.json.</li>
<li>Choose two opposite plot corners in Bounds mode. Select at least two labelled ticks for each axis; use a third tick for an independent residual check. Do not assume zero origin.</li>
<li>Select only the visible experimental line. For a hidden region, draw an exclusion rectangle and start a new segment after the gap. Do not reconstruct hidden peaks.</li>
<li>Save session, calibration and CSV. Record line width and localization error. A second operator must independently trace critical peaks and arrival regions with a new session.</li>
<li>Run the Python extractor to generate the SI CSV, overlay, curve review and hash manifest. Human scientific approval is recorded separately.</li></ol>
<small>Typing a sensor name does not establish physical matching. Exported data remain pending review. Workbench residual tolerance is a calibration setting, not a CFD acceptance threshold.</small></details>
<div id="status">Load a figure to begin.</div></header><canvas id="canvas"></canvas>
<script>
const el=id=>document.getElementById(id), cv=el('canvas'),ctx=cv.getContext('2d'); let img=new Image(), history=[], pending=null;
let state={schema_version:1, image:{}, x_axis:{anchors:[]},y_axis:{anchors:[]},points:[],excluded_regions:[],review:{status:'pending',reviewer:null}};
const download=(name,body,type)=>{let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([body],{type}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)};
function settings(){state.sensor_id=el('sensor').value.trim();state.curve_id=el('curve').value.trim();state.x_axis.scale=el('xs').value;state.y_axis.scale=el('ys').value;state.x_axis.unit=el('xu').value;state.y_axis.unit=el('yu').value;state.x_axis.max_residual_px=state.y_axis.max_residual_px=Number(el('residual').value);return state}
function paint(){ctx.clearRect(0,0,cv.width,cv.height);if(img.complete&&img.naturalWidth)ctx.drawImage(img,0,0);ctx.lineWidth=Math.max(1,cv.width/1000);ctx.strokeStyle='orange';for(let m of state.excluded_regions){let [l,t,r,b]=m.bounds_px;ctx.strokeRect(l,t,r-l,b-t)}ctx.strokeStyle='blue';if(state.plot_bounds_px){let [l,t,r,b]=state.plot_bounds_px;ctx.strokeRect(l,t,r-l,b-t)}for(let a of state.x_axis.anchors){ctx.beginPath();ctx.arc(a.pixel,state.plot_bounds_px?.[3]??cv.height-8,4,0,7);ctx.stroke()}for(let a of state.y_axis.anchors){ctx.beginPath();ctx.arc(state.plot_bounds_px?.[0]??8,a.pixel,4,0,7);ctx.stroke()}ctx.fillStyle='red';for(let p of state.points){ctx.beginPath();ctx.arc(p.x_px,p.y_px,2.5,0,7);ctx.fill()}el('status').textContent=`${state.image.name??''}  ${cv.width} × ${cv.height} px | x anchors ${state.x_axis.anchors.length}, y anchors ${state.y_axis.anchors.length}, points ${state.points.length}, exclusions ${state.excluded_regions.length}\nReview: pending. ${pending?'Select the opposite corner.':''}`}
el('image').onchange=async e=>{let f=e.target.files[0];if(!f)return;let bytes=await f.arrayBuffer(),hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(v=>v.toString(16).padStart(2,'0')).join('');if(state.image.sha256&&state.image.sha256!==hash){el('status').textContent='Source hash mismatch. Open a new workbench for a different figure.';return}state.image={name:f.name,sha256:hash};img.onload=()=>{cv.width=img.naturalWidth;cv.height=img.naturalHeight;state.image.width_px=cv.width;state.image.height_px=cv.height;paint()};img.src=URL.createObjectURL(f)};
cv.onclick=e=>{if(!img.src)return;settings();let rect=cv.getBoundingClientRect(),x=(e.clientX-rect.left)*cv.width/rect.width,y=(e.clientY-rect.top)*cv.height/rect.height,mode=el('mode').value;
if(mode==='point'&&(!state.sensor_id||!state.curve_id)){el('status').textContent='Confirm sensor and experimental curve identity before picking.';return}
if(mode==='x'||mode==='y'){let v=Number(el('value').value);if(el('value').value.trim()===''||!Number.isFinite(v)){el('status').textContent='Enter the physical tick value.';return}history.push(JSON.stringify(state));state[mode+'_axis'].anchors.push({pixel:mode==='x'?x:y,value:v})}
else if(mode==='bounds'||mode==='mask'){if(!pending){pending=[x,y];paint();return}if(mode==='mask'&&!el('value').value.trim()){el('status').textContent='Enter the reason for excluding this region.';return}history.push(JSON.stringify(state));let box=[Math.min(x,pending[0]),Math.min(y,pending[1]),Math.max(x,pending[0]),Math.max(y,pending[1])];if(mode==='bounds')state.plot_bounds_px=box;else state.excluded_regions.push({bounds_px:box,reason:el('value').value.trim()});pending=null}
else{history.push(JSON.stringify(state));state.points.push({x_px:x,y_px:y,sensor_id:state.sensor_id,curve_id:state.curve_id,curve_kind:'experimental',segment_id:el('segment').value,status:'visible'})}paint()};
el('mode').onchange=()=>{pending=null;paint()};el('undo').onclick=()=>{pending=null;if(history.length)state=JSON.parse(history.pop());paint()};
el('download').onclick=()=>download('digitization_session.json',JSON.stringify(settings(),null,2),'application/json');
el('calibration').onclick=()=>{settings();download('calibration.json',JSON.stringify({source_image_sha256:state.image.sha256,x_axis:state.x_axis,y_axis:state.y_axis,plot_bounds_px:state.plot_bounds_px,excluded_regions:state.excluded_regions},null,2),'application/json')};
el('csv').onclick=()=>{settings();let keys=['x_px','y_px','sensor_id','curve_id','curve_kind','segment_id','status'],q=v=>'"'+String(v??'').replaceAll('"','""')+'"';download('picked_points.csv',[keys.join(','),...state.points.map(p=>keys.map(k=>q(p[k])).join(','))].join('\n'),'text/csv')};
el('load').onchange=async e=>{try{let next=JSON.parse(await e.target.files[0].text());if(state.image.sha256&&next.image.sha256!==state.image.sha256)throw Error('Source image hash mismatch');history.push(JSON.stringify(state));state=next;el('sensor').value=state.sensor_id??'';el('curve').value=state.curve_id??'';for(let [id,v]of [['xs',state.x_axis.scale],['ys',state.y_axis.scale],['xu',state.x_axis.unit],['yu',state.y_axis.unit],['residual',state.x_axis.max_residual_px]])if(v!==undefined)el(id).value=v;paint()}catch(error){el('status').textContent=error.message}};
</script></html>'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest='command', required=True)
    work = commands.add_parser('workbench')
    work.add_argument('--output', type=Path, required=True)
    ex = commands.add_parser('extract')
    for key in ('image', 'calibration', 'points', 'metadata', 'output'):
        ex.add_argument('--'+key, type=Path, required=True)
    args = p.parse_args()
    if args.command == 'workbench':
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('x', encoding='utf8') as f:
            f.write(WORKBENCH)
        print(args.output)
    else:
        extract(args)


if __name__ == '__main__':
    main()
