"""Write current delivery from evidence; preserve the previous report bytes."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256,tasks

ARCHIVE=ROOT.parents[2]/'graduation-experiment-results/chapter3_end_to_end_evaluation/benchmark_build_v1_20261022'


def write():
    ARCHIVE.mkdir(parents=True,exist_ok=True)
    previous=ROOT/'docs/delivery_report.md';saved=ARCHIVE/'previous_delivery_report.md'
    if previous.exists() and not saved.exists():shutil.copyfile(previous,saved)
    progress=load(ROOT/'docs/construction_progress.json');counts=progress['counts']
    audits=[]
    for receipt_path in sorted((ROOT/'references/runs').glob('*/*-run.json')):
        p=receipt_path.with_name(receipt_path.name.removesuffix('-run.json')+'-audit.json')
        if not p.exists():continue
        a=load(p)
        audits.append({'case':a['case'],'group':p.parent.name,'complete':a['solver_completed'],
            'engineering_pass':a['engineering_checks_passed'],'end_s':a['observed_time_s'],
            'target_s':a['target_time_s'],'evidence':p.relative_to(ROOT).as_posix(), 'sha256':sha256(p)})
    dump(ROOT/'docs/reference_run_inventory.json',{'runs':audits,
        'warning':'Includes parents, superseded prototypes, repeats and sensitivity runs; never use this count as task Gold coverage.'})
    for name,argv in [('git-status.txt',['git','status','--short']),('git-root.txt',['git','rev-parse','--show-toplevel']),
                      ('git-remotes.txt',['git','remote','-v'])]:
        p=subprocess.run(argv,cwd=ROOT,capture_output=True)
        (ARCHIVE/name).write_bytes(p.stdout+p.stderr)
    control=load(ROOT/'docs/real-component-controls.json')
    isolation=load(ROOT/'docs/isolation-receipt-v14.json')
    lines=['# 第3章 BlastFoam Benchmark 续建交付（2026-10-22）','',
        '本轮继续已有工程，没有重建题库。保持Basic20、Advanced10、Dev6/Test24和母案例成组；因实际构建来源族交叉而在正式评测前交换A01/A02划分，旧/新映射散列和依据在splits/construction_family_revision_20261022.json。没有模型调用、Agent对比、消融、成功率或论文结果。',
        '本报告对应本地已归档证据；远端队列仍可能运行，未导出的部分不计完成。','',
        '## A. 总体状态','',
        '| 里程碑 | 数量/30 |','|---|---|']
    for key in ('planned','source_verified','contract_frozen','gold_generated','gold_validated','ready','blocked'):
        lines.append(f'| {key} | {counts[key]}/30 |')
    lines+=['',f"已构建自身物理输入的任务：{counts['reference_inputs_built']}/30。",
        '里程碑累计计数与blocked状态不互斥。physical_parameters_frozen只冻结物理输入；完整contract_frozen还要求验收阈值，当前没有为了填表编造阈值。',
        'gold_generated为输入严格匹配、真实完整运行且基础工程检查通过的候选Gold；仍可能存在装药分辨率缺陷，不等于gold_validated。人工复核始终pending。',
        '数据由 `tools/update_construction_progress.py` 从逐题输入、运行与哈希证据计算，详见 [JSON](construction_progress.json)。','',
        '## B. 全部30题逐题进度','',
        '[完整30题表：上轮/当前状态、已解决事项、具体阻碍及证据路径](construction_progress.md)。',
        '同时更新了全部30份task、30份私有契约/Gold清单及10份母案例登记；不复用母案例或另一变体结果。',
        'B01旧近边界原型和B02-2旧改半径原型保留为诊断，不能作为当前变体Gold。输入匹配以文件集合SHA256为准，不以目录名称或相同legacy condition_id代替。',
        '任务语义修正及采用状态见 [机器变更依据](semantic_changes_20261022.json)。未减少或合并任务。','',
        '## C. 实际建设与执行证据','',
        '- B03母案例和两个独立变体均已按原目标5e-4s完成；母案例求解器墙钟时间约1755秒，全部原生场、探针和日志在 `references/runs/20261022-v1/B03*`。已检查实际自适应网格和两种装药反应活化；B03-1约1e-23量级负alpha保留为严格物理检查失败，未放宽界限。',
        '- 新建无地面/对称的B01，地面反射B02，三维墙/建筑群/直街/带开口房间/双墙，以及A01双箱体、A10双腔室；输入在 `references/construction/`。母案例和变体独立运行。',
        '- 官方历史blastWall/expValidation的35个文件已找回并哈希归档。通过Internet Archive的DTIC馆藏恢复Beyer ADP005331和Joachim ADA367244原文，分别核对无棚8lbC4单墙试验与0.11kgC4内部试验；出版表各保留17个有效测点加1个缺失、3次重复共42行。单篇/会议卷身份、静压/总压、缩尺及长时冲量窗口分别记录，不直接用于不匹配变体。',
        '- A03真实钢筒楔形网格、两开口及外域已通过网格检查并求解；保留所有四次试验和触发通道。实验零点/基线仍阻碍定量实验评分。',
        '- A04转录27试次出版表；A05取得完整原文并构建四箱体STL/25测点、转录15测点实验表；A06核验会议版T型专属条件。没有把转录表标为原始波形。',
        '- 独立binary场读取、量纲检查、实际polyMesh几何核验、出版表指标及具证据ready gate已实现。峰值使用候选原生采样，避免插值漏峰。',
        f"- 真实A10组件正负控制共{len(control['results'])}项，全部通过：`docs/real-component-controls.json`；其中C/M/E/O/P为真实正控制，错误爆源/网格/短时/缺压力/假成功/单位及压力定义为负控制。未伪造正式N验收。",
        '- `docs/candidate_component_checks.json`另外记录所有已归档任务候选对自身契约的E/O/P实测；错误质量之外，还检查实际源区空间支持，保持总质量的错误源位置也被拒绝。B03-1的负相分数失败保留，不跳过检查。',
        '- 隔离v14在真实Linux中以内部非零UID1000、清零全部能力阻断8类越权行为，并拒绝软链接、硬链接、FIFO和私有根重叠挂载；动态C++编译/装载/求值得到6。补充仅含7个Scotch库的只读目录后重新通过攻击检查。完整夹具实际完成建网、初始化、检查和原3ms求解（约657秒），原生压力与独立A10参考逐字节一致；105文件与全部日志在references/isolation/v14/，失败尝试保留。仅私有loopback可用，无外网或宿主loopback访问。它是操作员集成验证，不是30题正式Agent验收。详见 [隔离说明](runtime_isolation.md)。',
        '- 新版本每案例单独冻结environment与runner哈希，避免并发运行覆盖组环境快照。`references/review/`有实际压力曲线PDF/PNG和具哈希的审核包，审核人/批准时间始终为空。','',
        '### 数值诊断发现','',
        '独立实际网格体积积分发现：部分50mm网格的sphereToCell装药体积比名义球体少43.4%。据球体几何建立深度4积分及有界体积修正，A01/A10、B01及其余7组21个Basic母案例/变体均改用独立版本；原计算全部保留。A01/A10修正后的完整解及独立重复已完成，原生压力CSV逐字节一致，网格加密单独运行。该修正不依据压力曲线拟合。',
        'A10实际封闭域体积0.448m³，修正版本质量最大相对偏差约1.55e-13，装药体积相对误差约-4.9e-16；质量守恒和重复性均不能代替压力收敛。',
        '相同装药体积的A10粗/细网格仍出现P1峰值约65.89%差异，不能认定网格收敛。已构建第三层12.5mm网格（229376单元，原3ms窗口、单核9小时预算）和独立时间步减半检查，排在有界作者池之后；没有据此放宽验收阈值。',
        '第三层网格首次原生建网被OF9的多段grading端点舍入检查拒绝，失败日志保留。另建v2将本来均匀的19块改用simpleGrading(1 1 1)，不改变单元数/物理轴/源/时间窗，已实际通过原生建网与检查并进入求解；不能把正在运行计作完成。',
        'B01加密解原5400秒预算在0.492ms结束；独立保存检查点0.4ms续算已达到原0.5ms目标，原始两段压力与时间血缘均保留。三个测点粗/细峰值差约3.02%、6.73%、35.82%，不认定已收敛。',
        'B10-1在1.8ms保存场中出现最高约127687K的低密度混合单元，后续时间步明显缩小，不能只看温度为正。实际单元坐标/压力/两相密度和哈希在docs/B10-1-checkpoint-diagnostic.json；已排入只更换vanAlbada/vanAlbadaV为Minmod/MinmodV的独立稳定性诊断，保持原3ms、网格与装药，不冒充当前任务Gold。',
        'A03已真实完成4ms。楔形源的实际扇区质量、360/角度缩放质量及轴对称旋转质量分别记录；平面楔形网格体积按sin(角度)/角度核对，避免混淆实际积分与连续几何。',
        'A03/B07的实时平均推进率和预算估计保存在实验归档continuation-progress.json；估计不是完成承诺。日志与可恢复时间目录保留，不缩短目标。','',
        '### 可复现命令','',
        '```powershell',
        'python tools/sync_reference_runs.py --group 20261022-v1',
        '# 对freefield/historical/a03/conservative/fixed-b02等组分别同步；只导出已结束运行',
        'python tools/check_reference_physics.py --root references/runs/20261022-conservative',
        'python tools/check_two_charge_physics.py --root references/runs/20261022-v1',
        'python tools/check_candidate_contracts.py',
        'python tools/verify_isolation_archive.py',
        'python tools/analyse_reference_checks.py',
        'python tools/convert_a03_exact.py --check',
        'python tools/update_construction_progress.py',
        'python tools/update_parent_evidence.py',
        'python tools/update_source_records.py',
        'python -m evaluator.cli report',
        'python -m pytest tests -q',
        'python -m evaluator.cli audit',
        'python -m evaluator.cli audit --require-ready',
        '```','',
        '远端实际运行先source OpenFOAM9和blastfoam的etc/bashrc，再用 `/data/miniconda3/bin/python3 tools/run_reference.py --root <group-root> --cases <case-ids> --seconds <budget>`。每条真实argv、退出码、物理结束时间和日志散列见各 `*-run.json`；每个完整输出文件散列也在其中。案例已存在时构建器拒绝覆盖，重现应使用新目录。','',
        '## D. 剩余阻碍与解除证据','',
        '每题细粒度阻碍见 [outstanding_issues.md](outstanding_issues.md)，区分如下：','',
        '| 类别 | 已尝试及当前缺口 | 解除所需证据 |','|---|---|---|',
        '| 计算成本 | B07实测原2小时预算不足；已排入保存检查点恢复及独立变体，每案例6小时/单核上限；A03及加密计算进度见原始回执 | 达到原目标的完整日志/时间场；恢复须原时钟、检查点哈希和分段探针血缘，不拟合平移 |',
        '| 数值精度 | 实际装药体积偏差已定位；保守初始化、相同输入重复与加密网格已构建/调度 | 正确装药量的完整结果，空间/时间步/边界敏感性及误差依据 |',
        '| 原始资料 | A02/A04/A05仍缺特定模型或定义；A06版本/质量冲突；A07原研究访问障碍；A08/A09几何/压力数据缺失 | 原文指定页图/合法数据，完整条件和测点映射；不以摘要替代 |',
        '| 物理模型 | B03TNT参数说明性；B07原报告静总压已区分，当前数值点/窗口与原表仍不匹配；A03模型不同于论文JWLS | 针对当前模型的适用性核验；无法描述的结构损伤不纳入评分 |',
        '| 评测与隔离 | 一般patch积分、动态拓扑、开放边界守恒、逐题执行权限和聚合资源限制仍缺 | 专用适配器、真实正负控制及任务绑定的隔离执行证据 |',
        '| 人工审核 | 无具名科学复核签字 | 真实评审对数据/模型/敏感性/阈值的批准；不自动生成 |','',
        '## E. 软件验收与归档','',
        '原58项测试保持，新增binary/网格/峰值/出版表/审核门禁等控制。当前完整测试XML、stdout/stderr、CLI audit、release gate和构建验收命令记录保存在',
        '`graduation-experiment-results/chapter3_end_to_end_evaluation/benchmark_build_v1_20261022/`。',
        'release gate预期退出2，因为仍不满足正式发布条件；这与软件构建验收通过分别记录。',
        '原20261021归档不改；旧delivery_report中已有不可恢复问号的字节在新归档previous_delivery_report.md保留，没有推测还原旧文字。',
        '当前Git状态及远端信息一并记录；Benchmark当前仍是工作区未跟踪目录，存在其他项目改动，未提交/重置其他工作。','']
    previous.write_text('\n'.join(lines),encoding='utf8')
    (ARCHIVE/'README.md').write_text('# Benchmark续建验收归档\n\n实际案例、压力、日志与数据在Benchmark原目录；本归档保存测试/CLI/隔离/远端进度与文件清单。\n不包含模型运行或成绩。旧交付字节保留为previous_delivery_report.md。\n',encoding='utf8')
    print(counts)


if __name__=='__main__':write()
