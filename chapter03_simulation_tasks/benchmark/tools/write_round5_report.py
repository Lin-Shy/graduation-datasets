"""Reconcile all30 task metadata from real evidence; preserve physical inputs.

This writer never freezes a threshold, signs a review, or promotes auxiliary
author cases into official experimental tasks. It can produce live snapshots.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,copy,csv,json,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256,tasks
from evaluator.scientific_readiness import assess_scientific_readiness
from tools.register_round5_b07 import register
OUT=ROOT/'references/review/round5';DATE='2026-10-25'
PRIORITY=[f'B{i:02}-{v}' for i in (2,4,5,8,9) for v in (1,2)]
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
def available(p):return load(p) if p.exists() else {}
def append(path,text):
    old=path.read_text(encoding='utf8');marker='<!-- ROUND5 UPDATE -->'
    if marker in old:old=old.split(marker)[0].rstrip()+'\n'
    path.write_text(old+'\n'+marker+'\n'+text+'\n',encoding='utf8')
def check(status,reason,files):return {'status':status,'reason':reason,'files':files}
def next_action(tid,generated,basic,aux,special,remote):
    if tid in PRIORITY:
        done=sorted(r['check'] for r in basic if r['task_id']==tid and r['complete_target_window'])
        missing=[k for k in ('repeat','space','timehalf','boundary') if k not in done]
        early=available(OUT/'priority-physics'/(tid+'.json'))
        zero=early.get('nonpositive_temperature_detected',False) or any(r['task_id']==tid and r.get('all_step_extrema',{}).get('T',{}).get('minimum',1)<=0 for r in basic)
        return ('完整验证运行已归档：'+(', '.join(done) or '尚无')+'；'+
            ('尚缺完整 '+', '.join(missing)+' 配对证据。' if missing else '四类运行齐全，敏感性接受依据仍需闭合。')+
            ('已实测早期T达到0 K，须定位温度限制及内能修正，不能以末场正值替代全过程物理检查。' if zero else '')+
            '开放边界通量为步末诊断；未证明精确RK收支，正式误差限未冻结。')
    if tid in ('B03-1','B03-2'):
        row=next((r for r in special.get('tasks',[]) if r['task_id']==tid),{})
        saved=next((h for h in row.get('history',[]) if h['time_s']==.0001),{})
        if saved:
            return (f"同初始网格/字段的静态对照在0.1ms相闭合残差{saved['static']['maximum_absolute_residual']:.8f}；AMR不是异常发生的必要条件。"
                '已保留原始动态结果、静态检查点和诊断问题已回答的停止回执；needUpdate、相通量与激活输运尚未唯一归因，TNT动力学未标定。对照不计原任务成功。')
    if tid=='A10':
        dual=available(OUT/'special/A10-dual-sampling.json')
        if dual.get('sensors'):
            diff=' / '.join(f"{s['peak_difference_percent_relative_to_cellPoint']:.3f}%" for s in dual['sensors'])
            return ('同一流场双采样完整3ms已完成，各点cellPoint/nearestCell峰值差'+diff+'；原cellPoint原生压力是否逐字节一致：'+str(dual['same_native_cellPoint_as_original_bytes'])+
                '。P1邻近初场C4支持差异及粗细65.894%峰差仍在，采样方案均不自动成为真值。')
    reasons={
      'A01':'源质量及体积加权质心在粗细网格一致，测点相邻初场为纯空气；这不解释峰值差60.798%/134.853%/1092.100%。仍需分开量化源支持、采样和流场误差，细网格不作真值。',
      'A02':'保留原Figure16确认；已建半圆柱相对几何STL及K3/K4/K6/K7/K8角度/法向映射，原文已核验峰值超压/Patm定义。仍缺同工况Hexomax EOS/密度、源支架/中心高度、全局坐标与Patm实测值，不能填1bar或把标量变成时程。',
      'A03':'保持原4ms完整候选及四份原始试次；22g作者等效源、楔质量、论文JWLS差异及独立DAQ零点/基线尚未闭合。',
      'A04':'原TNT 200g与打印mm尺寸矛盾未解。已另建0.2kg球形C4作者候选；它不是实验复现，且共享Test构造族，禁止作为Dev训练或原A04替代。',
      'A05':'保留location4/FF02原确认。新取得官方MSB450扩展报告，作者0.344kg纯PETN近似及shot10/location4的25测点标量已映射，24行实验可靠；FF02首正相67与至50ms总正冲量141Pa-s分开。完整JWL/转气体初场、表中到达算法及独立时钟仍未闭合。',
      'A06':'形成带来源页码的局部几何/距离约束；C8/C10距C6不能写成距爆源。RP83的PETN70/80mg冲突、源中心高度、混合EOS及完整坐标仍缺。',
      'A07':'另建六箱体不规则街区作者候选，几何/源/测点均显式自建；不替换原Brittle实验，原始几何、爆源及测点数据仍缺。',
      'A08':'仅保留400kg/13m工程线索；缺源形状、高度、流场几何/开口和同工况压力测点，原简报不完整文件不当作完整PDF。',
      'A09':'五试次、33测点身份与完整映射分开；仍缺选定试次、屋檐/坡屋顶几何、源模型及33测点压力，刚性流场不评价结构损伤。',
      'A10':'粗网格P1相邻控制体有0.00175497初始C4，细网格相邻体为0；同质量/质心不能排除采样/源支持影响。双采样控制独立保存，原P1空间差65.894%未自动解除。',
      'B01-1':'实际粗细64000/216000单元及源质心/质量已核对；局部各向加密不是全局r=2，P3峰值差35.823%仍未收敛，不计算假GCI。',
      'B01-2':'保留本变体完整Gold；源位置变体不能复用B01-1的敏感性或误差限，仍缺本变体的适用性与配对验证。',
      'B03-1':'保留原动态网格结果；独立静态初始网格控制用于判断AMR是否为必要条件。原0.1ms闭合残差0.0848104，末场0.0906383；needUpdate运行分支和RK相通量仍未直接观测。',
      'B03-2':'保留原动态网格结果；独立静态控制不作原任务成功。原0.1ms闭合残差0.0686758，末场0.1118111，TNT动力学仍为未标定示例。',
      'B07-1':'原5ms完整候选及单次续算血缘保留；楔源质量、空间/时间步/边界、重复性及静压与原实验总压定义差异未解除。',
      'B10-1':'原版1.8ms热点约127687K，扣除动能后仍约110.32MJ/kg内能；Minmod及减半时间控制保持独立诊断，均不能覆盖原未完成任务。',
      'B10-2':'保留本变体原3ms完整候选；不能从B10-1诊断推定本题科学通过，仍缺本题空间、时间步、边界和热力学适用性证据。'}
    if tid=='B07-2':
        row=next((r for r in remote.get('runs',[]) if r['group']=='20261025-b07-r5-2' and r['case']=='B07-2'),{})
        return ('原5ms和全部9测点已完整生成并核验多次重启血缘；仍待楔形物理、敏感性和科学批准。' if generated else
                '原5ms目标不变；从完整3ms检查点独立续算，最近实测'+str(row.get('last_observed_time_s'))+'s。未完成窗口不计Gold；0–3ms原生前缀已精确拼接验证。')
    return reasons.get(tid,'保留原完整Gold；本变体仍缺空间、时间步及边界配对验证、模型适用范围与独立误差限。公共C4模型温度下限源码已核查，不推定本题全过程温度合格。')

def reconcile():
    registration=register();remote=available(OUT/'remote/latest.json')
    index=available(OUT/'basic/index.json');basic=index.get('runs',[])
    aux=available(OUT/'special/advanced-preflights.json').get('candidates',[])
    special=available(OUT/'special/B03-static-controls.json');packets=[];progress=[]
    for t in tasks():
        tid=t['id'];gpath=ROOT/t['reference']['gold_manifest'];g=load(gpath)
        cp=copy.deepcopy(t.get('construction_progress',{}));generated=bool(cp.get('gold_generated'))
        packet=copy.deepcopy(load(ROOT/f'references/review/round4/tasks/{tid}.json'))
        checks=packet['objective_checks'];runs=[r for r in basic if r['task_id']==tid];evidence=[]
        for r in runs:
            p=OUT/'basic'/(r['case']+'-observations.json')
            if p.exists():evidence.append(proof(p))
        if generated:
            run=g.get('construction_run',{});audit=available(ROOT/run.get('audit',{}).get('path','__none__'))
            files=[r for r in (run.get('audit'),run.get('csv')) if r]
            if audit.get('solver_completed'):
                checks['complete_task_matched_run']=check('passed','原完整任务窗口及构建身份保留，科学批准独立。',files)
            if audit.get('sensors') and all(s['window_s'][0]==0 and s['window_s'][-1]>=audit['target_time_s'] for s in audit['sensors']):
                checks['all_required_sensors']=check('passed','原测点全窗口均已归档；不是从单点推及其余测点。',files)
        for r in runs:
            if not r['complete_target_window']:continue
            ev=proof(OUT/'basic'/(r['case']+'-observations.json'))
            if r['check']=='repeat' and r.get('repeatability',{}).get('status')=='passed':
                checks['repeatability']=check('passed','同物理输入/二进制/运行库，原生压力及CSV逐字节相同；未放宽容差。',[ev])
                g['repeatability']={'status':'passed','files':[ev],'basis':r['repeatability']['basis'],'scope':'operator pressure reproducibility; not scientific approval'}
            if r['check']=='timehalf':
                checks['time_step_sensitivity']=check('passed','任务匹配的减半时间控制与全部测点差异已实测；passed只表示该证据项已采集，数值可接受性及限值尚待独立判断。',[ev,proof(OUT/'basic'/(tid+'-timehalf.json'))])
            if r.get('all_step_extrema',{}).get('T',{}).get('minimum',1)<=0:
                checks['thermodynamics_and_conservation']=check('failed','全过程原生T最小值达到0 K；温度/内能修正影响尚未量化。步末通量也不等于RK阶段精确收支。',[ev,proof(OUT/'native-sampling-thermo/capture.json')])
        pair=[r for r in runs if r['complete_target_window'] and r['check'] in ('space','boundary')]
        if {r['check'] for r in pair}=={'space','boundary'}:
            checks['mesh_and_boundary_sensitivity']=check('passed','网格与外移边界两类完整配对及全部测点差异已采集；不代表已证明收敛或通过科学精度要求。',
                [proof(OUT/'basic'/(tid+'-'+r['check']+'.json')) for r in pair])
        if evidence:
            g['round5_validation_evidence']=evidence
            g['sensitivity_review']={'status':'pending','files':evidence,'meaning':'Measured diagnostic comparisons; no frozen scientific acceptance limits.'}
        early=OUT/'priority-physics'/(tid+'.json')
        if early.exists() and available(early).get('nonpositive_temperature_detected'):
            ev=proof(early);evidence.append(ev)
            checks['thermodynamics_and_conservation']=check('failed','同源/模型/几何五步原生场已实测T=0K；短诊断不替代完整任务，也不解除其余敏感性检查。',[ev,proof(OUT/'native-sampling-thermo/capture.json')])
            g['round5_validation_evidence']=evidence
        reason=next_action(tid,generated,basic,aux,special,remote)
        assessment=assess_scientific_readiness(checks,ROOT)
        packet.update(updated_at=DATE,round='round5',objective_checks=checks,objective_evidence_assessment=assessment,
            scientific_review_ready=assessment['scientific_review_ready'],human_scientific_approval='pending',
            scientific_review=assessment,technical_actions=[reason,*assessment['technical_blockers']],
            only_human_signoff_remaining=assessment['scientific_review_ready'],
            next_evidence=reason,round5_validation_evidence=evidence,
            actual_new_complete_checks=[r['check'] for r in runs if r['complete_target_window']],
            original_physical_input_unchanged=True)
        if tid in ('A04','A07'):
            packet['researcher_decisions']=['实验启发、自建Gold候选准备已获本轮用户授权；不再请求相同许可。',
                '原实验身份、作者候选正式采用/版本和来源族分集是独立决定；当前不替换原任务。',
                '补齐独立模型/数值证据后再作科学判断及阈值签核。']
        if tid.startswith('B03') and (OUT/'checkpoints/B03-static-checkpoint-analysis.json').exists():
            evidence.append(proof(OUT/'checkpoints/B03-static-checkpoint-analysis.json'))
            packet['supporting_evidence'].append(evidence[-1])
        if tid=='A02':
            p=ROOT/'references/construction/20261025-a02-relative-geometry/geometry-and-sensor-evidence.json'
            if p.exists():packet['supporting_evidence'].append(proof(p))
        if tid=='A05':
            p=ROOT/'references/experiments/round5-johansson-msb450-shot10/source-and-applicability.json'
            if p.exists():packet['supporting_evidence'].append(proof(p))
            p=ROOT/'references/construction/20261025-a05-geometry/geometry-and-sensor-evidence.json'
            if p.exists():packet['supporting_evidence'].append(proof(p))
        if tid=='B07-2':
            p=OUT/'B07-2-live-feasibility.json'
            if p.exists():
                packet['supporting_evidence'].append(proof(p));g['round5_resource_feasibility_evidence']=proof(p)
        if tid in ('A01','A10','B01-1','B10-1'):
            names=['targeted/source-and-probe-support.json'] if tid!='B10-1' else ['targeted/B10-internal-kinetic-energy.json']
            names += ['special/A10-dual-sampling.json'] if tid=='A10' else ['special/B10-timehalf-energy.json'] if tid=='B10-1' else []
            targeted=[proof(OUT/name) for name in names if (OUT/name).exists()]
            packet['supporting_evidence'].extend(targeted);g['round5_targeted_evidence']=targeted
        dest=OUT/'tasks'/(tid+'.json');dump(dest,packet);p=proof(dest)
        g['scientific_review_readiness']={**assessment,'packet':p}
        cp.update(updated_at=DATE,scientific_review_ready=assessment['scientific_review_ready'],scientific_review_status=assessment['status'],
            round5={'evidence_packet':p,'completed_validation_checks':packet['actual_new_complete_checks'],'next_evidence':reason},
            technical_actions=assessment['technical_blockers'])
        cp.setdefault('round4_blocked_reasons_retained',cp.get('blocked_reasons',[]))
        cp['blocked_reasons']=[reason,*assessment['technical_blockers'],'人工科学批准、完整契约冻结和正式运行隔离绑定仍为独立条件。']
        t['construction_progress']=cp;t['unresolved']=[reason,'完整科学接受限值未冻结，正式ready条件未齐。']
        g['unresolved']=t['unresolved']
        dump(gpath,g);dump(ROOT/f'tasks/{tid}/task.yaml',t)
        packets.append(packet);progress.append({'task_id':tid,**cp})
    counts={'planned':30,'source_verified':sum(bool(r['source_verified']) for r in progress),
        'reference_inputs_built':sum(bool(r['reference_input_built']) for r in progress),
        'gold_generated':sum(bool(r['gold_generated']) for r in progress),
        'candidate_complete_runs':sum(bool(r['reference_run_complete']) for r in progress),
        'scientific_review_ready':sum(bool(r['scientific_review_ready']) for r in progress),
        'contract_frozen':sum(bool(r['contract_frozen']) for r in progress),'gold_validated':0,'ready':0,'blocked':30,
        'visual_confirmed_R3_assets':3,'formally_scoreable_experimental_assets':0}
    dump(ROOT/'docs/construction_progress.json',{'date':DATE,'counts':counts,'tasks':progress,
        'count_policy':'Official30 tasks only; numerical verification repeats, preflights and separate author candidates do not increase task Gold coverage.'})
    summary={'updated_utc':datetime.now(timezone.utc).isoformat(),'counts':counts,'new_task_matched_gold':counts['gold_generated']-21,
        'registration':registration,'completed_priority_verification_runs':sum(r['complete_target_window'] for r in basic),
        'priority_verification_cases_prepared':40,'auxiliary_author_candidates':aux,'scientific_review_ready_ids':[p['task_id'] for p in packets if p['scientific_review_ready']],
        'remote_cfd_process_count':len(remote.get('processes',[])),'remote_capture_utc':remote.get('captured_utc'),
        'remote_new_run_records':len(remote.get('runs',[])),
        'source_family_mapping_unchanged':True,'agent_experiments':0,'paid_model_calls':0}
    summary['new_geometry_assets']=[proof(p) for p in [ROOT/'references/construction/20261025-a02-relative-geometry/geometry-and-sensor-evidence.json',ROOT/'references/construction/20261025-a05-geometry/geometry-and-sensor-evidence.json'] if p.exists()]
    screens=available(OUT/'priority-physics/index.json')
    summary['priority_physics_screens']={k:screens.get(k) for k in ('diagnostics_collected','nonpositive_temperature_tasks')}
    if screens:summary['priority_physics_screens']['evidence']=proof(OUT/'priority-physics/index.json')
    summary['new_source_R2_assets']=[proof(p) for p in [ROOT/'references/experiments/round5-johansson-msb450-shot10/source-and-applicability.json'] if p.exists()]
    summary['targeted_analysis_files']=[proof(OUT/name) for name in ('special/B03-static-controls.json','special/A10-dual-sampling.json','special/B10-timehalf-energy.json','special/B02-early-thermodynamics.json','targeted/source-and-probe-support.json') if (OUT/name).exists()]
    dump(OUT/'delivery-summary.json',summary)
    return summary,packets,basic

def write_reports(summary,packets,basic):
    counts=summary['counts'];remote=available(OUT/'remote/latest.json')
    ids=summary['scientific_review_ready_ids'];ready='、'.join(ids) if ids else '暂无（0/30）'
    capture=summary['remote_capture_utc'];active=summary['remote_cfd_process_count']
    newgold=summary['new_task_matched_gold']
    done=summary['completed_priority_verification_runs']
    (ROOT/'docs/delivery_report.md').write_text(f'''# BlastFoam-Agent-Bench 第五轮实际续建

科学复核就绪：**{ready}**。本轮新增原任务匹配完整Gold **{newgold}**，当前 **{counts['gold_generated']}/30**；人工科学批准、契约冻结及正式ready仍为0。优先Basic的40项独立验证中，已完整归档 **{done}** 项。未完成和排队作业不计Gold。

本报告绑定远端快照 `{capture}`：求解相关进程 {active} 个。它是明确时点的实测状态，后续变化由机器回执记录；不能将此快照写成所有数值验证已经完成。

| 维度 | 第四轮 | 当前 |
|---|---:|---:|
| planned | 30 | 30 |
| source_verified | 23 | {counts['source_verified']} |
| reference_inputs_built | 23 | {counts['reference_inputs_built']} |
| gold_generated | 21 | {counts['gold_generated']} |
| scientific_review_ready | 0 | {counts['scientific_review_ready']} |
| contract_frozen / gold_validated / ready | 0 / 0 / 0 | 0 / 0 / 0 |
| 已确认描点版本 / 正式可评分实验资产 | 3 / 0 | 3 / 0 |

已实际执行：优先Basic同输入重复、减半时间控制、外移边界与加密网格验证；全过程场极值与开放边界质量通量观测；B03静态初始网格对照；B07-2原5ms检查点续算；A10同流场双采样和B10-1独立时间步对照；A04/A07作者候选网格及爆源建设。各项是否已完成，以[逐题表](scientific_review_readiness.md)和[本轮机器总账](../references/review/round5/delivery-summary.json)为准，准备好的输入不算完成的解。

B02-1独立重复的原生压力和CSV与原运行逐字节一致；全过程温度却实测达到0 K。B04-1重复还实测最高约56198K。全部10个优先Basic变体的同模型五步原生场均已检出T=0K，因此本轮不能形成科学复核就绪任务。短筛查不替代尚缺的完整空间、时间步和边界验证。步末通量积分不能冒充RK阶段精确守恒，没有放宽阈值或改写原任务。

A01、A10、B01-1源质量/质心一致，仍保留原粗细峰值差；A10 P1初始邻近单元的C4支持不同，不能据此唯一归因。B03相闭合、B10热点均保留原始异常；任何静态网格、采样或限制器对照均不替代原结果。

A04/A07另建候选明确标为实验启发、自建几何/源/测点，不计原任务Gold，也不与实验描点评分。A04候选共享Test的Cartesian-C4构造族，保持私有建设证据，禁止伪装成Dev训练数据。原Dev6/Test24及原来源族分配不变；新增构造族交叉核查防止仅按论文名称隐藏泄漏。

A02/A04/A05三组已确认描点保留原版本及用户确认侧记，没有重复要求审核。A02新增半圆柱相对几何/五测点法向和原文峰值超压定义证据。A05新增官方MSB450的25测点标量表（24行可靠）及作者0.344kg纯PETN近似说明，首正相和累计至50ms冲量分开；材料初场与独立时钟等仍未齐，新增正式可评分实验数据0。评分入口逐项核验独立、绑定文件的适用性证据。

scientific_review_ready仅指提交人工科学复核所需客观证据齐全；human_scientific_approval另行记录。证据缺失或明确物理问题不会通过该门禁；即使就绪也不自动冻结契约、批准Gold或发布。十项证据及实际阻塞见[科学复核就绪表](scientific_review_readiness.md)，需要研究者选择的事项见[决定清单](human_review_decisions.md)。

尚在运行的有界数值作业由单写入收集器 `tools/observe_round5_delivery.py` 接续归档：只收集已结束原生回执，验证无损转存，更新全部30题；B07-2仍须通过完整5ms、全部测点及递归重启血缘核验才登记Gold。收集器不改求解预算、不签署科学批准、不启动Agent；实际运行回执见 `references/review/round5/delivery-monitor/`。

未进行Agent性能实验、模型调用、消融或论文结果生成。没有修改原任务物理窗口、测点、正式阈值、原始结果及第2章。Git保留用户改动，不commit/push/reset/clean。新增试跑曾出现观察器名称冲突和磁盘保留空间不足，失败回执及原生数据均保留；修订另立组号，不抹去失败。新完成scratch仅在逐文件哈希及完整压缩包验证后转存；新失败试跑的一份压缩包已无损迁至本地，压缩原件和解包原件均保留并另存迁移回执，原历史运行不删除。

[全部30题进度](construction_progress.md)；[数值证据](gold_scientific_validation.md)；[原始远端时点](../references/review/round5/remote/latest.json)；[完整软件核验](validation/round5-software-verification.json)。最终归档入口：`graduation-experiment-results/chapter3_end_to_end_evaluation/benchmark_build_v1_20261025_round5/`。
''',encoding='utf8')
    header=f'''# 第五轮全部30题科学复核材料

更新：{DATE}；远端实测 `{capture}`。科学复核就绪 **{ready}**；人工批准0。passed只表示所列客观证据项已采集且文件绑定有效，不自行表示误差已经可接受。热力学异常、模型适用性和接受依据缺失仍阻止就绪；人工签字不能补足这些证据。

| 任务 | 划分 | 完整Gold | 本轮完成验证 | 客观证据就绪 | 下一项实际工作 |
|---|---|---|---|---|---|
'''
    lines=[]
    for p in packets:
        t=next(t for t in tasks() if t['id']==p['task_id'])
        cp=t['construction_progress'];checks=', '.join(p['actual_new_complete_checks']) or '—'
        reason=p['next_evidence'].replace('|','/')
        lines.append(f"| [{t['id']}](../references/review/round5/tasks/{t['id']}.json) | {p['split']} | {'是' if cp['gold_generated'] else '否'} | {checks} | {'是' if p['scientific_review_ready'] else '否'} | {reason} |")
    body=header+'\n'.join(lines)+'\n'
    (ROOT/'docs/scientific_review_readiness.md').write_text(body,encoding='utf8')
    (ROOT/'docs/construction_progress.md').write_text(body.replace('第五轮全部30题科学复核材料','第五轮全部30题建设进度')+'\n'+json.dumps(counts,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    with (OUT/'task-progress.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=('task_id','split','gold_generated','scientific_review_ready','human_scientific_approval','completed_checks','next_evidence'));writer.writeheader()
        for p in packets:
            t=next(t for t in tasks() if t['id']==p['task_id'])
            writer.writerow({'task_id':t['id'],'split':p['split'],'gold_generated':t['construction_progress']['gold_generated'],
                'scientific_review_ready':p['scientific_review_ready'],'human_scientific_approval':'pending',
                'completed_checks':','.join(p['actual_new_complete_checks']),'next_evidence':p['next_evidence']})
    decisions=[
      ('Basic公共C4模型','全过程温度触及0 K；源码有TLow和he重置分支。源为教程Murnaghan/JWL，未建立本工况材料适用范围。','先量化触底位置、能量修正与传播影响，再决定是否另立物理模型修订。当前不批准原Gold；不以提高温度下限隐藏问题。'),
      ('A01 / A10 / B01-1','原粗细差异仍在；源质量/质心相同不能排除支持、采样、各向网格和边界影响。','需要完整独立数值精度依据；不得按现有差异反定阈值或挑任一网格为真值。'),
      ('A02','已确认Figure16版本，新增相对STL、五传感器映射与超压比定义；同工况Hexomax物性、支架高度和Patm数值仍缺。','取得同工况原始建模/仪器资料；相关2019试验的41.6g/1580kg每立方米不能直接替代本题41.5g条件。无需重审相同描点。'),
      ('A03','原四试次、22g作者源、楔质量及JWL/JWLS差异保留；独立DAQ基线/起爆零点未齐。','确认有文献/仪器依据的定义，不能用拟合时间平移或曲线末段中值代替。'),
      ('A04','已获准准备实验启发、自建Gold候选；原200g与打印mm尺寸矛盾未解，新候选为0.2kg球形C4。','候选准备不再请求重复许可。若将来采用，需明确新任务版本/承诺和分集设计；它共享Test构造族，不能直接进入当前Dev。原TNT任务不被替换。'),
      ('A05','保留location4/FF02确认；官方扩展报告补全0.344kg纯PETN作者近似及25测点表，其中24行实验可靠，累计冲量至50ms；另建四立方体STL及25测点表面/法向检查。','确认能否在另行版本中采用有明确边界的作者近似；继续补JWL/转气体初场及独立DAQ时钟。首正相67与累计141Pa-s不可混用，原生峰、表值、重采样峰分别保留。'),
      ('A06 / A08 / A09','局部来源约束已归档；仍不足以唯一重建完整几何、爆源、测点和同工况压力。','取得缺失原文/附录/作者资料；不将示意图距离、工程总量或损伤照片充当完整Gold。'),
      ('A07','已获准准备自建街区候选；原Brittle条件仍不可得。','无需重复授权准备候选；若正式采用须另行版本化。Burrows及作者候选均不替换Brittle原任务。'),
      ('B03','独立静态初始网格控制检验AMR是否必要；原相闭合失败和未标定TNT动力学保留。','只有确定数值机制与材料依据后才考虑修订版本；对照解不计原任务成功。'),
      ('B07-2','目标保持5ms；完整检查点、原生前缀和多次续算身份逐级核验。','未完成不计Gold；实际算力/时限不足时记录可行性边界，不缩短任务窗口。'),
      ('B10-1','原热点约127687K，Minmod末场仍约24480K；时间步对照独立保存。','先形成热力学和数值机制证据；限制器或阈值调整不能冒充原任务通过。')]
    text='''# 第五轮研究者决定清单

本表区分已授权建设、待解决客观证据和未来正式版本选择。A04/A07候选准备已获本轮用户授权，A02/A04/A05原版本视觉确认继续有效；不要求重复许可或重复描点审核。所有科学签署仍pending，没有用用户允许建设冒充科学批准。

| 对象 | 已有事实及证据缺口 | 必须由研究者作出的最终选择 | 选择/日期/签署 |
|---|---|---|---|
'''
    text+='\n'.join('| '+' | '.join(row)+' | / / / |' for row in decisions)+'\n'
    text+='\n所有30题的当前工况、来源/运行文件及哈希、未解除条件见[逐项机器材料](../references/review/round5/tasks/)。没有仅差签字即可发布的任务。\n'
    (ROOT/'docs/human_review_decisions.md').write_text(text,encoding='utf8')
    dump(OUT/'human-review-decisions.json',{'updated_at':DATE,'items':[dict(zip(('scope','facts_and_missing_evidence','decision'),row),researcher_choice=None,signed_utc=None) for row in decisions],
        'author_candidate_preparation_already_authorized':True,'visual_versions_already_confirmed':3,'human_scientific_approval':'pending'})
    rows=[]
    for item in available(OUT/'basic/index.json').get('comparisons',[]):
        cmp=load(ROOT/item['comparison']['path']);s=cmp['sensors']
        fmt=lambda k:' / '.join(f'{v[k]:.3f}' for v in s.values())
        rows.append(f"| {item['task_id']} | {item['check']} | {fmt('peak_ape_percent')} | {fmt('positive_window_impulse_ape_percent')} | [全部测点/时钟/绑定文件](../{item['comparison']['path']}) |")
    validation=f'''## 第五轮实际数值建设（{DATE}）

本节以当前原生回执为准，覆盖此前“仍在运行”文字。远端快照 `{capture}`，仍有{active}个求解相关进程。新增完整原任务Gold {newgold}，优先验证完整运行{done}/40；准备或部分运行不算完整Gold。原30题物理输入、目标窗口和已有结果均保留。

| 任务 | 对照 | P1/P2/P3峰值APE % | P1/P2/P3窗口正压积分APE % | 证据 |
|---|---|---|---|---|
'''+('\n'.join(rows) if rows else '| — | 尚无完整对照 | — | — | — |')+'''

窗口正压积分仍为完整任务窗口内max(超压,0)的积分，不冒充首正相冲量。原始绝对时钟，无拟合平移，不以Test结果修改模型或任务。减半Co/maxDeltaT是独立时间控制，实际采样时钟、最大dt及全部测点差异均另行保存。

全过程观测绑定质量、相质量、rhoE、出口通量和p/rho/T/alpha/lambda极值。质量收支同时记录左端、右端、梯形积分；它们不是RK阶段通量，彼此差异也不是严格误差界。能量存在反应源和温度/内能修正，不能仅凭末场rhoE正值宣布守恒。

B02-1重复压力逐字节相同但T曾到0 K，B04-1完整重复的最高T约56198K。全部10个优先Basic变体的独立五步原生场均检出T=0K，原任务窗口保持1.5ms。温度默认下限与he修正代码已捕获；改变写出节奏影响自适应时间钟，不称原轨迹逐字节复现。C4已反应单元的JWL冷能与CvT后状态核查见`round5/special/C4-native-caloric-state.json`，其一致性不是精确能量守恒证明。

新增诊断：源质量/质心和测点邻近控制体检查见`round5/targeted/source-and-probe-support.json`；B10动能/内能拆分见`round5/targeted/B10-internal-kinetic-energy.json`；静态B03、A10双采样、短时热力学与Advanced预检见`round5/special/`。对照结果不替换正式版本。

A04/A07候选采用明确自建源、几何和测点，仅为实验启发候选；没有把实验曲线当作它们的同工况真值。原实验正式可评分资产新增0，原三个用户确认版本未重审或更改。正式实验评分要求物理工况、测点、压力定义和独立时钟四类哈希绑定证据，R2只对具备证据的标量指标适用。

科学复核就绪与人工批准的定义见`round5/scientific-review-policy.md`。独立收敛/误差依据、模型适用范围和热力学问题未闭合时不提升就绪；待人工审核不等于客观材料已齐。
'''
    # Preserve the historical numerical discussion, but make its timing scope explicit.
    append(ROOT/'docs/gold_scientific_validation.md',validation)
    append(ROOT/'docs/outstanding_issues.md','## 第五轮当前阻塞\n\n'+f'远端快照{capture}，科学复核就绪{ready}。\n\n'+'\n'.join(f"- {p['task_id']}：{p['next_evidence']}" for p in packets))
    append(ROOT/'README.md',f'''## 第五轮建设入口（{DATE}）

当前正式30题Gold生成{counts['gold_generated']}，科学复核就绪{counts['scientific_review_ready']}，正式ready0；数值对照和作者候选另计。请先读[最新交付](docs/delivery_report.md)、[30题逐项状态](docs/scientific_review_readiness.md)和[研究者决定](docs/human_review_decisions.md)。旧轮次报告、输入、运行和确认资产保留原身份。远端实测{capture}；仍在运行的任务不得写成完整Gold。
''')
    append(ROOT/'docs/metrics_spec.md','''## 第五轮准入与诊断边界（2026-10-25）

`experimental_reference.compare_reference`对R1/R2的正式Gold/实验、Agent/实验比较新增独立适用性核验：物理工况、传感器映射、压力定义、时钟定义各须有verified说明及哈希绑定文件，同时绑定condition_id和sensor_id。相同身份字符串不能代替物理证据；非零触发offset须有独立依据，禁止拟合平移。低层算术函数不构成正式实验准入。

R2返回逐指标`formal_metric_eligibility`；若出版表只支持峰值而不支持到达，可分别记录支持情况，不能生成曲线NRMSE或将整组缺项叫作全部可评估。实际30题尚无新增完整物理匹配资产，不因代码正控制通过而产生实验资格。

scientific_review_ready与human_scientific_approval分开：前者仅为十项客观材料和绑定有效，不包含研究者批准；后者pending时不自动阻止材料就绪，但就绪也不等于科学接受、契约冻结或正式ready。实际数值/物理问题和缺证据必须明列。

开放域质量诊断使用原生质量与有符号流出通量，对左端、右端和梯形积分分别保留；不加epsilon、不填缺失端点，不以三种积分的差异冒充RK阶段严格误差界。反应源、温度/内能限制修正尚未重建时不声称精确能量守恒。数值对照不改变已冻结物理输入或接受限。

操作员多次续算认证递归核验原始输入、每级检查点、祖先压力前缀及当前原生段；禁止循环/缺失祖先/前缀篡改。它仍不是正式Agent多段执行协议。Dev/Test交叉审计同时检查source_family_id与construction_family_id，论文族名不能隐藏共享数值构造器。
''')
    append(ROOT/'docs/experimental_data_digitization_report.md','''## 第五轮适用性续查（2026-10-25）

三项原用户确认不变：A02 Figure16 IRSN0.27m标量、A04 Figure3右上day1/B1/trial2局部曲线、A05 Figure6右下location4/FF02。原CSV、图像、quality和历史提取/确认侧记不改，不扩展到A05其他location，不要求重复视觉审核。

实际工况缺口及原版本哈希见`references/review/round5/experimental-applicability.json`。A02补相对STL/五测点/超压定义，仍缺同工况Hexomax和Patm数值；A04尺寸矛盾未解。A05新官方报告的25测点R2表、24行可靠实验值、作者0.344kg纯PETN近似与50ms总冲量定义见`references/experiments/round5-johansson-msb450-shot10/`；它不替代旧描点，首正相冲量与总正冲量分别保留。完整模型/时钟等仍缺，正式新增可评分资产0。A04/A07候选不与原实验同工况评分。实际覆盖见`data_metric_coverage.json`及CSV。
''')

def main():
    p=argparse.ArgumentParser();p.add_argument('--allow-live',action='store_true');a=p.parse_args()
    remote=available(OUT/'remote/latest.json')
    if remote.get('processes') and not a.allow_live:raise SystemExit('active_CFD_use_allow_live_for_explicit_timestamped_snapshot')
    result=reconcile();write_reports(*result)
    print(json.dumps({k:result[0][k] for k in ('updated_utc','counts','new_task_matched_gold','completed_priority_verification_runs','scientific_review_ready_ids')},ensure_ascii=True))
if __name__=='__main__':main()
