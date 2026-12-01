"""Reconcile all30 tasks from authenticated construction and scientific evidence.

Original physical inputs, contracts, raw results, splits and review signatures
are preserved. The report does not adopt a diagnostic transport/model change.
"""
from pathlib import Path
from datetime import datetime,timezone
import copy,csv,json,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256,tasks
from evaluator.scientific_readiness import REQUIRED,assess_scientific_readiness
from evaluator.split_audit import audit_splits
OUT=ROOT/'references/review/round6';DOC=ROOT/'docs';DATE='2026-10-27'
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
def append(path,text):
    marker='<!-- ROUND6 UPDATE -->';old=path.read_text(encoding='utf8').split(marker)[0].rstrip() if path.exists() else ''
    path.write_text(old+'\n\n'+marker+'\n'+text+'\n',encoding='utf8')
def check(status,reason,files):return {'status':status,'reason':reason,'files':files}
def next_evidence(tid):
    specific={
      'A01':'保留原粗细峰差60.798%/134.853%/1092.100%。源质量一致仍不能消除源支持、采样和流场敏感性；先解开公共激活输运与焓重置问题，再进行独立空间验证。',
      'A02':'原生surfaceCheck确认半圆柱闭合；五点相对曲面坐标/法向保留。仍缺同工况Hexomax EOS/密度、半球/支架高度、全局源坐标与Patm数值；不得假定1bar或把标量变成时程。',
      'A03':'保留2ms完整候选和原试次。20g C4加作者2g雷管等效源、楔形源质量/旋转体积、NWLS差异与独立DAQ零点尚未闭合；同属公共激活输运风险。',
      'A04':'原200g TNT与5×2.5×10mm尺寸矛盾未解。已执行预先批准的独立球形C4作者候选完整5ms窗口求解尝试；仍不是实验复现，且不能转作Dev训练。',
      'A05':'A05全部25个原坐标已通过原生patchProbes表面身份测试；保留location4/FF02确认。仍缺m/46到纯PETN近似的完整初场/JWL转气体模型、独立触发时钟及到达算法；FF02首正相67与50ms累计正冲量141Pa·s不得混用。',
      'A06':'保留T形街区局部几何约束；C8/C10距离以C6为参照。原文PETN70/80mg冲突、爆源中心高度、混合材料EOS和完整测点坐标仍缺；不能把突出长度当中心高度。',
      'A07':'原Brittle实验几何/源模型/测点仍缺。已执行预先批准的独立六箱体作者候选1.5ms窗口求解尝试；不得用它或另一实验替换原任务。',
      'A08':'400kg TNT当量与13m仅为工程线索；不完整PDF仍标记不完整。缺选定工况的源形状/高度、开口、流场几何和压力测点，不能构造虚假复现。',
      'A09':'5试次/33测点仅为来源身份线索。缺选定试次、山墙/檐部完整几何、源模型和33点原始映射；另一篇防护墙论文不能补作该试验。',
      'A10':'保留原空间峰差65.894%/6.836%/10.016%。P1邻近源支持及双采样差21.489%仍在；229376单元第三网格仅到2.484/3ms。不能以细网或最近单元为真值。',
      'B01-1':'原64000/216000单元局部加密仍有P3峰差35.823%；不是全局r=2，不计算伪GCI。公共C4输运问题还会混入原网格比较。',
      'B01-2':'保留位置变体原完整候选；不能复用B01-1的敏感性结论，仍需本题空间、时间和边界验证及公共模型诊断。',
      'B03-1':'已定位原0.1/0.5ms及同初始网格静态0.1ms的最差闭合单元和实际组成。最大残差0.0848104/0.0906383/0.0867710；AMR不是必要条件，三相输运/热力学更新与未标定TNT动力学仍需诊断。',
      'B03-2':'已定位原0.1/0.5ms及静态0.1ms的闭合单元。最大残差0.0686758/0.1118111/0.0504052；保留原动态结果，不将静态对照当成功。',
      'B07-1':'原5ms完整候选及重启血缘保留。新增楔形实际质量/能量重算；静压与原实验总压定义、源支持、敏感性和公共激活输运风险未解。',
      'B07-2':'原5ms、9个测点及递归重启血缘已经重新通过真实输入/哈希/窗口核验，新增于此前21题快照之后。仍缺物理/敏感性/实验压力定义证据，不能因完成就批准。',
      'B10-1':'原3ms任务仅保存至1.8ms，热点127687K且约110.32MJ/kg内能；共享混合T不能按不活跃相豁免。Minmod/时间步对照独立保留，未完成窗口和未解热力学问题均阻止Gold。',
      'B10-2':'原3ms候选保留；保存场最高20362.5K，需结合实际密度/相组成/能量和EOS有效范围核查，仍缺本题完整敏感性证据。'}
    if tid in specific:return specific[tid]
    if tid[:3] in ('B02','B04','B05','B08','B09'):
        return '五步同模型场已发现0K。公共面插值→激活率越界→负温→焓重置路径已在B02-1直接闭合；本变体仍须保留自身适用的空间、时间步、边界与源质量/能量检查，未完成验证不能以重复一致替代。'
    return '本变体已重算源质量与保存场温度/组成；仍缺独立空间、时间步、边界与EOS适用范围证据，公共C4风险未解除。'

def main():
    recount=load(OUT/'gold-recount.json');complete={r['task_id']:r for r in recount['rows'] if r['complete_task_matched_candidate']}
    thermal=load(OUT/'temperature/index.json');temps={r['task_id']:r for r in thermal['tasks']}
    mass=load(OUT/'source-mass-energy/index.json');sources={r['task_id']:r for r in mass['tasks']}
    risk=set(mass['common_activation_path_task_ids']);basic=load(ROOT/'references/review/round5/basic/index.json')['runs']
    mechanisms=[proof(OUT/n) for n in ('C4-mechanism.json','C4-thermal-controls.json','temperature-policy-controls.json')]
    split=audit_splits();dump(OUT/'split-audit.json',split)
    author_snapshot=OUT/'author-candidates'/('snapshot-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    author_snapshot.write_bytes((OUT/'author-candidates/index.json').read_bytes())
    packets=[];progress=[];coverage=[];source_rows=[];items=tasks()
    with tarfile.open(OUT/'baseline-metadata.tar.gz') as tar:
        baseline_ids=[m.name.split('/')[2] for m in tar.getmembers() if m.name.startswith('references/gold/') and m.name.endswith('/reference.yaml') and load_manifest(tar,m).get('status')=='gold_generated']
    for task in items:
        tid=task['id'];gp=ROOT/task['reference']['gold_manifest'];gold=load(gp);old=load(ROOT/f'references/review/round5/tasks/{tid}.json')
        checks=copy.deepcopy(old['objective_checks']);files=[];temperature=temps[tid];source=sources[tid]
        if tid in complete:
            evidence=[proof(OUT/'gold-recount.json'),complete[tid]['original_build'],complete[tid]['run_receipt']]
            for key in ('complete_task_matched_run','reference_identity','all_required_sensors'):
                checks[key]=check('passed','Declared original candidate input, raw hashes and all original numerical sensor windows verified; experimental equivalence remains a separate model/mapping condition.',evidence)
        else:checks['complete_task_matched_run']=check('pending','No complete original task-matched physical window is authenticated.',[proof(OUT/'gold-recount.json')])
        tp=OUT/'temperature'/(tid+'.json');files.append(proof(tp))
        if source.get('source_check_completed'):
            sp=OUT/'source-mass-energy'/(tid+'.json');files.append(proof(sp))
            if source['initial_mass_constraint_status']=='passed':
                checks['source_mass_and_support']=check('passed','Actual mesh, source support and phase mass satisfy the existing IEEE754 construction constraint; this is not EOS calibration or convergence.',[proof(sp),source['source_diagnostics']])
            else:checks['source_mass_and_support']=check('pending','Actual wedge mass, angular-volume scaling and nominal source differences reported; physical source resolution/uncertainty not accepted.',[proof(sp),source['source_diagnostics']])
        if tid in risk:
            checks['model_applicability']=check('pending','The same Kurganov/Riemann activation path is present. Its observed transport/caloric failure requires independent repair validation, source/EOS applicability and a new version decision.',mechanisms+[proof(OUT/'source-mass-energy/index.json')])
            if temperature.get('nonpositive_T_early_screen') or temperature.get('nonpositive_T_saved'):
                checks['thermodynamics_and_conservation']=check('failed','Meaningful shared mixture temperature reaches0K in actual matched-model fields; a positive final field cannot erase the transient. The full native pressure causal control is materially sensitive.',[proof(tp),*mechanisms])
            else:checks['thermodynamics_and_conservation']=check('pending','Positive saved fields do not establish all-stage admissibility. Common transport risk, full RK source/energy budget and EOS temperature range remain unresolved.',[proof(tp),*mechanisms])
        if tid.startswith('B03'):
            bp=OUT/'B03'/(tid+'.json');files.append(proof(bp));checks['thermodynamics_and_conservation']=check('failed','Native three-phase closure residual remains near0.05–0.11, including the exact initialized static-mesh control.',[proof(bp)])
        if tid in ('A02','A05'):files.append(proof(OUT/'surface-mapping-result.json'))
        if tid in ('A04','A07'):files.append(proof(author_snapshot))
        checks['threshold_basis']=check('pending','No independent, frozen task-specific pressure/convergence acceptance basis. Absolute Kelvin positivity, phase identities and IEEE construction checks do not supply a pressure error tolerance.',[proof(ROOT/task['private_contract'])])
        assessment=assess_scientific_readiness(checks,ROOT);reason=next_evidence(tid)
        packet={'task_id':tid,'round':'round6','updated_at':DATE,'split':task['split'],'level':task['level'],
            'objective_checks':checks,'objective_evidence_assessment':assessment,**assessment,'next_evidence':reason,
            'supporting_evidence':files,'prior_scientific_packet':proof(ROOT/f'references/review/round5/tasks/{tid}.json'),
            'original_physical_input_unchanged':True,'reviewer':None,'signed_utc':None,'researcher_choice':None,
            'original_contract':proof(ROOT/task['private_contract']),'common_C4_transport_risk':tid in risk}
        dest=OUT/'tasks'/(tid+'.json');dest.parent.mkdir(exist_ok=True);dump(dest,packet);p=proof(dest)
        cp=copy.deepcopy(task['construction_progress']);cp.update(updated_at=DATE,reference_run_complete=tid in complete,gold_generated=tid in complete,
            scientific_review_ready=assessment['scientific_review_ready'],scientific_review_status=assessment['status'],
            round6={'evidence_packet':p,'next_evidence':reason,'common_C4_transport_risk':tid in risk},
            technical_actions=assessment['technical_blockers'],blocked_reasons=[reason,*assessment['technical_blockers']])
        task['construction_progress']=cp;task['unresolved']=[reason,'客观科学证据、人工科学批准与正式合同冻结分别记录；目前没有正式ready任务。']
        gold['scientific_review_readiness']={**assessment,'packet':p};gold['round6_evidence']=files;gold['unresolved']=task['unresolved']
        dump(gp,gold);dump(ROOT/f'tasks/{tid}/task.yaml',task);packets.append(packet);progress.append({'task_id':tid,**cp})
        original_contract=load(ROOT/task['private_contract']);done=[r['check'] for r in basic if r['task_id']==tid and r.get('complete_target_window')]
        coverage.append({'task_id':tid,'split':task['split'],'level':task['level'],'complete_original_candidate':tid in complete,
            'scientific_review_ready':assessment['scientific_review_ready'],'human_approval':'pending','common_C4_transport_risk':tid in risk,
            'complete_sensitivity_runs':done,'required_checks':{'space':'Actual source support, solid geometry, all required pressure quantities on independent meshes; no invented uniform refinement ratio or GCI.',
                'time_step':'Half maximum dt/Co, same physical window and pressure definitions; normal termination is insufficient.',
                'boundary':'Closed cases require actual wall flux/mass/energy checks. Open cases require domain sensitivity and phase-resolved outer flux; end-step flux is not exact RK quadrature.',
                'source':'Actual FV phase mass/support and initial energy identity; angular wedge mass/revolution scaling separated.',
                'thermal':'Shared T applies to positive-density mixture, independent phase T uses native residualAlpha. Check transient states, active mass, EOS caloric domain and corrections.',
                'pressure':'Numerical Gold comparison and experiment comparison use separate identities, eligibility and uncertainty.'},
            'original_comparisons':original_contract.get('comparisons',[]),'original_field_bounds':original_contract.get('field_bounds',[]),
            'pressure_threshold_basis':'pending independent physical/numerical uncertainty justification; not fitted to unfrozen Test results',
            'experimental_formal_eligibility':False,'evidence_packet':p})
        source_rows.append({'task_id':tid,'source_refs':task['source_refs'],'source_verification':task.get('source_verification'),
            'source_family_id':task['source_family_id'],'construction_family_id':task.get('construction_family_id'),
            'new_source_geometry_or_material_evidence':files,'next_source_or_physics_evidence':reason,'experimental_equivalence_approved':False})
    counts={'planned':len(progress),'source_verified':sum(bool(r['source_verified']) for r in progress),
        'reference_inputs_built':sum(bool(r['reference_input_built']) for r in progress),'gold_generated':len(complete),
        'candidate_complete_runs':len(complete),'scientific_review_ready':sum(p['scientific_review_ready'] for p in packets),
        'contract_frozen':sum(load(ROOT/t['private_contract']).get('frozen') is True for t in items),
        'gold_validated':sum(r.get('gold_validated') is True for r in progress),'ready':sum(t['status']=='ready' for t in items)}
    remote=load(OUT/'remote/latest.json');collector=load(OUT/'collector/latest.json')
    summary={'captured_utc':datetime.now(timezone.utc).isoformat(),'counts':counts,'baseline_candidate_gold_ids':sorted(baseline_ids),
        'new_original_gold_this_round':sorted(set(complete)-set(baseline_ids)),'candidate_gold_ids':sorted(complete),
        'scientific_review_ready_ids':[p['task_id'] for p in packets if p['scientific_review_ready']],
        'difference_from_earlier_21_snapshot':{'task_id':'B07-2','completed_utc':complete['B07-2']['run_completed_utc'],'physical_window_s':[0,.005],
            'reason':'The earlier21 snapshot predates the later original5ms restart completion. This round starts from22; no diagnostic or incomplete window adds Gold.'},
        'source_mass_checks':mass['source_checks_completed'],'common_C4_transport_risk_ids':sorted(risk),
        'direct_nonpositive_temperature_screen_ids':[r['task_id'] for r in thermal['tasks'] if r.get('nonpositive_T_early_screen')],
        'formal_scoreable_experimental_assets':0,'visual_confirmed_assets':3,
        'author_candidate_snapshot':proof(author_snapshot),
        'remote_snapshot':proof(OUT/'remote'/next(p.name for p in sorted((OUT/'remote').glob('20*.json'),reverse=True))),
        'remote_capture_utc':remote['captured_utc'],'active_cfd_at_snapshot':remote['processes'],'collector_snapshot':collector,
        'split':split,'agent_experiments':0,'paid_model_calls':0,'original_model_adopted_revision':False,
        'Test_agent_results_used_for_tuning':False,'scope':'Operator reference diagnostics only; no Agent experiments or formal task/model/threshold adoption.'}
    dump(OUT/'delivery-summary.json',summary);dump(OUT/'metric-and-physics-matrix.json',{'tasks':coverage,'original_contracts_modified':False})
    dump(OUT/'source-verification.json',{'tasks':source_rows,'registry':proof(ROOT/'sources/registry.yaml'),'source_pdfs_replaced':False})
    dump(DOC/'construction_progress.json',{'date':DATE,'counts':counts,'tasks':progress,'count_policy':'Only authenticated complete original candidates; no diagnostic/author surrogate counted.'})
    write_docs(summary,packets,coverage)
    print('Round6 all30 reconciled',counts,'new original Gold',summary['new_original_gold_this_round'])

def load_manifest(tar,member):return json.loads(tar.extractfile(member).read().decode('utf8'))

def write_docs(s,packets,coverage):
    c=s['counts'];stamp=s['remote_capture_utc'];active=len(s['active_cfd_at_snapshot']);ready=s['scientific_review_ready_ids']
    table=['| 任务 | 完整原候选 | 科学复核就绪 | 下一证据 |','|---|---:|---:|---|']
    for p in packets:table.append(f"| [{p['task_id']}](../references/review/round6/tasks/{p['task_id']}.json) | {'是' if p['task_id'] in s['candidate_gold_ids'] else '否'} | {'是' if p['scientific_review_ready'] else '否'} | {p['next_evidence']} |")
    text='\n'.join(table)
    (DOC/'construction_progress.md').write_text('# 第六轮逐题进度（2026-10-27）\n\n完整候选与科学有效性分开计数；全部30题保留原物理输入、合同与来源族。\n\n'+text+'\n',encoding='utf8')
    (DOC/'scientific_review_readiness.md').write_text(f'''# 科学复核就绪：客观证据门（2026-10-27）

当前 **{len(ready)}/30**。`scientific_review_ready` 只表示提交人工科学复核所需的十类客观证据齐全，不表示已获人工批准。人工签名不作为该客观证据门的前置条件；`human_scientific_approval`、`gold_validated`、合同冻结和正式`ready`另行记录。

本轮没有首批就绪任务，原因是实际热力学/闭合异常、未闭合的空间/边界/时间步误差与独立阈值依据，不能归因为“尚无人签字”。同输入重复一致、末场正温或正常结束均不能替代这些条件。

客观门实现见[evaluator](../evaluator/scientific_readiness.py)，逐题十项证据及原始哈希见下表链接。共用混合温度不得采用不活跃相豁免。上风五步诊断通过只覆盖短时采样约束，不改变就绪状态。

{text}
''',encoding='utf8')
    (DOC/'gold_scientific_validation.md').write_text(f'''# Gold 科学验证（2026-10-27）

独立重算：完整原任务候选 **{c['gold_generated']}/30**，科学复核就绪 **{c['scientific_review_ready']}/30**，正式科学批准仍无。逐项证据见[重算回执](../references/review/round6/gold-recount.json)、[源质量/能量](../references/review/round6/source-mass-energy/index.json)、[全部保存场温度](../references/review/round6/temperature/index.json)。

公共路径的直接证据已闭合到面/单元/守恒场：26.4ns，B02-1单元3347的C4质量分数约99.78%。面9674的两侧lambda为0.000319和1，有符号通量约5.99754与−5.99963m³/s，净量约−0.00208968m³/s；Kurganov插值得到面lambda≈2870.155。相质量通量相乘后，六面通量重建出原生激活散度约−1.26332353016×10¹¹kg/(m³·s)，与记录值一致。单元lambda在输运中越过1后被限回1，而该单元的输运前化学反应率为0。

随后产品EOS零温冷能对应焓约2.3598MJ/kg，高于当时约0.2276MJ/kg焓；THE直接求出约−1524.6K。原生TLow=0分支重置焓，首次3个单元增加约332029J内能。`compressibleBlastSystem::decode`将修正后的e写回rhoE。这是有质量、影响EOS和流场的混合热力学问题；初始混合温度为正，不能归为不活跃相显示或仅文件初始化问题。

完整1.5ms记录对照与原B02-1的89个共同输出文件逐字节一致。只关闭焓重置的非物理因果对照，三点峰值变化47.25%/59.77%/48.49%，正冲量变化60.34%/30.86%/4.63%。因此该路径影响压力Gold。该对照仍有负温/零温，不是修复。原生每次corrector内能修正的未加RK权重合计约7.94MJ，不能当作净物理能量增量；原生五步守恒场则直接记录了不同版本的总能量差。

独立上风诊断仅改变激活输运离散，前五步最低温约253.735K、焓重置为0；没有提高TLow、裁剪输出或放宽条件。它尚未完成原窗口、网格/时间步/边界及EOS适用性验证，未获采用。公共路径涉及21个已有输入任务，其中20个已有完整候选；直接短时0K证据覆盖10个优先Basic变体，不能声称其余全部任务均已实测同一异常。

高温仍作为真实混合场证据保留：B04/B05/B06-1/B10等需结合逐单元密度、相质量分数与内能判断。B10-1保存场最高127687K；原3ms窗口仍未完成，且材料EOS温度有效范围未建立。后态满足JWL热量恒等式不能证明前态可接受，也不能证明科学有效。

原16/40项优先Basic完整验证及全部比较保留。B02-1空间峰差约8.60%/20.99%/10.55%；B04-1外移边界后P2/P3峰差约97.83%/84.74%；B05-1空间峰差约41.21%/9.59%/59.40%；B08-1空间峰差约15.46%/36.93%/4.44%。这些是观测差异，不是已接受的误差限。剩余23项未派发、B04-1空间算例到1.438/1.5ms即预算结束；其未完成部分不能计为验证通过。

B03已新增各自真实网格上的闭合异常单元、组成、体积和质量定位；静态对照仍失败，AMR不是必要条件。A01/A10/B01空间问题及B10热点均未用改配置冒充解除。楔形A03/B07质量同时保留有限体积扇区、360/角度缩放与轴对称旋转定义，避免把扇区质量误当完整装药。

可复现分析：
```powershell
python tools/round6_recount_gold.py
python tools/round6_analyze_thermal_controls.py
python tools/round6_analyze_transport.py
python tools/round6_temperature_inventory.py
python tools/round6_source_mass_energy.py
python tools/round6_b03_localize.py
python tools/round6_analyze_surface_mapping.py
python tools/round6_check_temperature_policy.py
python tools/write_round6_report.py
```

构建/部署脚本拒绝覆盖既有组号；重建受控计算须采用新的明确版本目录。全套原输入、方法拦截源码、编译记录、环境、原生场和压力测点均在round6证据中。没有Agent或论文结果生成。
''',encoding='utf8')
    (DOC/'delivery_report.md').write_text(f'''# 第六轮实际交付：公共物理/数值模型诊断与科学验证

本轮确认公共Kurganov/Riemann激活输运可产生远超[0,1]的面插值和单元激活率，继而造成真实混合负温与焓重置；完整压力对照证实其影响Gold。原模型、Gold和失败结果均保留，未采用诊断版本。

| 项目 | 实测状态 |
|---|---|
| 完整原任务Gold候选 | {c['gold_generated']}/30；本轮新增原任务Gold 0 |
| 21→22差异 | B07-2于2026-10-25 12:02:01 UTC完成原5ms和全部9测点，晚于此前21题快照 |
| 科学复核就绪 | {c['scientific_review_ready']}/30；客观证据不足，与人工是否签字分开 |
| 科学批准/正式ready | 0/0；未伪造人工批准 |
| 源质量/材料输入重算 | 21题；另有B03三相与7项未完整材料任务分别记录 |
| 正式可评价实验资产 | 0；原三组视觉确认版本保留，不重复审核 |
| Dev/Test | 6/24，来源及构造族隔离通过；未运行Agent或按Test性能调参 |

已实际完成：多版本方法拦截编译、原生等价性核验、阶段与六面通量跟踪、原1.5ms压力因果对照、全部30题温度适用性盘点、源质量/能量重算、B03异常单元定位、A02/A05原生表面检查及A05全部25测点原坐标patchProbes测试。详见[科学验证](gold_scientific_validation.md)、[逐题进度](construction_progress.md)及[机器总账](../references/review/round6/delivery-summary.json)。

首批科学复核就绪候选目前为空。B02-1虽已收集重复、空间、时间步和边界四类运行，仍被实测热力学异常和未建立的独立误差依据阻止。其余任务不能因暂未见异常而通过。

压力对照中，只关闭焓重置使三测点峰值改变47.25%/59.77%/48.49%；该版本本身不物理，只用于因果诊断。上风候选前五步无温度限制触发，但尚未验证原窗口和收敛性，不能替换原Gold。已查到的公共路径风险覆盖21题，直接0K短时证据覆盖10题，二者清单分开。

A04/A07独立作者候选已按原声明5ms/1.5ms目标启动有界求解；不替换实验任务、不算实验数据、不增加30题Gold。A02仍缺Hexomax模型与源高度/Patm；A05已有实际边界采样映射，但仍缺PETN近似/转气体初场和独立时钟；A06–A09来源及几何缺口逐题保留。

远端快照：`{stamp}`，相关原生进程{active}个。状态以[带时间戳快照](../{s['remote_snapshot']['path']})及[收集器心跳](../references/review/round6/collector/latest.json)为准。旧收集器“23项pending但whole_queue_completed=true”为预算结束被误写为队列完成；旧回执不改，当前逻辑已区分这两种状态。

研究者仍需决定：是否在完整验证后建立公共激活输运/材料模型的新正式版本及旧Gold处理方案；各任务独立误差预算和适用范围；A02/A04/A05等原实验材料/几何矛盾及无法取得原数据时的任务身份处理。A04/A07作者候选已获授权，本轮没有再次请求许可。人工科学批准仍等待客观证据闭合。

不开展Agent性能、消融、付费模型调用或论文结果生成。可复现命令、原始场/压力、源码执行路径和每题十项客观门均已归档。
''',encoding='utf8')
    append(DOC/'human_review_decisions.md','''## 2026-10-27 第六轮技术证据更新

沿用A02/A04/A05现有同版本视觉确认记录，不重复审核、不延伸批准到其他版本或工况。A04/A07作者候选继续执行既有授权；不转作实验复现或Dev训练。

本轮没有新增人工科学批准。公共C4输运/零温机制及压力影响已提供实证；上风与关闭焓重置均为独立诊断，没有被正式采用。`scientific_review_ready`只由十类客观证据决定，与人工批准独立。

待研究者作出版本与科学决定：公共输运/材料模型修订及原Gold身份；独立压力误差/收敛预算；原实验源模型、几何矛盾与数据取得边界。保留reviewer/signature为空，不能把技术报告当作人工签名。
''')
    append(DOC/'source_verification.md','''## 2026-10-27 第六轮来源与测点核查

新增实际原生证据：A02半圆柱和A05四立方体surfaceCheck闭合；A05原25坐标、原表面法向对应的patchProbes表面身份全部通过，未使用任意epsilon偏移。它是规定压力标签的采样测试，不是实验压力或Gold。

A02的Hexomax EOS/支架/全局源坐标/Patm、A04 TNT质量尺寸矛盾、A05材料初场与时钟、A06 RDX/PETN冲突、A07原Brittle数据、A08不完整原文和A09完整试验映射仍未解决。已有PDF未重复下载；来源缺项不填推测参数。完整30题来源记录见`references/review/round6/source-verification.json`。
''')
    append(DOC/'data_metric_coverage.md','''## 2026-10-27 温度与评价适用性

共用混合T必须按实际混合密度判断；独立相温度才允许按其原模型residualAlpha限定适用区域。原合同仍不变；新opt-in规则与原生场正/负控制保存在round6。未知EOS上限保留为适用范围缺口，不设置事后高温通过阈值。

Gold-vs-Agent、Gold-vs-Experiment身份和资格互相独立；本轮没有Agent结果。A05规定标签的原生采样通过不等于实验可评分；R2表不能产生时程NRMSE，A02比值标量不能产生到达/冲量。逐题指标、检查与阈值依据见`references/review/round6/metric-and-physics-matrix.json`。
''')
    with (DOC/'round6_metric_checks.csv').open('w',encoding='utf-8-sig',newline='') as f:
        names=['task_id','split','level','complete_original_candidate','scientific_review_ready','human_approval','common_C4_transport_risk','pressure_threshold_basis','experimental_formal_eligibility']
        w=csv.DictWriter(f,fieldnames=names);w.writeheader();w.writerows({k:r[k] for k in names} for r in coverage)

if __name__=='__main__':main()
