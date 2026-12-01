"""Read-only full audit of effective scores, including authorized recovery overlays."""
import collections,hashlib,json,math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from judge_contract import joint_metrics
from comparison_core import mean_metrics
ROOT=Path(__file__).resolve().parents[1];WORK=ROOT.parents[4]
EXP=WORK/'graduation-experiment-results/chapter2_retrieval';UP=EXP/'execution_updates'
def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
POINTER=read(EXP/'release/planning/formal_experiment.json');RUN=EXP/POINTER['output_root']
GOLD={x['id']:x for x in read(WORK/'graduation-datasets/chapter02_knowledge_qa/open/scoring/annotations.json')}
PROV={x['task_id']:WORK/x['source'] for x in read(EXP/read(EXP/'release/planning/effective_scoring_summary.json')['provenance'])}
OLDPACK={p['sample_id']:p for p in read(ROOT.parent/'calibration/calibration/packets.json')['samples']}
CURRENT_INDEX={r['task']['task_id']:r['files'] for r in read(EXP/'current/index.json')['tasks']}
def generation(t):
    return WORK/CURRENT_INDEX[t['task_id']]['answer']['path']
def scorepath(tid,j):
    return WORK/CURRENT_INDEX[tid][j]['path']
def one(t):
    tid=t['task_id'];gpath=generation(t);g=read(gpath);gold=GOLD[t['id']];criteria=[p['id'] for p in gold['required_points']];conditional=gold['labels']['condition_discrimination'];scores={};bindings={}
    assert g['task']==t
    assert g['status'] not in {'outcome_unknown','http_result_unknown','usage_unknown','deployment_halted','runner_error','model_identity_mismatch','in_flight'}
    for j in ('gpt_sol','deepseek_flash'):
        p=scorepath(tid,j);v=read(p)
        assert v['status']=='complete' and v['judge_id']==j and v['record']['judge_id']==j
        assert v['record']['sample_id']==v['sample_id']
        if 'answer_result_sha256' in v:assert v['answer_result_sha256']==sha(gpath)
        else:
            assert v['origin_protocol_adoption']=='unchanged_calibration'
            assert sha(WORK/v['adopted_from'])==v['adopted_sha256']
            old=OLDPACK[v['sample_id']];assert old['question_id']==t['id']
            if g['status']=='answered':assert old['answer']==g['answer']
            else:assert old['generation_failed']
        metrics=joint_metrics(v['record'],criteria,conditional,g['status']!='answered')
        assert metrics==v['metrics']
        assert all(type(metrics[k]) in (int,float) and math.isfinite(metrics[k]) for k in ('K','F','EAS_arith','EAS_geo','Strict'))
        assert not conditional or type(metrics['A']) in (int,float)
        scores[j]=v;bindings[j]={'path':p.relative_to(WORK).as_posix(),'sha256':sha(p)}
    mean=read(PROV[tid]);assert mean['metrics']==mean_metrics(*[scores[j]['metrics'] for j in ('gpt_sol','deepseek_flash')])
    for j in scores:assert mean['judges'][j]['result_sha256']==bindings[j]['sha256']
    return dict(task_id=tid,generation_source=gpath.relative_to(WORK).as_posix(),generation_sha256=sha(gpath),judges=bindings)
def main():
    tasks=[json.loads(x) for x in (EXP/'release/planning/tasks.jsonl').read_text('utf-8').splitlines()];tasks=[t for t in tasks if t['part']=='open']
    result=[];errors=[]
    def safe(t):
        try:return one(t)
        except Exception as e:return dict(task_id=t['task_id'],error=type(e).__name__+': '+str(e))
    with ThreadPoolExecutor(12) as pool:
        for v in pool.map(safe,tasks):
            (errors if 'error' in v else result).append(v)
            if (len(result)+len(errors))%3000==0:print('Audited',len(result)+len(errors),'errors',len(errors),flush=True)
    report=dict(tasks=len(tasks),verified_answers=len(result),verified_judge_records=len(result)*2,errors=errors,api_calls=0,source_precedence=['current_only'],sources=result)
    (ROOT/'administration/effective_full_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='sources'},ensure_ascii=False))
if __name__=='__main__':main()
