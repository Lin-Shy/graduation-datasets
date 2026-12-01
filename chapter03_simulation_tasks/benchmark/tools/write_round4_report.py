"""Reconcile non-release science evidence and write the fourth-round delivery.

Every task remains governed by the actual engineering/scientific gates. This
does not approve a reviewer, change source physics, or invent a threshold.
"""
from pathlib import Path
from datetime import datetime,timezone
import json
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluator.task_loader import tasks,load,dump,sha256
from evaluator.scientific_readiness import REQUIRED,assess_scientific_readiness
from evaluator.scoring import reference_gate
from evaluator.reporting import report

OUT=ROOT/'references/review/round4'
SPECIAL={
 'A01':('R0 author-designed','双箱体；1.5ms；三个原测点', '峰值差60.798%/134.853%/1092.100%；必须解释所有测点的源离散、采样与边界敏感性，细网格不能直接当真值。'),
 'A02':('R3 unmatched ratio scalars','IRSN 41.5g Hexomax；0.27m；半圆柱', '缺Hexomax可审核EOS/密度、支架/半球源尺寸、传感器全局映射与Patm。视觉确认不提供这些条件。'),
 'A03':('R0 candidate + R1 unmatched','200mm钢筒；20g C4+固定2g雷管等效；4ms','5°离散质量0.000309596264kg；乘72为0.022290931kg，旋转体为0.022319249kg；相对22g约+1.3224%（前一定义）。独立DAQ零点/基线、JWLS与当前JWL模型差异未闭合。'),
 'A04':('R2 + local R3 unmatched','day1/200g/B1；重复1–3；局部R3为trial2', '原文200g与5×2.5×10mm要求密度约1.6e6kg/m³，尚无独立纠错证据。不能私改cm；局部曲线不支持完整冲量/NRMSE。'),
 'A05':('R2 + R3 unmatched','location4/FF02；四箱体、25测点；50ms目标', '须完成Sprangdeg m46实验源与PETN数值替代的物理声明/EOS、测点与起爆时钟映射。FF02原生峰119.1007kPa、表119kPa、重采样113.0358kPa保留分别身份。'),
 'A06':('primary conference accessible via web; no scoreable data','configuration4-PartB/RP83；25cm T街口','本轮本地全文请求403；期刊OA元数据closed。会议/期刊不能等同，PETN70/80mg冲突、完整坐标和混合源EOS仍缺。'),
 'A07':('original experimental reference unavailable','Brittle 1:50复杂街区','本轮CORE及Cranfield访问403；原始几何、源、测点未取得。Burrows不同实验不能代替；任何替代须版本化和研究者批准。'),
 'A08':('engineering report only; no flow reference','RECONASS建筑外部爆炸','CORDIS官方报告可访问。原pilot简报HTTP200仅1MiB且无EOF、pdftotext失败，Range被忽略；不能声称已取得完整原文。尚缺建筑尺寸/开口、源物性和流场压力测点。'),
 'A09':('publisher identity; no scoreable data','Xiao坡屋顶刚性壁面载荷','本轮出版社请求403，OA元数据closed；缺全文几何/檐口/源条件/33测点坐标和压力，结构破坏不作为当前CFD真值。'),
 'A10':('R0 author-designed','双腔室通道；3ms；三测点','第三层229376单元在9小时上限后止于2.484ms，未完成。已有粗细P1峰差65.894%；时间步检查不代表空间收敛。'),
 'B03-1':('R0 candidate; upstream illustrative TNT kinetics','RDX球心y=0.65m；TNT柱源；0.5ms','初场闭合残差0；0.1ms为0.0848104，末场0.0906383。needUpdate静态证据与日志不足以唯一确定原因；需运行时分支/重映射控制及RK相质量边界通量。'),
 'B03-2':('R0 candidate; upstream illustrative TNT kinetics','原双源布局；TNT起爆压力门槛变体；0.5ms','初场闭合残差0；0.1ms为0.0686758，末场0.1118111。源区支持和相质量已实算，物性/反应标定、相闭合与开放边界通量仍缺。'),
 'B07-1':('R0 complete candidate + unmatched R2','内部爆源位置变体；原5ms；9个静压测点','5ms已完成且检查点血缘通过；10°楔域源质量需审查。原表AB7/AB9总压与当前静压、长时冲量窗口不同，不套用原表实验误差。'),
 'B07-2':('unmatched R2; no complete R0','通道半径变体；原5ms','独立续算在3小时上限后止于3.694169ms；未达5ms。仍需完整求解/压力窗口、楔源质量和改通道科学审查。'),
 'B10-1':('no complete current R0; separate diagnostic','双墙间距变体；原3ms','正式版未完成。Minmod完成3ms但末场24479.6K；同时间同单元对比已归档，仍有低密度高温，不能覆盖正式Gold。'),
}
BASIC={1:'自由场单爆源',2:'近地面空气爆炸',3:'双装药',4:'竖直防护墙',5:'单体建筑外爆',6:'建筑群外爆',7:'ERDC内爆',8:'城市直街',9:'通风受限房间',10:'双防护墙'}
VARIANTS={1:('爆源尺度','爆源位置'),2:('离地高度','反射工况参数'),3:('空间关系','起爆/反应'),4:('墙高','爆源墙距'),5:('建筑高度','爆源位置'),6:('建筑间距','布局/观测'),7:('内部源位置','通道/开口'),8:('街宽','建筑高度'),9:('开口面积','内部源位置'),10:('墙间距','爆源位置')}


def proof(path):return {'path':path.relative_to(ROOT).as_posix(),'sha256':sha256(path)}


def prepare():
    OUT.mkdir(parents=True,exist_ok=True)
    diagnostics={r['task_id']:r for r in load(OUT/'candidates/index.json')['tasks']}
    progress=load(ROOT/'docs/construction_progress.json');byid={r['task_id']:r for r in progress['tasks']}
    packets=[]
    science_files=list((OUT/'science').glob('*.json'))
    for t in tasks():
        tid=t['id'];p=t['construction_progress'];g=load(ROOT/t['reference']['gold_manifest'])
        c=load(ROOT/t['private_contract']);d=diagnostics.get(tid,{})
        checks={k:{'status':'pending','reason':k+' requires independently justified task-specific evidence','files':[]} for k in REQUIRED}
        if p['gold_generated']:
            evidence=g['construction_run']['audit']
            checks['complete_task_matched_run']={'status':'passed','files':[evidence]}
            audit=load(ROOT/evidence['path'])
            if len(audit['sensors'])==len(c['probes']) and all(r['window_s'][1]>=c['minimum_physical_end_time_s'] for r in audit['sensors']):
                checks['all_required_sensors']={'status':'passed','files':[evidence,g['construction_run']['csv']]}
            checks['reference_identity']={'status':'passed','files':[g['candidate_input']['build_record'],evidence]}
        if d.get('source_mass_support',{}).get('status')=='passed':
            checks['source_mass_and_support']={'status':'passed','files':[d['physics'],proof(OUT/'candidates/index.json')],
                'limitation':'Partial-cell resolution and material-model applicability require separate checks.'}
        if tid.startswith('B03'):
            checks['thermodynamics_and_conservation']['reason']='Same-snapshot alpha closure residual '+str(d.get('maximum_absolute_phase_closure_residual'))+'; open phase mass flux absent; TNT calibration illustrative'
        elif tid=='A03' or tid.startswith('B07'):
            checks['source_mass_and_support']['reason']='Actual wedge mass/support supplied; faceting, subcell initialization and scientific acceptance of source model not resolved'
            checks['thermodynamics_and_conservation']['reason']='Open boundary flux not integrated; no closed-domain mass claim permitted'
        elif d.get('physics'):
            physical=load(ROOT/d['physics']['path'])
            checks['thermodynamics_and_conservation']['reason']='Closed mass diagnostic is available but caloric/EOS applicability remains pending' if physical.get('closed_domain_mass') else 'Open boundary transport not integrated; positivity alone is insufficient'
        repeat=[e for e in p.get('evidence',[]) if e['path'].endswith('-repeat-comparison.json')]
        if repeat and all(load(ROOT/r['path']).get('software_reproducibility')=='passed' for r in repeat):
            checks['repeatability']={'status':'passed','files':repeat,'limitation':'Byte reproducibility alone is not physical validation.'}
        readiness=assess_scientific_readiness(checks,ROOT)
        if tid in SPECIAL:tier,condition,special=SPECIAL[tid]
        else:
            n=int(tid[1:3]);v=int(tid[-1]);tier='R0 author-designed'
            condition=BASIC[n]+'；'+VARIANTS[n][v-1]+'；原目标'+str(c['minimum_physical_end_time_s'])+'s'
            special='该变体自身源质量/空间支持与实际静态网格检查已归档；全部测点工程输出可核对。仍缺该工况的空间/时间步/边界敏感性、物性适用性、开放边界通量（适用时）及独立阈值依据。'
        automatic=[special]+readiness['technical_blockers']
        human=['模型与物理假设的独立科学判断','有独立依据后的逐测点误差阈值签核']
        if not p['reference_input_built']:human.insert(0,'如原实验不可复现，选择保留blocked或批准明确版本化的同物理族替代设计')
        packet={'task_id':tid,'split':t['split'],'level':t['level'],'condition_summary':condition,
            'reference_tiers_and_applicability':tier,'current_condition':t['agent_input'].get('target_conditions'),
            'contract':proof(ROOT/t['private_contract']),'initial_input_identity_sha256':c.get('initial_input_sha256'),
            'objective_checks':checks,'scientific_review':readiness,'technical_actions':automatic,
            'researcher_decisions':human,'only_human_signoff_remaining':False,
            'threshold_status':c.get('comparison_threshold_state'),'contract_frozen':c.get('frozen') is True,
            'isolation_status':'v14 prototype/real component controls passed; per-task runtime/tool/resource binding pending',
            'physical_diagnostics':d,'supporting_evidence':p['evidence'],
            'next_evidence':special,'reviewer':None,'researcher_choice':None,'signed_utc':None}
        p['scientific_review_ready']=readiness['scientific_review_ready']
        p['scientific_review_status']=readiness['status']
        p['technical_actions']=automatic;p['human_decisions']=human
        p['candidate_diagnostic_evidence']=[d[k] for k in ('physics','phase_closure') if k in d]
        applicable=[q for q in science_files if (q.name.startswith('B03') and tid.startswith('B03')) or
                    (q.name.startswith('A03') and tid=='A03') or(q.name.startswith('B10') and tid=='B10-1')]
        p['round4_scientific_evidence']=[proof(q) for q in applicable]
        g['scientific_review_readiness']=readiness
        g['round4_candidate_diagnostics']=p['candidate_diagnostic_evidence']
        g['round4_scientific_evidence']=p['round4_scientific_evidence']
        dump(ROOT/t['reference']['gold_manifest'],g)
        dump(ROOT/'tasks'/tid/'task.yaml',t)
        byid[tid].update(p)
        dump(OUT/'tasks'/(tid+'.json'),packet)
        packets.append(packet)
    progress['date']='2026-10-23'
    progress['counts']['scientific_review_ready']=sum(p['scientific_review']['scientific_review_ready'] for p in packets)
    dump(ROOT/'docs/construction_progress.json',progress)
    report()
    counts=progress['counts']
    counts['contract_frozen']=sum(p['contract_frozen'] for p in packets)
    counts['ready']=sum(not reference_gate(t,ROOT) for t in tasks())
    counts['visual_confirmed_R3_assets']=load(OUT/'visual-review-index.json')['confirmed_asset_count']
    # No actual reference has passed all provenance/physical/time/uncertainty gates.
    from evaluator.experimental_reference import reference_issues
    r3=[]
    for folder in (ROOT/'references/experiments/round3-digitization').iterdir():
        path=folder/'reference_metadata.json'
        if path.is_file():r3.append(not reference_issues(load(path),comparison_kind='gold_vs_experiment',root=ROOT))
    counts['formally_scoreable_experimental_assets']=sum(r3)
    dump(ROOT/'docs/construction_progress.json',progress)
    runs=[load(p) for p in (ROOT/'references/runs').glob('*/*-run.json')]
    out={'captured_utc':datetime.now(timezone.utc).isoformat(),'counts':counts,
         'run_receipt_count':len(runs),'completed_solver_record_count':sum(r.get('solver_completed',False) for r in runs),
         'task_matched_complete_gold_count':counts['gold_generated'],'digitization_asset_packages':6,
         'new_solver_runs_this_round':0,'new_task_matched_gold':counts['gold_generated']-20,
         'scientific_approvals':0,'tasks':[{'task_id':p['task_id'],'scientific_review_ready':p['scientific_review']['scientific_review_ready'],
             'packet':proof(OUT/'tasks'/(p['task_id']+'.json'))} for p in packets]}
    dump(OUT/'delivery-summary.json',out)
    lines=['# 第四轮逐题科学复核就绪状态','',
           'scientific_review_ready只表示必需客观证据齐全、等待科学判断，不是发布状态。所有passed必须有哈希证据；人工批准始终独立。',
           '当前没有仅差最后签字的任务；技术证据缺口未解除。Dev6保持A02/A04、B03两题、B07两题，Dev Advanced仍无完整Gold，尚不适合正式端到端调试；未改Test。','',
           '| Task | 工况 | 来源等级/匹配 | 输入/Gold/独立审核 | 阈值/隔离 | 具体阻碍与下一项证据 | 证据 |',
           '|---|---|---|---|---|---|---|']
    for p in packets:
        t=next(t for t in tasks() if t['id']==p['task_id']);state=t['construction_progress']
        lines.append('| '+' | '.join([p['task_id'],p['condition_summary'],p['reference_tiers_and_applicability'],
          ('输入已建' if state['reference_input_built'] else '输入缺条件')+'/'+('完整候选' if state['gold_generated'] else '无完整候选')+'/pending',
          '未冻结/任务绑定pending',p['next_evidence'],
          '[逐题含哈希复核包](../references/review/round4/tasks/'+p['task_id']+'.json)'])+' |')
    (ROOT/'docs/scientific_review_readiness.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    construction=['# 第四轮30题续建进度','',json.dumps(counts,ensure_ascii=False),'',
       '任务数、运行记录数、描点资产包数分别计数。母案/诊断/重复不增加Gold任务覆盖。',
       '[逐题工况、证据和下一项检查](scientific_review_readiness.md)；[机器进度](construction_progress.json)。','']
    (ROOT/'docs/construction_progress.md').write_text('\n'.join(construction+lines[4:])+'\n',encoding='utf8')
    return out,packets


def write_decisions(packets):
    proposals=[
      ('A04','原文源尺寸能否更正为cm？','建议继续保留未决，先取得作者勘误或独立源尺寸证据。','保持原实验blocked；或另行批准标明experiment_inspired_gold_only的新版本，不能冒充原实验纠错。'),
      ('A03','独立起爆零点与仪器基线应采用哪一已校准定义？','目前没有可批准定义；禁止以首测点拟合或末段中值充当独立零点。','取得实验仪器/触发说明后固定；或保持实验时序指标not_evaluable。'),
      ('A03','22g数值源的2g雷管等效与JWL模型是否允许用于所声明任务身份？','保留当前作者数值假设及与JWLS的区别，先补模型/分辨率证据。','保留R0作者候选；或审批独立修订，均不等于R1匹配。'),
      ('A05','location4/FF02与Sprangdeg m46实验、PETN数值源能否形成同工况映射？','几何和表值可审核，EOS/源替代及起爆时钟尚缺，保持pending。','补齐物理源映射后审核；或明确批准仅实验启发R0版本。'),
      ('A07','原文持续不可得时，是否允许另建同物理族的作者Gold候选？','需研究者明确允许后再拟版本；不可直接用Burrows数据。','保留Brittle任务blocked；或批准新任务承诺/版本及Test影响评估。'),
      ('A01','哪一数值版本可作为参考？','当前没有收敛依据，不推荐择粗/细任一版本为真值。','补空间/时间步/边界证据；未完成前保留blocked。'),
      ('A10','第三层未完成且P1大差异时，是否可批准现有参考版本？','当前证据不支持批准；2.484ms不能代替3ms。','补完整第三层与边界/采样诊断；或保持blocked，不缩短窗口。'),
      ('B03-1','是否允许创建相闭合/动态映射和TNT标定的独立控制版本？','建议首先做运行时分支/映射与RK相通量观测；尚不能声称Bug已定位。','先观测控制；后续物理/数值变更需另立版本，B03两变体影响分开记录。'),
      ('B10-1','Minmod诊断能否取代正式版本？','不推荐当前替换：3ms末场仍约24480K，缺热力学依据。','保留独立诊断；或以后有科学依据再审核版本变更。'),
      ('A02','是否已有Hexomax EOS、源支架/传感器与Patm的独立证据？','当前无完整证据；不以能量当量静默换TNT。','补原始建模条件；否则保留blocked。'),
    ]
    rows=[]
    for tid,question,recommendation,choices in proposals:
        packet=OUT/'tasks'/(tid+'.json')
        rows.append({'task_id':tid,'task_manifest':proof(ROOT/'tasks'/tid/'task.yaml'),
            'review_packet':proof(packet),'single_proposition':question,
            'verified_facts_and_evidence':next(p['next_evidence'] for p in packets if p['task_id']==tid),
            'hypothesis_or_missing_evidence':'See proposition; no unstated source correction or physical equivalence is assumed.',
            'recommendation':recommendation,'options_and_impact':choices,
            'researcher_choice':None,'researcher_name':None,'signed_date':None})
    dump(OUT/'human-review-decisions.json',{'decisions':rows,'approvals_recorded':0})
    lines=['# 待研究者判断的最小材料','',
           '以下是具体选择，不是请求再次检查A02/A04/A05已确认图像。所有签署栏留空；当前没有仅差签字即可发布的任务。事实、假说和证据不足分别保留。',
           '完整SHA256、当前工况和原论文/数值证据见每项链接及[机器记录](../references/review/round4/human-review-decisions.json)。','',
           '| Task | 单一命题 | 已验证事实/证据 | 建议 | 选择及影响 | 研究者选择/日期/签署 |',
           '|---|---|---|---|---|---|']
    for r in rows:
        lines.append('| '+' | '.join([r['task_id'],r['single_proposition'],
            r['verified_facts_and_evidence']+' [含哈希材料](../'+r['review_packet']['path']+')',
            r['recommendation'],r['options_and_impact'],' / / '])+' |')
    (ROOT/'docs/human_review_decisions.md').write_text('\n'.join(lines)+'\n',encoding='utf8')


def append_round4(path,text):
    marker='<!-- ROUND4 UPDATE -->'
    previous=path.read_text(encoding='utf8')
    if marker in previous:previous=previous.split(marker)[0].rstrip()+'\n'
    path.write_text(previous+'\n'+marker+'\n'+text+'\n',encoding='utf8')


def main():
    summary,packets=prepare();write_decisions(packets)
    counts=summary['counts']
    baseline={'planned':30,'source_verified':23,'reference_inputs_built':23,'gold_generated':20,
              'scientific_review_ready':'未统计','contract_frozen':0,'gold_validated':0,'ready':0,'blocked':30,
              'visual_confirmed_R3_assets':'用户已确认3组；尚未登记哈希','formally_scoreable_experimental_assets':0}
    lines=['# BlastFoam-Agent-Bench 第四轮实际交付','',
        '本轮新增任务匹配完整Gold **'+str(summary['new_task_matched_gold'])+'**（B07-1）；科学复核就绪、gold_validated、契约冻结和ready新增均0。未运行Agent、模型比较或消融。','',
        '| 维度 | 上轮快照 | 本轮实测 | 新增证据 | 未达条件 |','|---|---:|---:|---|---|']
    for key,value in baseline.items():
        detail='B07-1原5ms完整解、9测点和哈希绑定检查点血缘' if key=='gold_generated' else '3组资产与第三轮完整文件清单/提取哈希一致' if key=='visual_confirmed_R3_assets' else '30题逐题机器复核包与客观证据门禁'
        missing='物理、敏感性、守恒、阈值依据及科学审批未齐' if key in ('scientific_review_ready','gold_validated','contract_frozen','ready','blocked') else '完整条件/数值证据仍有缺口'
        lines.append(f'| {key} | {value} | {counts[key]} | {detail} | {missing} |')
    lines+=['',f"运行记录{summary['run_receipt_count']}份，其中solver_completed={summary['completed_solver_record_count']}；任务匹配完整Gold={counts['gold_generated']}道；R3描点资产仍6包，视觉确认3包，正式可评分实验资产0。统计层级不混用。",'',
        'A10第三层：9小时预算终止，实到2.484ms/3ms；B07-2：3小时续算预算终止，实到3.694169ms/5ms。已归档终止回执及原生场，不将停止叫作仍在运行。远端当前无求解作业；本轮未新增求解。',
        '', 'A02确认Figure16 IRSN0.27m五个对数轴压力比；A04确认Figure3右上day1/B1/trial2局部曲线；A05只确认Figure6右下location4/FF02。其余location1–3未扩展确认。原始数据、图、quality元数据和历史提取记录原样保留，新增视觉侧记不冒充科学批准。',
        '', '新增实现：操作员续算原始输入/检查点血缘核验；同快照动态多相闭合检查及P接口（无默认容差）；非发布科学证据就绪门禁；21道完整候选的实际静态/楔形/动态物理适配与源质量支持检查；B03全过程保存场闭合、B10同时间同单元热力学、A03四重复原始通道接口审核。',
        '', '来源续查保留8次直接请求、一次HTTPS重试和一次公开Range回执；未得到新增同工况可评分实验数据。A06/A09期刊OA元数据closed；A07原文入口403；A08简报两次均只返回1MiB且解析失败，Range被忽略，不能当完整PDF。',
        '', '[全部30题工况/等级/契约/阈值/隔离/下一证据](scientific_review_readiness.md)；[具体人工选择及留空签署栏](human_review_decisions.md)；[机器总账](../references/review/round4/delivery-summary.json)。',
        '', 'Dev6/Test24及来源族不变。Dev两道Advanced A02/A04尚无完整Gold，Basic两道B03有物理问题，B07-2未完成；正式端到端调试资源仍不足。未为工程方便移动Test。',
        '', '完整测试/JUnit、真实17组件控制、5项R3拒绝控制、audit及预期退出2的release gate以本轮归档software-verification.json为准。构建验收与科学验收分别记录，Benchmark未满足发布条件。',
        '', '归档：`graduation-experiment-results/chapter3_end_to_end_evaluation/benchmark_build_v1_20261023_round4/`。本地工程仍为未跟踪目录，未commit/push、重置、清理用户改动或删除远端作业/输出。']
    (ROOT/'docs/delivery_report.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    append_round4(ROOT/'docs/gold_scientific_validation.md',
       '## 第四轮真实证据（2026-10-23）\n\nB07-1已完成原5ms且逐文件验证原始物理输入和检查点血缘，完整候选21道。A10第三层与B07-2均预算终止，仍缺完整窗口。\n\n'
       'B03两变体初始闭合残差为0，首保存时刻分别0.0848104/0.0686758，末场0.0906383/0.1118111；源码needSolve由fvModels/fvConstraints字段集合决定，不由fvSolution里是否写diagonal决定。运行时needUpdate未观测，不宣称Bug已定位。原始RK阶段相质量边界通量未保存，不能用稀疏phi重建。\n\n'
       'B10同时间同单元的T/p/rho/alpha/rhoE已核对，EOS字典一致，Minmod保持独立诊断；原版1.8ms约127687K、诊断3ms约24480K，不解除热力学问题。A03分别保留离散楔质量、角度缩放和旋转体质量，四次原始压力/触发未拟合零点。\n\n'
       '21道候选逐题完成适用的静态/楔形/动态诊断；两相alpha.air由原生求解器补量生成且未保存，不能伪造独立双相闭合观测。空间/时间步/边界敏感性、物理适用性和阈值依据仍缺。详见[逐题就绪表](scientific_review_readiness.md)与`references/review/round4/science/`。')
    append_round4(ROOT/'docs/experimental_data_digitization_report.md',
       '## 第四轮视觉确认登记（2026-10-23）\n\nA02 Gavart Figure16 IRSN0.27m、A04 Figure3右上day1/B1/trial2局部、A05 Figure6右下location4/FF02三组已登记visual_review_user_confirmed，且全部图/数据绑定与第三轮归档SHA256一致。原对话精确时间不可得，事件时间留空，只记录本次登记时刻；姓名/签名留空。\n\n'
       '每组目录新增`visual_review_user_confirmation.json`，总索引`references/review/round4/visual-review-index.json`。不再要求这三组重复视觉核对；A05 location1–3仍未确认。原quality.review仍表示完整科学/测量质量审查pending，不能把它解释成撤销视觉确认。\n\n'
       '原生119.1007kPa、表119kPa与重采样113.0358kPa仍分别保留；A02压力比不转Pa；A04局部不补全。新增正式可评分实验资产0，物理/测点/零点/提取限值未匹配。')
    append_round4(ROOT/'docs/metrics_spec.md',
       '## 第四轮适配（2026-10-23）\n\nC/M/E/O/P/N继续分别为configuration/mesh/execution/output/physical/gold_numeric。`phase_closure.py`独立核查同快照多相之和；不裁剪alpha、不提供默认接受epsilon。正式P使用时必须显式给出maximum_absolute_residual与rationale；当前B03不自动放宽或冻结。\n\n'
       '`restart_lineage.py`只认证操作员Gold构建的原始输入、保留初场、检查点与原压力前缀，不能作为正式Agent多段执行认证。`scientific_readiness.py`核查十项客观证据及SHA256，scientific_review_ready不包含人工审批、不意味着gold_validated或ready。\n\n'
       '视觉确认侧记与完整R3科学准入分开，visual_review_user_confirmed不能满足approved科学review门禁。三种comparison及原生峰/显示重采样、固定时间窗、R2标量优先等规则保持。')
    append_round4(ROOT/'docs/source_verification.md',
       '## 第四轮来源实际回执（2026-10-23）\n\n见`sources/round4/`及`references/review/round4/source-integrity/verification.json`。A06会议PDF本地403、期刊OA元数据closed；A07 CORE/Cranfield403；A09出版社403、OA元数据closed。A08 CORDIS官方最终报告HTTP200，但未含可直接匹配的压力数组；pilot简报HTTP200两次返回相同1MiB无EOF并解析失败，Range返回200而无Content-Range，未拼造完整文件。没有新增可用于正式实验误差的条件。')
    print(counts)


if __name__=='__main__':main()
