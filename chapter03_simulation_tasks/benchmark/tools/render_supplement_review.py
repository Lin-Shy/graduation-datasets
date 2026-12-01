"""Render verified terminal evidence; never admit a case or invent missing errors."""
import argparse,base64,csv,hashlib,html,importlib.util,json,math
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'case_reviews'))
from review_plot_style import EXPERIMENT, NATIVE, NATIVE_STYLE, REFERENCE_ALPHA

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while chunk:=f.read(1024*1024):h.update(chunk)
    return h.hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def fmt(v,precision=2):return '不可评价' if v is None else f'{v:.{precision}f}'

def render(inputs,evidence,out):
    inputs=inputs.resolve();evidence=evidence.resolve();out=out.resolve()
    assert not out.exists(),'Existing review output refused'
    spec=read(inputs/'specification.json');archived_spec=read(evidence/'specification.json')
    assert spec==archived_spec,'Archive and fixed input specifications differ'
    manifest=read(evidence/'terminal_archive_manifest.json')
    assert manifest['case_id']==spec['case_id']
    for row in manifest['files']:
        f=(evidence/row['path']).resolve();assert f.is_relative_to(evidence)
        assert digest(f)==row['sha256'],f
    receipt=read(evidence/'run.json');assert receipt.get('finished_at')
    assert receipt['specification_sha256']==digest(inputs/'specification.json')
    for row in spec['package_code']:
        assert digest(inputs/row['path'])==row['sha256'],row['path']
    scorer=inputs/'score_reference_supplement.py'
    module_spec=importlib.util.spec_from_file_location('fixed_scorer',scorer)
    module=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(module)
    result=module.analyze(evidence,evidence/'run-case')
    archived=read(evidence/'diagnostics/peak_comparison.json')
    # Paths differ after collection; all numerical rows and completion decisions must agree.
    for key in ['case_id','status','rows','predictions','full_window_all_sensors','fixed_APE_denominator','pooled_MAPE_percent','per_trial_MAPE_percent']:
        assert result[key]==archived[key],key
    out.mkdir(parents=True)
    rows=result['rows'];all_complete=result['full_window_all_sensors']
    complete=sum(p['complete'] for p in result['predictions'].values())
    mape=result['pooled_MAPE_percent']
    pooled_reason=result.get('pooled_MAPE_not_defined_reason')
    mape_display='不合并，见分组MAPE' if pooled_reason else fmt(mape)+('%' if mape is not None else '')
    report={'case_id':spec['case_id'],'source':'collected_native_terminal_evidence',
        'required_sensor_count':len(result['required_sensors']),'full_window_sensor_count':complete,
        'fixed_APE_denominator':result['fixed_APE_denominator'],'completed_receipt':receipt.get('completed'),
        'health_failure':receipt.get('health_failure'),'stop_reason':receipt.get('stop_reason'),
        'window_s':spec['comparison']['window_s'],'pressure_baseline_Pa':result['pressure_baseline_Pa'],
        'peak_metric_window_s':spec['comparison'].get('peak_metric_window_s',spec['comparison']['window_s']),
        'pooled_MAPE_percent':mape,'pooled_MAPE_not_defined_reason':pooled_reason,'per_trial_MAPE_percent':result['per_trial_MAPE_percent'],
        'per_group_error_band_only':{k:None if v is None else '≤15%较高精度档' if v<=15 else '≤30%误差合格档' if v<=30 else '>30%未达误差标准' for k,v in result['per_trial_MAPE_percent'].items()},
        'numerical_error_band_only':None if mape is None else '≤15%较高精度档' if mape<=15 else '≤30%误差合格档' if mape<=30 else '>30%未达误差标准',
        'task_completion_pass':bool(receipt.get('completed') and not receipt.get('health_failure') and all_complete),
        'model_match_approved':False,'Gold_approved':False,'human_admission_changed':False,
        'rows':rows,'input_specification_sha256':digest(inputs/'specification.json'),
        'terminal_manifest_sha256':digest(evidence/'terminal_archive_manifest.json'),'fixed_scorer_sha256':digest(scorer),
        'accuracy_scope':'conditional diagnostic under declared model assumptions, separate from task completion and human reference-matching approval'}
    save(out/'review.json',report)
    with (out/'peak_comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':10,'axes.unicode_minus':False})
    n=len(rows);fig,(a,b)=plt.subplots(1,2,figsize=(14,max(5,n*.34+2.1)),sharey=True,gridspec_kw={'width_ratios':[1.4,1]})
    labels=[r['sensor_id']+' / '+str(r['trial'])+(' / #'+str(r['source_trial']) if r.get('source_trial') is not None else '') for r in rows]
    yy=list(range(n))
    a.barh([y-.16 for y in yy], [r['reference_peak_Pa']/1000 for r in rows],
           height=.3, label='固定参考', color=EXPERIMENT, alpha=REFERENCE_ALPHA)
    for y,r in zip(yy,rows):
        if r['APE_percent'] is not None:
            a.barh(y+.16,r['simulation_peak_Pa']/1000,height=.3,color=NATIVE)
            v=r['APE_percent'];color='#267f9d' if v<=15 else '#daa148' if v<=30 else '#c24742'
            b.barh(y,v,height=.58,color=color);b.text(v+.3,y,f'{v:.2f}%',va='center',fontsize=9)
        else:b.text(.5,y,'不可评价',va='center',color='#7c8795')
    a.barh([],[],label='健康全窗口仿真',color=NATIVE);a.set_yticks(yy,labels);a.invert_yaxis()
    a.set_xlabel('峰值超压 / kPa');a.legend(loc='lower left',bbox_to_anchor=(0,1.01),ncol=2,frameon=False,fontsize=9);a.grid(axis='x',alpha=.2)
    b.set_xlabel('APE / %');b.grid(axis='x',alpha=.2);b.axvline(15,color='#267f9d',ls='--',lw=1);b.axvline(30,color='#c24742',ls='--',lw=1)
    max_ape=max((r['APE_percent'] for r in rows if r['APE_percent'] is not None),default=0);b.set_xlim(0,max(40,max_ape*1.25))
    means='；'.join(f'试次{k}：{fmt(v)}%' if v is not None else f'试次{k}：不可评价' for k,v in result['per_trial_MAPE_percent'].items())
    fig.suptitle(f'{spec["case_id"]}\n完整窗口 {complete}/{len(result["required_sensors"])} 点；固定比较行 {len(rows)}；总体 MAPE：{mape_display}',fontsize=14,fontweight='bold')
    fig.text(.5,.012,means+'\n误差分档不等于模型匹配、人工入选或 Gold 已批准。',ha='center',fontsize=9,color='#5e6d7d')
    fig.tight_layout(rect=[0,.06,1,.93]);fig.savefig(out/'peak_and_ape.png',dpi=160);plt.close(fig)
    sensors=result['required_sensors'];columns=min(5,len(sensors));nr=math.ceil(len(sensors)/columns)
    fig,axes=plt.subplots(nr,columns,figsize=(3.5*columns,2.5*nr),squeeze=False)
    for ax,sensor in zip(axes.flat,sensors):
        samples={}
        for f in sorted((evidence/'run-case/postProcessing'/sensor).glob('*/p')):
            for line in f.read_text().splitlines():
                if not line.strip() or line.lstrip().startswith('#'):continue
                try:values=[float(v) for v in line.split()]
                except ValueError:continue  # Fixed scorer retains malformed-row failures; plotting cannot erase them.
                if len(values)==2 and all(math.isfinite(v) for v in values):samples[values[0]]=values[1]
        data=sorted(samples.items());plotted=[]
        # Plot-only decimation retains both extrema in each chronological bin.
        stride=max(1,math.ceil(len(data)/2000))
        for i in range(0,len(data),stride):
            chunk=data[i:i+stride];plotted.extend(sorted(set([chunk[0],min(chunk,key=lambda v:v[1]),max(chunk,key=lambda v:v[1]),chunk[-1]])))
        if plotted:ax.plot([t*1000 for t,p in plotted],[(p-result['pressure_baseline_Pa'])/1000 for t,p in plotted],**NATIVE_STYLE)
        ax.set_title(sensor+(' / 全窗口' if result['predictions'][sensor]['complete'] else ' / 不完整'),fontsize=10)
        ax.set_xlim(*[t*1000 for t in report['window_s']]);ax.set_xlabel('时间 / ms');ax.set_ylabel('超压 / kPa');ax.grid(alpha=.2)
    for ax in list(axes.flat)[len(sensors):]:ax.axis('off')
    fig.suptitle('全部必需测点的原生压力记录；未平移时间。绘图降采样不参与峰值或误差计算。',fontsize=12)
    fig.tight_layout(rect=[0,0,1,.95]);fig.savefig(out/'all_pressure_histories.png',dpi=130);plt.close(fig)
    def embed(name):return 'data:image/png;base64,'+base64.b64encode((out/name).read_bytes()).decode()
    table=''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in [r['sensor_id'],str(r['trial'])+(' / #'+str(r['source_trial']) if r.get('source_trial') is not None else ''),fmt(r['reference_peak_Pa']/1000),fmt(None if r['APE_percent'] is None else r['simulation_peak_Pa']/1000),fmt(r['APE_percent'])])+'</tr>' for r in rows)
    limits=spec.get('limitations',spec.get('predeclared_approximations',[]))
    body=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>{html.escape(spec['case_id'])} 结果审核</title>
<style>body{{font:16px/1.65 system-ui,sans-serif;max-width:1250px;margin:30px auto;padding:0 24px;color:#24344a}}img{{width:100%;height:auto}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #d8dee8;padding:7px;text-align:right}}.note{{padding:14px;background:#fff2d9}}h1{{font-size:26px}}</style>
<h1>{html.escape(spec['case_id'])}：原生结果审核</h1><p class="note">本包是明确模型假设下的条件性诊断；未改变人工入选或Gold。误差和任务完成分开判断。</p>
<p>完整测点：{complete}/{len(sensors)}；固定比较行：{len(rows)}；总体MAPE：{mape_display}。任务完整性：{'通过' if report['task_completion_pass'] else '未通过'}。</p>
<p>分组MAPE：{html.escape(means)}。{html.escape(pooled_reason or '')}</p>
<p>必需交付窗口：{html.escape(str(report['window_s']))} s；峰值计算窗口：{html.escape(str(report['peak_metric_window_s']))} s；绝对静压减去 {report['pressure_baseline_Pa']} Pa。无事后时间平移。</p>
<img alt="参考峰值、仿真峰值与逐项APE" src="{embed('peak_and_ape.png')}"><table><tr><th>测点</th><th>试次</th><th>参考/kPa</th><th>仿真/kPa</th><th>APE/%</th></tr>{table}</table>
<img alt="全部必需测点原生压力" src="{embed('all_pressure_histories.png')}"><h2>模型差异和适用范围</h2><ul>{''.join('<li>'+html.escape(str(v))+'</li>' for v in limits)}</ul>
<p>来源绑定：输入SHA256 {report['input_specification_sha256']}；终态证据清单SHA256 {report['terminal_manifest_sha256']}。原文关键页与材料匹配记录保存在本case上级独立审核目录。</p></html>'''
    (out/'review.html').write_text(body,encoding='utf8')
    save(out/'output_manifest.json',{'files':[{'path':p.name,'sha256':digest(p)} for p in sorted(out.iterdir()) if p.is_file()],
        'input_manifest':report['terminal_manifest_sha256'],'renderer_sha256':digest(Path(__file__))})
    print(json.dumps({'case_id':spec['case_id'],'complete_sensors':complete,'fixed_APE_denominator':len(rows),'MAPE_percent':mape,'output':str(out)},ensure_ascii=False))
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();render(a.inputs,a.evidence,a.output)
