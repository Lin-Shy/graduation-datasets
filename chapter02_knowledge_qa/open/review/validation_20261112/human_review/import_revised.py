"""Import the latest user table. Raw dimension scores are authoritative; derived columns recalculated."""
import csv,io,json,hashlib,shutil
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
SOURCE=Path('C:/Users/28027/.codex/attachments/ec8e6441-9dde-4ab6-819a-47c2cb053dd0/已粘贴的文本.txt')
def read(p):return json.loads(p.read_text('utf-8'))
def digest(v):return hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf-8')
def main():
    text=SOURCE.read_text('utf-8-sig');lines=text.splitlines();rows=list(csv.DictReader(io.StringIO('\n'.join(lines[1:62])),delimiter='\t'));packets=read(ROOT/'reviewer/packets.json')['samples'];assert len(rows)==len(packets)==60
    (HERE/'submitted_scores.txt').write_text(text,'utf-8');labels=[];audit=[];timestamp=datetime.now(timezone.utc).isoformat()
    for n,(row,p) in enumerate(zip(rows,packets),1):
        assert int(row['#'])==n and row['题号']==p['question_id']
        assert (row['条件题']=='是')==p['conditional']
        if row['Sample']!=p['sample_id']:assert n in (14,57)
        k=[float(v.strip()) for v in row['K（逐必要点）'].split('/')];f=float(row['F']);a='not_applicable' if row['A']=='N/A' else float(row['A'])
        assert len(k)==len(p['criteria']);assert all(v in (0,.25,.5,.75,1) for v in k+[f]+([] if a=='not_applicable' else [a]));assert p['conditional']==(a!='not_applicable')
        mean=sum(k)/len(k);eas=100*(mean+f+(a if p['conditional'] else 0))/(3 if p['conditional'] else 2)
        labels.append(dict(sample_id=p['sample_id'],reviewer='领域专家（第二阶段，与第一阶段不同）',reviewed_utc=timestamp,packet_sha256=digest(p),record=dict(schema_version='ch2_five_level_dual_eas',sample_id=p['sample_id'],judge_id='human',judge_version='second-domain-expert-independent-validation-v1',status='complete',points=[dict(criterion_id=c['criterion_id'],score=v,reason='',answer_quote='') for c,v in zip(p['criteria'],k)],fact_gate=f,applicability_gate=a,reason=row['判定依据'])))
        audit.append(dict(order=n,sample_id=p['sample_id'],question_id=p['question_id'],submitted=row,exact_K_mean=mean,recomputed_EAS_arith=eas,EAS_display_disagrees=abs(eas-float(row['EAS_arith']))>.051,sample_id_typo_corrected=row['Sample']!=p['sample_id']))
    write(HERE/'validation_completed_human_labels.json',dict(schema='human_review_labels_v1',phase='validation',labels=labels))
    description='第二阶段由与第一阶段不同的另一位领域专家对照完整原始语料与逐题回答独立评分；以逐必要点K、F、A为准，助手仅转录并重算派生指标。两阶段因研究目的与抽样批次不同分别统计。reviewed_utc为转录时间。'
    write(HERE/'transcription_audit.json',dict(source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),records=60,points=sum(len(x['record']['points']) for x in labels),process_description=description,EAS_display_mismatch_orders=[r['order'] for r in audit if r['EAS_display_disagrees']],sample_id_typo_orders=[r['order'] for r in audit if r['sample_id_typo_corrected']],rows=audit))
    print(json.dumps(dict(records=60,EAS_display_mismatch_orders=[r['order'] for r in audit if r['EAS_display_disagrees']]),ensure_ascii=True))
if __name__=='__main__':main()
