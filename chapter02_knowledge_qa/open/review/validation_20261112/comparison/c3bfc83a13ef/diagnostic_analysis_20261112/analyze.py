"""Read-only statistical/evidence diagnosis. Never writes labels, gold, or judge scores."""
import collections,hashlib,json,math,sys,warnings
from pathlib import Path
import numpy as np
from scipy.stats import rankdata
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];WORK=ROOT.parents[4]
CORPUS=WORK/'graduation-experiment-results/chapter2_retrieval/data/resources/corpus'
STYLE=WORK/'PrincipiaBlastFoam-DSH/experiments/chapter2/figure_style.py'
sys.path.insert(0,str(STYLE.parent));import figure_style as fs
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Patch
fs.setup()
def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')
D=read(HERE.parent/'comparison.json');PACK=read(ROOT/'reviewer/packets.json')['samples'];ROWS=D['samples']
MAP={r['sample_id']:r for r in read(ROOT/'administration/sample_mapping.json')['samples']}
META={r['id']:r for r in read(WORK/'graduation-datasets/chapter02_knowledge_qa/open/review/selection.json')['items']}
METRICS=['EAS_arith','K','F','A'];PAIRS=[('human','gpt_sol'),('human','deepseek_flash'),('human','dual_mean'),('gpt_sol','deepseek_flash')]
NAMES={'human':'人工','gpt_sol':'GPT','deepseek_flash':'DeepSeek','dual_mean':'双均值'}
COLORS={'gpt_sol':'#0072B2','deepseek_flash':'#E69F00','dual_mean':'#009E73'}
SELECTED=[i for i,r in enumerate(ROWS) if abs(r['dual_mean']['K']-r['human']['K'])>=.25-1e-9 or r['conditional'] and abs(r['dual_mean']['A']-r['human']['A'])>=.5-1e-9]
def corr(x,y):
    xc=x-x.mean();yc=y-y.mean();den=np.sqrt(np.sum(xc*xc)*np.sum(yc*yc))
    return float(np.sum(xc*yc)/den) if den>1e-12 else None
def measures(x,y):
    den=x.var()+y.var()+(x.mean()-y.mean())**2
    return dict(pearson=corr(x,y),spearman=corr(rankdata(x),rankdata(y)),ccc=float(2*np.mean((x-x.mean())*(y-y.mean()))/den) if den>1e-12 else None,mae=float(np.mean(abs(y-x))),bias=float(np.mean(y-x)))
def intervals(x,y,groups,B=2000):
    rng=np.random.default_rng(20261112);keys=sorted(set(groups));blocks={k:np.flatnonzero(np.array(groups)==k) for k in keys};values=collections.defaultdict(list)
    for _ in range(B):
        ix=np.concatenate([blocks[k] for k in rng.choice(keys,len(keys),replace=True)])
        for k,v in measures(x[ix],y[ix]).items():
            if v is not None:values[k].append(v)
    return dict(clusters=len(keys),resamples=B,seed=20261112,intervals={k:np.quantile(v,[.025,.975]).tolist() for k,v in values.items()},valid_replicates={k:len(v) for k,v in values.items()})
def main():
    inputs=[HERE.parent/'comparison.json',ROOT/'reviewer/packets.json',ROOT/'human_review/validation_completed_human_labels.json',ROOT/'human_review/transcription_audit.json',ROOT/'administration/sample_mapping.json',ROOT/'administration/existing_judge_results.json',ROOT/'tools/scoring_rules.json',WORK/'PrincipiaBlastFoam-DSH/experiments/chapter2/judge_prompt.txt',STYLE,WORK/'graduation-datasets/chapter02_knowledge_qa/open/scoring/annotations.json']
    source_files={};excerpts=[];current=read(WORK/'graduation-experiment-results/chapter2_retrieval/current/index.json');current={r['task']['task_id']:r for r in current['tasks']}
    for p in PACK:
        actual=current[MAP[p['sample_id']]['task']['task_id']]
        for f in actual['files'].values():
            path=WORK/f['path'];assert sha(path)==f['sha256'];inputs.append(path)
        answer=read(WORK/actual['files']['answer']['path']);assert answer['answer']==p['answer']
        for s in p['sources']:
            path=CORPUS/s['path'];assert sha(path)==s['file_sha256'];source_files[str(path.relative_to(WORK))]=sha(path)
            lines=path.read_text('utf-8').splitlines();actual_excerpt='\n'.join(lines[s['line_start']-1:s['line_end']])
            assert actual_excerpt.strip()==s['excerpt'].strip(),(p['sample_id'],s['evidence_id'])
            excerpts.append(dict(sample_id=p['sample_id'],evidence_id=s['evidence_id'],path=str(path.relative_to(WORK)),start=s['line_start'],end=s['line_end'],verified=True))
    before={str(p.relative_to(WORK)):sha(p) for p in set(inputs)}|source_files
    stats={}
    for left,right in PAIRS:
        key=left+'__'+right;stats[key]={}
        for m in METRICS:
            rr=[r for r in ROWS if m!='A' or r['conditional']];x=np.array([r[left][m] for r in rr]);y=np.array([r[right][m] for r in rr]);v=measures(x,y);v.update(n=len(rr),left_mean=float(x.mean()),right_mean=float(y.mean()),question_cluster=intervals(x,y,[r['question_id'] for r in rr]),knowledge_group_cluster=intervals(x,y,[META[r['question_id']]['knowledge_group'] for r in rr]))
            stats[key][m]=v
        print('Statistics',key,flush=True)
    contributions={}
    for j in ('gpt_sol','deepseek_flash','dual_mean'):
        c={m:[] for m in ('K','F','A')}
        for r in ROWS:
            den=3 if r['conditional'] else 2
            for m in c:c[m].append(100*(r[j][m]-r['human'][m])/den if m!='A' or r['conditional'] else 0)
        contributions[j]={k:float(np.mean(v)) for k,v in c.items()}
        assert math.isclose(sum(contributions[j].values()),D['comparisons'][j]['EAS_arith']['bias_AI_minus_human'],abs_tol=1e-9)
    aaa=[r for r in ROWS if r['conditional']]
    result=dict(correlations=stats,contributions_to_mean_EAS_bias=contributions,n=60,unique_questions=50,knowledge_groups=len({META[r['question_id']]['knowledge_group'] for r in ROWS}),conditional_n=30,selected_orders=[i+1 for i in SELECTED],selection='abs(dual_mean K - human K)>=0.25 OR abs(dual_mean A-human A)>=0.50 (conditional only); exploratory post-score selection',human_A_one=sum(r['human']['A']==1 for r in aaa),human_A_one_with_K_and_F_zero=[i+1 for i,r in enumerate(ROWS) if r['conditional'] and r['human']['A']==1 and r['human']['K']==r['human']['F']==0],point_counts=sum(len(r['records']['human']['points']) for r in ROWS))
    write(HERE/'statistics.json',result);write(HERE/'evidence_verification.json',dict(unique_source_files=len(source_files),source_references=len(excerpts),references=excerpts,all_current_answers_and_scores_match=True))
    figures(result)
    assert all(sha(WORK/p)==h for p,h in before.items())
    write(HERE/'manifest.json',dict(inputs=before,script_sha256=sha(Path(__file__)),read_only_verified=True,outputs={p.relative_to(HERE).as_posix():sha(p) for p in (HERE/'figures').iterdir()},style_module=str(STYLE.relative_to(WORK)),font=plt.rcParams['font.family'],not_new_human_gold=True))
    print(json.dumps({k:v for k,v in result.items() if k!='correlations'},ensure_ascii=True),flush=True)
def save(fig,name):fs.save(fig,HERE/'figures',name)
def figures(result):
    fig,axes=plt.subplots(3,3,figsize=(7.1,7.1))
    for row,m in enumerate(['EAS_arith','K','A']):
        for col,j in enumerate(['gpt_sol','deepseek_flash','dual_mean']):
            ax=axes[row,col];rr=[r for r in ROWS if m!='A' or r['conditional']];pts=collections.Counter((r['human'][m],r[j][m]) for r in rr);ax.scatter([p[0] for p in pts],[p[1] for p in pts],s=[13+12*n for n in pts.values()],alpha=.65,c=COLORS[j],edgecolors='white',linewidths=.3)
            cap=100 if m=='EAS_arith' else 1;ax.plot([0,cap],[0,cap],'--',color='#666666',lw=.8);ax.set(xlim=(-.04*cap,1.04*cap),ylim=(-.04*cap,1.04*cap),xlabel='人工'+('EAS' if m=='EAS_arith' else m),ylabel=NAMES[j]+('EAS' if m=='EAS_arith' else m));v=result['correlations']['human__'+j][m];ax.set_title(f"{NAMES[j]} · n={len(rr)}");ax.text(.04,.95,f"ρ={v['spearman']:.2f}\nCCC={v['ccc']:.2f}",transform=ax.transAxes,va='top',fontsize=8);ax.grid(alpha=.18)
    fig.suptitle('人机评分散点：圆面积随重合样本数增加；虚线为完全一致',fontsize=10,y=1.01);save(fig,'fig01_agreement_scatter')
    fig,axes=plt.subplots(1,2,figsize=(7.1,3.1));pairlabels=['人工—GPT','人工—DeepSeek','人工—双均值','GPT—DeepSeek']
    for ax,metric,title in zip(axes,['spearman','ccc'],['Spearman秩相关 ρ','一致性相关系数 CCC']):
        arr=np.array([[result['correlations'][l+'__'+r][m][metric] for m in METRICS] for l,r in PAIRS]);im=ax.imshow(arr,cmap=fs.CMAP,vmin=-1,vmax=1);ax.set_xticks(range(4),['EAS','K','F','A']);ax.set_yticks(range(4),pairlabels);ax.set_title(title)
        for (i,j),v in np.ndenumerate(arr):ax.text(j,i,f'{v:.2f}',ha='center',va='center',fontsize=8,color='white' if abs(v)>.75 else 'black')
        fig.colorbar(im,ax=ax,shrink=.8,label='系数（−1至1）')
    save(fig,'fig02_correlation_vs_agreement')
    fig,ax=plt.subplots(figsize=(7.1,max(4.2,len(SELECTED)*.27+1.1)));arr=[]
    for i in SELECTED:
        r=ROWS[i];arr.append([r[j][m]-r['human'][m] if m!='A' or r['conditional'] else np.nan for m in ('K','A') for j in ('gpt_sol','deepseek_flash','dual_mean')])
    arr=np.array(arr);cmap=plt.get_cmap(fs.CMAP).copy();cmap.set_bad('#dedede');im=ax.imshow(arr,cmap=cmap,norm=TwoSlopeNorm(0,vmin=-1,vmax=1),aspect='auto');ax.set_xticks(range(6),['K·GPT','K·DS','K·双均值','A·GPT','A·DS','A·双均值'],rotation=25,ha='right');ax.set_yticks(range(len(SELECTED)),[f"#{i+1:02d} {ROWS[i]['question_id']}" for i in SELECTED]);ax.tick_params(axis='y',labelsize=8)
    for (i,j),v in np.ndenumerate(arr):ax.text(j,i,'N/A' if np.isnan(v) else f'{v:+.2f}',ha='center',va='center',fontsize=7,color='white' if abs(v)>.65 else 'black')
    ax.axvline(2.5,color='black',lw=.8);fig.colorbar(im,ax=ax,shrink=.55,label='裁判−人工（原始分数不变）');ax.set_title(f'重点复核{len(SELECTED)}份：|ΔK双均值|≥0.25 或 |ΔA双均值|≥0.50');save(fig,'fig03_large_disagreements')
    fig,axes=plt.subplots(1,2,figsize=(7.1,3.3));ax=axes[0]
    for i,j in enumerate(['gpt_sol','deepseek_flash','dual_mean']):
        left=0
        for m in ('K','F','A'):
            val=result['contributions_to_mean_EAS_bias'][j][m];ax.barh(i,val,left=left,color=fs.FACTOR_COLORS[m],height=.6);ax.text(left+val/2,i,f'{val:.2f}',ha='center',va='center',fontsize=7,color='white');left+=val
    ax.set_ylim(-.6,2.85);ax.set_yticks(range(3),['GPT','DeepSeek','双均值']);ax.axvline(0,color='black',lw=.7);ax.set_xlabel('对平均EAS偏差的贡献（分）');ax.set_title('偏差的精确加法分解');ax.legend(handles=[Patch(color=fs.FACTOR_COLORS[m],label=m) for m in ('K','F','A')],loc='upper left',ncol=3,bbox_to_anchor=(0,1.02));ax.grid(axis='x',alpha=.18)
    ax=axes[1];x=np.array([r['human']['EAS_arith'] for r in ROWS]);y=np.array([r['dual_mean']['EAS_arith'] for r in ROWS]);delta=y-x;mid=(y+x)/2;bias=delta.mean();sd=delta.std(ddof=1);ax.scatter(mid,delta,color=COLORS['dual_mean'],s=18,alpha=.75);ax.axhline(0,color='#999999',lw=.7)
    for val,label in [(bias,f'偏差 {bias:.2f}'),(bias+1.96*sd,f'上限 {bias+1.96*sd:.2f}'),(bias-1.96*sd,f'下限 {bias-1.96*sd:.2f}')]:ax.axhline(val,color='#444444',ls='--',lw=.8);ax.text(1,val,label,va='bottom',fontsize=7)
    ax.set(xlim=(0,100),xlabel='人工与双均值的平均EAS',ylabel='双均值−人工（分）',title='Bland–Altman差异图');ax.grid(alpha=.18);save(fig,'fig04_bias_decomposition')
    fig,axes=plt.subplots(2,2,figsize=(7.1,6));mats=[]
    for m in ('points','A'):
        for j in ('gpt_sol','deepseek_flash'):
            mat=np.zeros((5,5),int)
            for r in ROWS:
                if m=='A':pairs=[(r['human']['A'],r[j]['A'])] if r['conditional'] else []
                else:
                    jp={p['criterion_id']:p['score'] for p in r['records'][j]['points']};pairs=[(p['score'],jp[p['criterion_id']]) for p in r['records']['human']['points']]
                for h,a in pairs:mat[round(h*4),round(a*4)]+=1
            mats.append(mat)
    for k,(ax,mat) in enumerate(zip(axes.flat,mats)):
        im=ax.imshow(mat,cmap='Blues',vmin=0,vmax=max(mats[k//2*2].max(),mats[k//2*2+1].max()));ax.set_xticks(range(5),['0','.25','.5','.75','1']);ax.set_yticks(range(5),['0','.25','.5','.75','1']);ax.set(xlabel=['GPT','DeepSeek'][k%2],ylabel='人工',title=('必要点逐项（n=164）' if k<2 else 'A条件判断（n=30）'))
        for (i,j),v in np.ndenumerate(mat):ax.text(j,i,str(v),ha='center',va='center',fontsize=8,color='white' if v>im.norm.vmax*.6 else 'black')
        fig.colorbar(im,ax=ax,label='计数',shrink=.8)
    save(fig,'fig05_ordinal_confusions')
if __name__=='__main__':main()
