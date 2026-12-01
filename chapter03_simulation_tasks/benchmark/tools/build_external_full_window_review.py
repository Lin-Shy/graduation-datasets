"""Assemble original sources and independently recomputed complete native comparisons.

Configuration belongs to one exact attempt. Pending native output produces no scores.
This neither launches a solver nor admits a benchmark case.
"""
import base64, csv, datetime, hashlib, html, json, math, os, re
from collections import Counter
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

OUT=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
    digest=hashlib.sha256()
    with p.open('rb') as stream:
        while chunk:=stream.read(1024*1024):digest.update(chunk)
    return digest.hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def embed(p):return 'data:image/png;base64,'+base64.b64encode(p.read_bytes()).decode()
def link(p):return html.escape(os.path.relpath(p,OUT).replace('\\','/'),quote=True)
def verify_manifest(root,name,path_key='path'):
    manifest=read(root/name)
    for row in manifest['files']:
        p=(root/row[path_key]).resolve()
        assert p.is_relative_to(root.resolve()) and sha(p)==row['sha256'],row[path_key]
    return len(manifest['files'])
def main():
    cfg=read(OUT/'configuration.json');native=Path(cfg['native']);evidence=native/'evidence'
    required=['collection_receipt.json','evidence/run.json','evidence/terminal_archive_manifest.json',
              'review-output/review.json','review-output/output_manifest.json']
    if not all((native/name).is_file() for name in required):
        print(json.dumps({'state':'awaiting_verified_native_complete_collection','new_APE_MAPE':False,'result_files_written':[]}));return
    assert not(OUT/'index.html').exists() and not(OUT/'review_manifest.json').exists(),'Existing derived results refused'
    counts={}
    for source in cfg['source_manifests']:
        root=Path(source['root']);assert sha(root/source['manifest'])==source['manifest_sha256']
        counts[str(root)]=verify_manifest(root,source['manifest'],source.get('path_key','path'))
    counts['native_files']=verify_manifest(evidence,'terminal_archive_manifest.json')
    counts['frozen_review_outputs']=verify_manifest(native/'review-output','output_manifest.json')
    spec=read(evidence/'specification.json');comparison=spec['comparison'];receipt=read(evidence/'run.json')
    report=read(native/'review-output/review.json');collection=read(native/'collection_receipt.json')
    assert sha(evidence/'specification.json')==cfg['specification_sha256']==receipt['specification_sha256']==report['input_specification_sha256']
    assert receipt==read(evidence/'terminal_archive_manifest.json')['terminal_receipt']
    assert collection['physical_container_id']==cfg['physical_container_id']
    assert receipt['completed'] and not receipt.get('health_failure') and not receipt.get('stop_reason')
    assert all(command['exit_code']==0 for command in receipt['commands'])
    assert comparison['window_s']==cfg['window_s'] and comparison['pressure_baseline_Pa']==cfg['pressure_baseline_Pa']
    assert receipt['observed_time_s']==cfg['window_s'][1]
    assert comparison['required_sensors']==cfg['required_sensors']
    assert report['task_completion_pass'] and report['full_window_sensor_count']==len(cfg['required_sensors'])
    assert report['terminal_manifest_sha256']==sha(evidence/'terminal_archive_manifest.json')
    archives=list(native.glob('*-terminal.tar.gz'));assert len(archives)==1 and sha(archives[0])==collection['archive']['sha256']
    logfiles=list(evidence.glob('*-mpirun.log'));assert len(logfiles)==1
    text=logfiles[0].read_text(encoding='utf8');temps=[float(v) for v in re.findall(r'min\(T\):\s*([-+\deE.]+)',text)]
    assert temps and all(math.isfinite(v) and v>0 for v in temps)
    assert re.search(r'^End\s*$',text,re.M)
    assert not re.search(r'FOAM FATAL|\bnan\b|\b[+-]?inf(?:inity)?\b|^\s*(?:\[\d+\]\s*)?Floating point exception(?:\s|$)',text,re.I|re.M)
    assert any('Mesh OK' in p.read_text(encoding='utf8') for p in evidence.glob('*-checkMesh.log'))

    # Recompute every required output, including sensors without a usable reference.
    predictions={};sensor_checks={}
    expected_positions={row['sensor_id']:(row['native_wall_position_m'] if 'native_wall_position_m' in row else row['position_m'])
                        for row in (spec['sensors'] if 'sensors' in spec else spec['reference_rows'])}
    for sensor in cfg['required_sensors']:
        files=list((evidence/'run-case/postProcessing'/sensor).glob('*/p'));assert len(files)==1
        path=files[0];a=np.loadtxt(path,comments='#');assert a.ndim==2 and a.shape[1]==2 and np.isfinite(a).all()
        assert a[0,0]==0 and abs(a[-1,0]-cfg['window_s'][1])<=1e-10
        assert (np.diff(a[:,0])>=0).all() and (a[:,1]>0).all()
        duplicate=np.flatnonzero(np.diff(a[:,0])==0);assert all(a[i,1]==a[i+1,1] for i in duplicate)
        assert math.isclose(a[0,1],cfg['pressure_baseline_Pa'],abs_tol=1e-6)
        header=[]
        with path.open(encoding='utf8') as stream:
            for line in stream:
                if not line.startswith('#'):break
                header.append(line)
        match=re.search(r'^#\s*Probe\s+0\s+\(([^)]+)\)', ''.join(header),re.M)
        assert match,'Missing requested-coordinate header'
        position=list(map(float,match.group(1).split()));assert len(position)==3
        assert all(math.isclose(x,y,rel_tol=0,abs_tol=cfg['header_coordinate_absolute_tolerance_m']) for x,y in zip(position,expected_positions[sensor]))
        mask=(a[:,0]>=cfg['window_s'][0])&(a[:,0]<=cfg['window_s'][1])
        prediction=float(a[mask,1].max()-cfg['pressure_baseline_Pa'])
        predictions[sensor]=prediction
        sensor_checks[sensor]={'sample_rows':len(a),'first_time_s':float(a[0,0]),'last_time_s':float(a[-1,0]),
            'all_finite':True,'absolute_pressure_positive':True,'peak_Pa':prediction,
            'requested_position_from_header_m':position,'header_tolerance_m':cfg['header_coordinate_absolute_tolerance_m'],
            'path':str(path),'sha256':sha(path)}

    primary=cfg['primary_reference_csv'];csvpath=Path(primary['path']);assert sha(csvpath)==primary['sha256']
    original=list(csv.DictReader(csvpath.open(encoding='utf-8-sig')))
    reference_lookup={};excluded=[]
    for row in original:
        value=row[primary['value_column']]
        if not value:
            excluded.append(row[primary['sensor_column']]);continue
        trial=row[primary['trial_column']] if primary.get('trial_column') else primary['fixed_trial']
        key=(str(trial),row[primary['sensor_column']]);assert key not in reference_lookup
        reference_lookup[key]=float(value)*primary['value_to_Pa']
    assert sorted(excluded)==sorted(primary['expected_empty_reference_sensors'])
    fixed=comparison['reference_rows'];assert len(fixed)==cfg['fixed_reference_count']==len(report['rows'])==len(reference_lookup)
    rows=[];errors={}
    for reference,official in zip(fixed,report['rows']):
        trial,sensor=str(reference['trial']),reference['gauge'];value=float(reference['peak_pa'])
        assert value==reference_lookup[(trial,sensor)]>0
        assert str(official['trial'])==trial and official['sensor_id']==sensor
        prediction=predictions[sensor];ape=100*abs(prediction-value)/value
        for key,actual in [('reference_peak_Pa',value),('simulation_peak_Pa',prediction),('APE_percent',ape)]:
            assert math.isclose(official[key],actual,rel_tol=1e-12,abs_tol=1e-8),(trial,sensor,key)
        rows.append({'trial':trial,'sensor':sensor,'reference_peak_kPa':value/1000,'simulation_peak_kPa':prediction/1000,'APE_percent':ape})
        errors.setdefault(trial,[]).append(ape)
    assert {k:len(v) for k,v in errors.items()}==cfg['per_trial_denominators']
    mapes={k:math.fsum(v)/len(v) for k,v in errors.items()}
    for trial,value in mapes.items():assert math.isclose(value,report['per_trial_MAPE_percent'][trial],abs_tol=1e-10)
    pooled=math.fsum(row['APE_percent'] for row in rows)/cfg['fixed_reference_count']
    assert math.isclose(pooled,report['pooled_MAPE_percent'],abs_tol=1e-10)
    proof={'verified_at_UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'scope':'independent all-sample complete-window peaks and original fixed-reference checks; not scientific admission',
        'case_id':cfg['case_id'],'physical_container_id':cfg['physical_container_id'],
        'source_and_native_files_hash_verified':counts,'specification_sha256':cfg['specification_sha256'],
        'terminal_manifest_sha256':sha(evidence/'terminal_archive_manifest.json'),'archive_sha256':sha(archives[0]),
        'sensor_checks':sensor_checks,'all_fixed_rows':rows,'per_trial_MAPE_percent':mapes,'pooled_MAPE_percent':pooled,
        'required_sensor_count':len(predictions),'full_window_sensor_count':len(predictions),'fixed_APE_denominator':len(rows),
        'task_completion_pass':True,'agrees_with_frozen_scorer':True,
        'entire_native_log_health':{'sha256':sha(logfiles[0]),'Tmin_entries':len(temps),'minimum_logged_Tmin_K':min(temps),'all_positive_finite':True},
        'error_qualified':pooled<=30,'high_precision_band':pooled<=15,
        'model_match_approved':False,'Gold_approved':False,'human_admission_changed':False,
        'solver_input_reference_scoring_modified':False,'formal_DSH_score':False}
    save(OUT/'independent_recalculation.json',proof)
    for name,records in [('comparison.csv',rows),('sensor_predictions.csv',[{'sensor':sid,'peak_kPa':value/1000,'included_in_APE':sid not in excluded} for sid,value in predictions.items()])]:
        with (OUT/name).open('w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)
    plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':10,'axes.unicode_minus':False})
    fig,(a,b)=plt.subplots(1,2,figsize=(15,max(7,len(rows)*.37+2.2)),sharey=True,gridspec_kw={'width_ratios':[1.25,1]})
    yy=list(range(len(rows)));labels=[r['sensor']+' / 试验'+r['trial'] for r in rows]
    a.barh([y-.15 for y in yy],[r['reference_peak_kPa'] for r in rows],height=.28,color='#99aabc',label='固定实验参考')
    a.barh([y+.15 for y in yy],[r['simulation_peak_kPa'] for r in rows],height=.28,color='#237d99',label='本次完整仿真')
    a.set_yticks(yy,labels);a.invert_yaxis();a.set_xlabel('峰值超压 / kPa');a.legend(loc='lower right',frameon=False)
    maxape=max(r['APE_percent'] for r in rows);b.set_xlim(0,max(40,maxape*1.18))
    for y,row in zip(yy,rows):
        v=row['APE_percent'];b.barh(y,v,color='#237d99' if v<=15 else '#d69d46' if v<=30 else '#b84d42',height=.56)
        b.text(v+max(40,maxape)*.012,y,f'{v:.2f}%',va='center',fontsize=9)
    b.axvline(15,color='#237d99',ls='--',lw=1);b.axvline(30,color='#b84d42',ls='--',lw=1);b.set_xlabel('APE / %；虚线15%与30%')
    for ax in [a,b]:ax.grid(axis='x',alpha=.15);ax.set_axisbelow(True)
    fig.suptitle(f'{cfg["title"]} | 本次完整仿真\n{len(predictions)}/{len(predictions)}测点，固定{len(rows)}项；总体MAPE {pooled:.2f}%',fontsize=17,fontweight='bold')
    fig.text(.04,.02,'；'.join(f'试验{k} MAPE {v:.2f}%' for k,v in mapes.items())+'。任务完整性与模型匹配、人工入选分开判断。',fontsize=10)
    fig.tight_layout(rect=[0,.045,1,.94]);fig.savefig(OUT/'overview.png',dpi=160);plt.close(fig)
    conditions={'source':spec['source'],'geometry':spec.get('geometry',spec.get('mesh')),'initial_air':spec.get('initial_air'),
                'numerical_configuration':spec.get('numerical_configuration',spec.get('numerics'))}
    limit=spec.get('limitations',spec.get('predeclared_approximations',[]))
    table=''.join('<tr>'+''.join(f'<td>{html.escape(str(v))}</td>' for v in [r['trial'],r['sensor'],f"{r['reference_peak_kPa']:.6g}",f"{r['simulation_peak_kPa']:.6g}",f"{r['APE_percent']:.4f}"])+'</tr>' for r in rows)
    group_table=''.join(f'<tr><td>试验{k}</td><td>{len(errors[k])}</td><td>{v:.4f}%</td></tr>' for k,v in mapes.items())
    pages=''.join(f'<h3>{html.escape(item["label"])}</h3><img src="{embed(Path(item["path"]))}" alt="{html.escape(item["label"])}">' for item in cfg['primary_pages'])
    docs=' · '.join(f'<a href="{link(Path(item["path"]))}">{html.escape(item["label"])}</a>' for item in cfg['source_links'])
    native_links=''.join(f'<li><a href="{link(Path(record["path"]))}">{html.escape(sensor)} 原生压力文件（全部样本）</a></li>' for sensor,record in sensor_checks.items())
    mapping_rows=spec['sensors'] if 'sensors' in spec else spec['reference_rows']
    mapping_text=json.dumps(mapping_rows,ensure_ascii=False,indent=2)
    body=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>{html.escape(cfg['title'])} 完整审核</title><style>body{{max-width:1400px;margin:30px auto;padding:0 24px;color:#26364a;font:16px/1.7 system-ui}}img{{width:100%;height:auto}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #d4dce6;padding:7px;text-align:right}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#f1f5f9;padding:14px}}.note{{background:#fff0d8;padding:15px}}h1{{font-size:29px}}</style>
<h1>{html.escape(cfg['title'])}：原文、固定条件、全测点仿真和APE/MAPE</h1>
<p class="note">本页只对应指定独立尝试{html.escape(cfg['attempt_label'])}。原生正常完成，{len(predictions)}/{len(predictions)}必需测点覆盖完整{cfg['window_s'][1]*1000:g} ms；总体MAPE {pooled:.2f}%，{'达到误差合格档' if pooled<=30 else '未达到30%合格线'}。误差分档不批准模型匹配、人工入选或Gold，也不是正式DSH智能体成绩。</p>
<img src="{embed(OUT/'overview.png')}" alt="全部固定参考、仿真峰值和逐项APE">
<h2>固定分母与完整性</h2><table><tr><th>参考组</th><th>分母</th><th>MAPE</th></tr>{group_table}<tr><td>全部固定比较</td><td>{len(rows)}</td><td>{pooled:.4f}%</td></tr></table>
<p>{html.escape(cfg['comparison_note'])} 所有参考均非零；任何必需测点不完整都不能缩分母判成功。峰值采用完整窗口内全部原始样本最大值，再减环境基线{cfg['pressure_baseline_Pa']} Pa；不平移时间。到达时间和冲量未评分。</p>
<table><tr><th>试验</th><th>测点</th><th>参考/kPa</th><th>仿真/kPa</th><th>APE/%</th></tr>{table}</table>
<p><a href="comparison.csv">全部APE CSV</a> · <a href="sensor_predictions.csv">全部必需测点预测（含无参考点）</a> · <a href="independent_recalculation.json">独立复算与完整日志健康证据</a> · <a href="{link(native/'review-output/review.html')}">原冻结评分输出</a></p>
<h2>所有必需测点的完整数值时程</h2><p>绘图降采样保留各区间极值，仅用于呈现，不参与峰值或误差计算。没有匹配实验时程时不计算时程误差。</p><img src="{embed(native/'review-output/all_pressure_histories.png')}" alt="全部必需测点完整数值压力时程">
<h2>工况与测点映射</h2><pre>{html.escape(json.dumps(conditions,ensure_ascii=False,indent=2))}</pre><details><summary>逐点坐标与参考身份（原冻结记录）</summary><pre>{html.escape(mapping_text)}</pre></details>
<h2>原文关键页与全部来源</h2><p>{docs}</p>{pages}
<h2>原始数据与其他尝试</h2><p><a href="{link(archives[0])}">本次完整终态归档</a> · <a href="{link(evidence/'terminal_archive_manifest.json')}">逐文件SHA256</a> · <a href="{link(evidence/'run.json')}">原生运行收据</a> · <a href="{link(logfiles[0])}">完整原生日志</a> · <a href="{link(evidence/'specification.json')}">本次实际输入身份</a></p><ul>{native_links}</ul>
<p>{html.escape(cfg['attempts_note'])}</p><p>{' · '.join(f'<a href="{link(Path(item["path"]))}">{html.escape(item["label"])}</a>' for item in cfg['attempt_links'])}</p>
<h2>模型差异与人工审核边界</h2><ul>{''.join('<li>'+html.escape(str(v))+'</li>' for v in limit)}</ul><p>没有由低误差选择测点、试次、尝试或窗口；输入、原参考、冻结评分及人工状态均保持。助手独立复算是计算核验，不是独立人评。</p></html>'''
    for target in re.findall(r'href="([^"]+)"',body):assert (OUT/html.unescape(target)).resolve().exists(),target
    (OUT/'index.html').write_text(body,encoding='utf8')
    (OUT/'README.md').write_text('# 完整原文与仿真审核\n\n[完整审核页](index.html)已完成固定全窗口复算，所有必需测点交齐。总体MAPE '+f'{pooled:.6f}%'+
        '，逐试验分别为'+str(mapes)+'。全部APE、原始文件和来源均留存；模型匹配、人工入选与Gold仍待负责人审核，不是正式DSH成绩。\n',encoding='utf8')
    save(OUT/'review_manifest.json',{'specification_sha256':cfg['specification_sha256'],
        'native_terminal_manifest_sha256':sha(evidence/'terminal_archive_manifest.json'),
        'files':[{'path':p.name,'sha256':sha(p)} for p in sorted(OUT.iterdir()) if p.is_file() and p.name!='review_manifest.json']})
    print(json.dumps({'output':str(OUT/'index.html'),'task_completion_pass':True,'pooled_MAPE_percent':pooled,'per_trial_MAPE_percent':mapes,'Gold_approved':False}))
if __name__=='__main__':main()
