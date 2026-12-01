"""Offline validation/comparison. Usage: python tools/compare.py HUMAN_LABELS.json --process-description TEXT"""
import argparse, hashlib, json
from pathlib import Path
from judge_contract import joint_metrics, calculate
from judge_statistics import ordinal_agreement
from comparison_core import mean_metrics, comparison, score_known

ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text('utf-8'))
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def compare(path,description):
    for name,h in read(ROOT/'administration/package_manifest.json')['files'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=h:raise ValueError('Package changed: '+name)
    doc=read(path); packets=read(ROOT/'reviewer/packets.json')['samples']
    if doc.get('schema')!='human_review_labels_v1' or doc.get('phase')!='validation':raise ValueError('Wrong labels schema/phase')
    labels=doc['labels']; by={r['sample_id']:r for r in labels}
    if len(labels)!=60 or len(by)!=60 or set(by)!={p['sample_id'] for p in packets}:raise ValueError('Exactly 60 matching unique labels required')
    scores={r['sample_id']:r['judges'] for r in read(ROOT/'administration/existing_judge_results.json')['samples']}
    rows=[]; judges=('gpt_sol','deepseek_flash')
    for p in packets:
        s=p['sample_id']; label=by[s]; criteria=[c['criterion_id'] for c in p['criteria']]
        if label.get('packet_sha256')!=digest(p):raise ValueError('Packet mismatch: '+s)
        if not str(label.get('reviewer') or '').strip() or not str(label.get('reviewed_utc') or '').strip():raise ValueError('Reviewer and timestamp required')
        record=label['record']
        if record['judge_id']!='human' or record['sample_id']!=s:raise ValueError('Human identity mismatch')
        row=dict(sample_id=s,question_id=p['question_id'],conditional=p['conditional'],generation_failed=p['generation_failed'],human=joint_metrics(record,criteria,p['conditional'],p['generation_failed']),records={'human':record},judge_statuses={})
        for j in judges:
            result=scores[s][j];row['judge_statuses'][j]=result['status']
            if result['status']=='complete':
                r=result['record'];actual=joint_metrics(r,criteria,p['conditional'],p['generation_failed'])
                if actual!=result['metrics']:raise ValueError('Stored metric mismatch')
                row[j]=actual;row['records'][j]=r
            else:
                row[j]=calculate([None]*len(criteria),None,None if p['conditional'] else 'not_applicable',p['conditional'])
                row['records'][j]=None
        row['dual_mean']=mean_metrics(row[judges[0]],row[judges[1]])
        rows.append(row)
    if len({r['reviewer'].strip() for r in labels})!=1:raise ValueError('One reviewer required for this panel')
    keys=('EAS_arith','EAS_geo','K','F','A','Strict');targets=(*judges,'dual_mean')
    report=dict(records=60,unique_questions=50,human_process_description=description,human_labels_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),comparisons={j:{k:comparison(rows,j,k) for k in keys} for j in targets},common_pair_comparisons={j:{k:comparison([r for r in rows if all(score_known(r[t][k]) for t in ('human',*judges))],j,k) for k in keys} for j in targets},point_agreement={j:ordinal_agreement([(pt['score'], {x['criterion_id']:x['score'] for x in r['records'][j]['points']}[pt['criterion_id']] if r['records'][j] else None) for r in rows for pt in r['records']['human']['points']]) for j in judges},interpretation='Post-calibration validation within the existing question bank; no new independent benchmark, no automatic pass declaration; clustered intervals by question ID',samples=rows)
    out=ROOT/'comparison'/report['human_labels_sha256'][:12];out.mkdir(parents=True,exist_ok=False)
    (out/'comparison.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')
    text=['# 第二阶段跨题验证：60份人工与裁判评分比较','',description,'','| 裁判 | EAS可比较数/60 | MAE | AI−人工偏差 |','|---|---:|---:|---:|']
    for j in targets:
        m=report['comparisons'][j]['EAS_arith'];text.append(f"| {j} | {m['identified_pairs']}/60 | {m['mae']} | {m['bias_AI_minus_human']} |")
    text+=['','比较结果见 comparison.json，包括 Unknown、裁判失败、完整分母误差界、按题目聚类的95%区间、各维度和必要点一致性。结果适用于本题集内的跨题验证。']
    (out/'REPORT.md').write_text('\n'.join(text)+'\n','utf-8');return out
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('labels',type=Path);parser.add_argument('--process-description',required=True,help='Disclose whether scoring was independent or AI-assisted and human confirmed')
    args=parser.parse_args();print(compare(args.labels,args.process_description))
