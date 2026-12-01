"""Merge actual continuation evidence into the existing benchmark reports."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluator.task_loader import load, dump, sha256, tasks

ARCHIVE = ROOT.parents[2]/'graduation-experiment-results/chapter3_end_to_end_evaluation/benchmark_build_v1_20261022_round3'


def record(path):
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': sha256(path), 'size_bytes': path.stat().st_size}


def merge_sources():
    registry = load(ROOT/'sources/registry.yaml')
    byid = {s['source_id']: s for s in registry['sources']}
    base = ROOT/'references/experiments/round3-digitization'
    for prefix, sid in [('gavart', 'gavart'), ('gajewski', 'gajewski'), ('johansson', 'johansson')]:
        paths = list((ROOT/'sources/downloaded').glob('round3-'+prefix+'*'))
        paths += [p for folder in base.glob(prefix+'_*') for p in folder.rglob('*') if p.is_file()]
        paths += [p for p in base.glob('*'+prefix+'*') if p.is_file()]
        source = byid[sid]
        files = {r['path']: r for r in source['retrieved_files']}
        for path in paths:
            files[path.relative_to(ROOT).as_posix()] = record(path)
        source['retrieved_files'] = list(files.values())
        pdf = ROOT/'sources/downloaded'/('round3-'+prefix+'.pdf')
        if prefix=='johansson' and not pdf.is_file():
            pdf=ROOT/'sources/downloaded/johansson-pdf-20261022.pdf'
        source['round3_continuation'] = {
            'date': '2026-10-22', 'primary_pdf_verified': pdf.is_file() and pdf.read_bytes().startswith(b'%PDF'),
            'primary_pdf': record(pdf) if pdf.is_file() else None,
            'R3_extraction_assets': [record(p) for p in base.glob(prefix+'_*/extraction_provenance.json')],
            'status': 'extracted_data_scientific_and_human_review_pending',
            'formal_experimental_comparison_approved': False,
            'redistribution': 'New figures retained in private review assets; public redistribution requires source-specific license review.',
        }
    receipts = ROOT/'sources/downloaded/round3-download-receipts.json'
    if receipts.is_file():
        for item in load(receipts):
            sid = next((s for s in ('gavart', 'gajewski', 'fouchier') if s in item.get('file', '')), None)
            if sid:
                source = byid[sid]
                source.setdefault('round3_access_attempts', [])
                if item not in source['round3_access_attempts']:
                    source['round3_access_attempts'].append(item)
                if item.get('file', '').endswith('.pdf') and item.get('status') != 200:
                    source.setdefault('round3_limitations', []).append('Access returned '+str(item.get('status'))+'; this response is not a verified PDF.')
                    source['round3_limitations'] = list(dict.fromkeys(source['round3_limitations']))
    dump(ROOT/'sources/registry.yaml', registry)


def write():
    merge_sources()
    progress = load(ROOT/'docs/construction_progress.json')
    previous = load(ARCHIVE/'baseline/construction_progress.json')['counts']
    counts = progress['counts']
    datasets = []
    base = ROOT/'references/experiments/round3-digitization'
    for qfile in sorted(base.glob('*/digitization_quality.json')):
        q = load(qfile)
        files = [p for p in qfile.parent.glob('digitized*.csv') if 'si' not in p.name]
        if not files:
            continue
        source = qfile.parent.name
        tid = next((tid for prefix, tid in [('johansson', 'A05'), ('gajewski', 'A04'), ('gavart', 'A02')] if source.startswith(prefix)), None)
        datasets.append({'task_id': tid, 'id': source, 'quality': q.get('quality_status'),
                         'formal_eligible': q.get('formal_scoring_eligible') is True,
                         'files': [record(p) for p in files], 'quality_evidence': record(qfile)})
    components = sorted((ROOT/'docs/validation').glob('round3-component-controls-*/controls.json'))
    current_controls = load(components[-1]) if components else None
    software = load(ARCHIVE/'software-verification.json') if (ARCHIVE/'software-verification.json').is_file() else None
    report = {'updated_utc': datetime.now(timezone.utc).isoformat(), 'previous_counts': previous,
              'counts': counts, 'digitized_dataset_groups': datasets,
              'new_R3_groups': len(datasets), 'formally_eligible_R3_groups': sum(d['formal_eligible'] for d in datasets),
              'current_real_components': record(components[-1]) if components else None,
              'current_real_components_passed': current_controls.get('passed') if current_controls else None,
              'software_verification': software,
              'scientific_approval_policy': 'No synthetic human review, no automatic threshold approval, no Agent performance experiment.'}
    dump(ROOT/'docs/round3_delivery_summary.json', report)
    lines = ['# BlastFoam-Agent-Bench 第三轮交付', '',
        '继续维护原30题，Basic20/Advanced10、Dev6/Test24和当前来源族划分不变。本轮没有Agent、模型或消融实验。', '',
        '| 状态 | 上轮归档 | 本轮实际 |', '|---|---:|---:|']
    for key in ('planned', 'source_verified', 'reference_inputs_built', 'gold_generated', 'contract_frozen', 'gold_validated', 'ready', 'blocked'):
        lines.append('| '+key+' | '+str(previous.get(key, 0))+' | '+str(counts[key])+' |')
    lines += ['', '这些是资产累计里程碑，blocked与已生成候选不互斥。完整Gold候选只计当前任务匹配的真实完整求解；母案、重复、旧版与诊断不增加任务完成数。', '',
        '[30题逐题证据、已解决事项和下一项条件](construction_progress.md)；[具体阻碍](outstanding_issues.md)。', '',
        '## 本轮实际产物', '',
        '- 同步新增/变更的已结束远端组，归档A01加密续算、A10时间步减半、B10-1 Minmod完整输出。原有运行和输入保留，未重复求解已完成案例。',
        '- 实际从原文实验图提取 '+str(len(datasets))+' 组R3数据；正式可评分 '+str(sum(d['formal_eligible'] for d in datasets))+' 组。包括多工况A05矢量时序、A04局部可见时序及A02对数轴压力比标量；来源、标定、原始点/路径、CSV、叠加与不确定性均已保存。详见[独立数字化报告](experimental_data_digitization_report.md)。',
        '- 新增[离线描点工作台](../references/experiments/digitization_workbench.html)、线性/对数坐标与SI转换工具、遮挡/重复描点/出版表核查、哈希血缘及测试。浏览器当前未连接，交互界面仍需人工试用；JavaScript语法及CLI已验证。',
        '- 评测器增加R3正式门禁、三种comparison_kind和独立Gold–实验CLI；Agent失败不抹去Gold–实验结果。同测点R2/R3不互相覆盖，来源优先序不按误差择优。',
        '- 为全部任务生成[逐题契约/阈值审核与隔离绑定材料](../references/review/round3-contracts/index.json)。没有具备闭环证据的正式数值阈值，未伪造冻结或签名。', '',
        '## 尚未解除的科学问题', '',
        '[Gold科学验证报告](gold_scientific_validation.md)包含完整数值、字段哈希与复核图：', '',
        '- A10空间敏感性仍大，时间步检查不能替代第三层网格完成与空间收敛。',
        '- B01-1第三测点与A01新完成细网格仍有显著差异。',
        '- B03除微小负alpha外，保存末场相分数闭合残差也需核查；初始楔域相质量与支持已实算，开放历史质量通量仍缺。',
        '- B10-1原版仍未完成；Minmod完整解仍有高温低密度单元，保持诊断身份。',
        '- A03源质量偏差、模型适用性、R1基线/时间零点未闭合；没有降级为R3。',
        '- B07保持原5ms目标，新的有界续算以远端最新回执为准，不将dispatch或部分物理时间计Gold。', '',
        '## 软件验收与运行', '',
        '全套pytest、stdout/stderr、JUnit XML、CLI audit、预期拒绝的release gate、构建验收和文件SHA256清单见',
        '`graduation-experiment-results/chapter3_end_to_end_evaluation/benchmark_build_v1_20261022_round3/`。',
        '当前评测器真实17组件控制从已完成A10独立重测，未重跑求解，原案例全部文件前后哈希相同；新回执位于docs/validation/round3-component-controls-*。',
        '旧93项测试和旧17项控制保留其原身份，新版本完整测试数量与结果以software-verification.json及XML为准。', '',
        '```powershell', 'python tools/update_construction_progress.py', 'python tools/prepare_round3_contract_review.py',
        'python tools/write_round3_report.py', 'python tools/validate_round3.py', '```', '',
        '## 人工复核与发布', '',
        '需要研究者核对实验线/试次、测点/单位/时钟、材料模型与几何、R3提取限值和重复描点、数值收敛及边界、逐题阈值与隔离运行。',
        '候选数据、工程测试通过和科学批准分开记录。当前正式发布条件未满足，所有未审项目保持pending。', '',
        '本地Benchmark仍是Git未跟踪工程，其他未提交工作保留；未提交、重置或清理用户改动。', '']
    (ROOT/'docs/delivery_report.md').write_text('\n'.join(lines), encoding='utf8')
    issue = ['# 第三轮尚未完成事项', '', '| 任务 | 仍存阻碍 | 下一项客观条件及证据 |', '|---|---|---|']
    for row in progress['tasks']:
        tid = row['task_id']
        issue.append('| '+tid+' | '+'；'.join(row['blocked_reasons']).replace('|', '\\|')+' | '
                     +'对应原始证据齐备后复核 `references/review/round3-contracts/'+tid+'.json`；有界完整求解、匹配实验与具名科学审核分别验收，不缩短窗口或自动批准。 |')
    issue += ['', '最新远端状态与尚未结束计算见 `references/review/round3-numerical/remote-progress.json` 及B07新组回执。', '']
    (ROOT/'docs/outstanding_issues.md').write_text('\n'.join(issue), encoding='utf8')
    source_file = ROOT/'docs/source_verification.md'
    old = source_file.read_text(encoding='utf8')
    marker = '<!-- ROUND3-SOURCE-END -->'
    if marker in old:
        old = old.split(marker, 1)[1].lstrip()
    section = ['# 第三轮来源与提取核验', '',
        'A02 Gavart 与 A04 Gajewski 本轮已取得具有真实PDF头和全文的合法出版社文件，旧挑战页和访问失败保留历史身份。',
        'A05继续使用已有机构全文，四条实验红色矢量路径保持各自爆源位置身份，只有位置#4是当前候选工况；没有虚构其他测点时序。',
        'A04出版表仍为R2；图上局部波形为R3。A02提取为IRSN特定尺度/源距下无量纲压力比，不将未核实Patm擅换为1bar，也不混用ISL。',
        'A03原始作者数据继续保留R1。B04/B07/B08的实验资料不套作修改变体真值。',
        '全部新增来源、原PDF/图和衍生物哈希已纳入sources/registry.yaml；具体失败、工况和数据适用边界见[数字化报告](experimental_data_digitization_report.md)。',
        '取得全文或完成R3提取均不自动升级source_verified：源条件、几何、测点及模型仍须闭环核对。', '', marker, '', old]
    source_file.write_text('\n'.join(section), encoding='utf8')
    (ARCHIVE/'README.md').write_text('# Benchmark第三轮验收归档\n\n保留启动基线、实际软件日志/XML、CLI audit与release gate、当前代码及文件哈希。\n运行、实验提取与科学诊断实体继续位于原Benchmark目录；没有Agent成绩或人工批准。\n', encoding='utf8')
    print({'counts': counts, 'R3_groups': len(datasets), 'formal_R3': sum(d['formal_eligible'] for d in datasets)})


if __name__ == '__main__':
    write()
