"""One-time, offline stratified random follow-up sample; never reads scores before selection."""
import ast, collections, hashlib, json, random, shutil
from pathlib import Path
from audit_effective import generation, scorepath

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parents[4]
DATA=WORK/'graduation-datasets/chapter02_knowledge_qa'
CODE=WORK/'PrincipiaBlastFoam-DSH/experiments/chapter2'
EXP=WORK/'graduation-experiment-results/chapter2_retrieval'
OLD=ROOT.parent/'calibration'
SEED='chapter2-post-calibration-validation-60-20261112-v1'
def read(p): return json.loads(p.read_text('utf-8'))
def sha(b): return hashlib.sha256(b).hexdigest()
def digest(x): return sha(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
def write(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf-8') as f: f.write(json.dumps(x,ensure_ascii=False,indent=2)+'\n')

def main():
    if (ROOT/'administration/sample_mapping.json').exists(): raise RuntimeError('Sampling already frozen')
    old=read(OLD/'administration/sample_mapping.json')
    excluded={r['task']['id'] for r in old['samples'] if r['phase']=='calibration'}
    selection=read(DATA/'open/review/selection.json')['items']
    tasks=[json.loads(s) for s in (EXP/'release/planning/tasks.jsonl').read_text('utf-8').splitlines()]
    candidates=[t for t in tasks if t['part']=='open' and t['id'] not in excluded]
    rng=random.Random(SEED); chosen=[]
    for cap in ('S0','S1','M0','M1'):
        ids=sorted(r['id'] for r in selection if r['capability']==cap and r['id'] not in excluded)
        rng.shuffle(ids); qids=ids+ rng.sample(ids,15-len(ids)); rng.shuffle(qids)
        models=['qwen3-8b']*5+['qwen3-14b']*5+['llama3.1-8b']*5; rng.shuffle(models)
        for qid,model in zip(qids,models):
            pool=sorted([t for t in candidates if t['id']==qid and t['model']==model and t not in chosen],key=lambda t:t['task_id'])
            chosen.append(rng.choice(pool))
    rng.shuffle(chosen)
    # Commit selection before reading answers, score values or statuses. No replacements.
    write(ROOT/'administration/selection_commitment.json',dict(seed=SEED,candidate_count=len(candidates),candidate_task_ids_sha256=digest(sorted(t['task_id'] for t in candidates)),excluded_question_ids=sorted(excluded),tasks=chosen))
    pointer=read(EXP/'release/planning/formal_experiment.json'); run=EXP/pointer['output_root']
    questions={q['id']:q for q in read(DATA/'open/model/questions.json')}
    gold={q['id']:q for q in read(DATA/'open/scoring/annotations.json')}; evidence=read(DATA/'open/scoring/evidence.json')
    caps={q['id']:q['capability'] for q in selection}; packets=[]; mapping=[]; snapshots=[]
    for task in chosen:
        tid=task['task_id']; sid='V-'+digest([SEED,tid])[:12]; qid=task['id']; a=gold[qid]
        source=generation(task); raw=source.read_bytes(); result=json.loads(raw)
        assert result['task']==task
        assert result['status'] not in {'outcome_unknown','http_result_unknown','usage_unknown','deployment_halted','runner_error'}
        answer=result.get('answer') if result['status']=='answered' else '[未生成有效回答：'+result['status']+']'
        assert isinstance(answer,str) and answer.strip()
        p=dict(sample_id=sid,question=questions[qid]['question'],question_id=qid,question_sha256=digest(questions[qid]),annotation_sha256=digest(a),conditional=a['labels']['condition_discrimination'],criteria=[dict(criterion_id=c['id'],claim=c['claim'],evidence_ids=c['evidence_ids']) for c in a['required_points']],sources=[dict(evidence_id=eid,**evidence[eid]) for eid in a['required_evidence_ids']],applicability=a['applicability'],acceptable_answer_range=a['acceptable_answer_range'],critical_errors=a['critical_errors'],answer=answer,answer_sha256=sha(answer.encode()),generation_failed=result['status']!='answered',binding_status='bound',references=result.get('references',[]))
        packets.append(p); judges={}; bindings={}
        for j in ('gpt_sol','deepseek_flash'):
            path=scorepath(tid,j); b=path.read_bytes(); score=json.loads(b)
            assert score['answer_result_sha256']==sha(raw), 'Judge-answer binding mismatch'
            assert score['judge_id']==j
            judges[j]=score; bindings[j]=dict(path=path.relative_to(WORK).as_posix(),sha256=sha(b))
        snapshots.append(dict(sample_id=sid,judges=judges))
        mapping.append(dict(sample_id=sid,task=task,capability=caps[qid],generation_status=result['status'],generation_source=source.relative_to(WORK).as_posix(),generation_sha256=sha(raw),judge_sources=bindings,packet_sha256=digest(p)))
    write(ROOT/'reviewer/packets.json',dict(schema='human_review_packets_v1',phase='validation',enabled_for_review=True,dataset_sha256=read(DATA/'binding.json')['dataset_sha256'],samples=packets))
    write(ROOT/'administration/existing_judge_results.json',dict(samples=snapshots))
    write(ROOT/'administration/sample_mapping.json',dict(seed=SEED,basis='Random within model/capability, cover all 50 non-calibration question IDs; task selection committed before reading answers/scores; no replacements',samples=mapping))
    html=(OLD/'index.html').read_text('utf-8')
    html=html.replace('60份校准 → 锁定裁判与规则 → 60份验收。','额外60份回答 · 裁判可信度验证。')
    html=html.replace('请先选择 calibration/packets.json，载入已绑定的任务记录。验收阶段尚未解锁。','材料已内嵌；请填写评审姓名并独立评分，及时导出草稿。')
    html=html.replace("packet.phase==='calibration'?'校准':'验收'","'补充验证'").replace("['calibration','acceptance']","['validation']")
    embedded=json.dumps(read(ROOT/'reviewer/packets.json'),ensure_ascii=False).replace('<','\\u003c')
    html=html.replace('</script></html>',"\n$('packets').onchange({target:{files:[{text:async()=>JSON.stringify("+embedded+")} ]}});\n</script></html>")
    (ROOT/'reviewer/index.html').write_text(html,'utf-8')
    for name in ('judge_contract.py','scoring_rules.json','judge_statistics.py'): shutil.copyfile(CODE/name,ROOT/'tools'/name)
    source=(CODE/'judge_calibration.py').read_text('utf-8'); tree=ast.parse(source)
    functions=[ast.get_source_segment(source,n) for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('score_known','metric_bounds','mean_metrics','comparison')]
    (ROOT/'tools/comparison_core.py').write_text('import math, statistics\nfrom judge_statistics import dual_eas, cluster_intervals\n\n'+'\n\n'.join(functions)+'\n','utf-8')
    counts={k:dict(collections.Counter(r['task'][k] for r in mapping)) for k in ('model','method','mode','budget')}
    write(ROOT/'administration/prepare_checks.json',dict(samples=len(packets),unique_questions=len({p['question_id'] for p in packets}),overlap_with_calibration=sorted({p['question_id'] for p in packets}&excluded),counts=counts,capabilities=dict(collections.Counter(r['capability'] for r in mapping)),generation_statuses=dict(collections.Counter(r['generation_status'] for r in mapping)),judge_statuses={j:dict(collections.Counter(s['judges'][j]['status'] for s in snapshots)) for j in ('gpt_sol','deepseek_flash')},human_completed=0))
    print(json.dumps(read(ROOT/'administration/prepare_checks.json'),ensure_ascii=False))
if __name__=='__main__':main()
