"""Inspect independent author candidates without promoting official A04/A07."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from tools.check_reference_physics import inspect
from tools.round5_analyze_basic import table
OUT=ROOT/'references/review/round6/author-candidates';OUT.mkdir(exist_ok=True)
rows=[]
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
for task in ('A04','A07'):
    name=task+'-inspired-author-r6';base=ROOT/'references/runs/20261027-construction-r6';rp=base/(name+'-run.json')
    row={'candidate_id':name,'official_task_id':task,'official_task_replacement':False,'official_gold':False,'experimental_data':False,
        'scientific_eligibility':'blocked_by_common_C4_thermodynamics','eligible_for_dev_training':False,'construction_family':'author-c4-cartesian-20261022'}
    if not rp.exists() or not load(rp).get('completed_utc'):row['status']='not_yet_synchronized_ended_run';rows.append(row);continue
    run=load(rp);case=base/name;row.update(status='complete_declared_author_window' if run.get('solver_completed') else 'incomplete_author_window',
        target_s=run['target_time_s'],last_native_time_s=run.get('last_log_time_s'),run_receipt=proof(rp))
    if (case/'constant/polyMesh/points').exists():
        p=OUT/(name+'-source-geometry.json');physics=inspect(case,output_path=p);row['source_geometry_evidence']=proof(p)
        row['source_geometry_checks']=physics.get('checks',{});row['actual_source']=physics.get('source_resolution',{})
    for label in ('minimumHistory','maximumHistory'):
        p=case/'postProcessing'/label/'0/volFieldValue.dat'
        if p.exists():
            a=table(p);row[label]={'first_time_s':a[0][0],'last_time_s':a[-1][0],'min_T_K':min(r[3] for r in a),'max_T_K':max(r[3] for r in a),'file':proof(p)}
    audit=base/(name+'-audit.json')
    if audit.exists():row['native_sensor_checks']=load(audit).get('sensors',[]);row['engineering_audit']=proof(audit)
    row['scope']='Declared5ms(A04)/1.5ms(A07) windows retained. Complete author runs remain private construction candidates and do not increase the30-task Gold count or become experimental references.'
    dump(OUT/(task+'.json'),row);rows.append(row)
dump(OUT/'index.json',{'candidates':rows,'official_gold_added':0,'formal_experiment_assets_added':0})
print('ended author candidates',sum('run_receipt' in r for r in rows))
