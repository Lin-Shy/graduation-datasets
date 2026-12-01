"""Maintain per-case private review archives. Never change legacy tasks or scores."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'case_reviews'
OLD = ROOT / 'references/review/feature_mape_20261105/human_review/A03'
DATE = '2026-11-05'
QUOTE = '当前这个case我看了可视化结果，我觉得合格，可以作为一个合格的评测用的case'


def load(p):
    return json.loads(p.read_text(encoding='utf-8'))


def save(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def catalog():
    return load(ROOT / 'docs/screening_20261105.json')['tasks']


def initialize():
    for row in catalog():
        case = OUT / row['task_id']
        case.mkdir(parents=True, exist_ok=True)
        p = case / 'README.md'
        if not p.exists():
            p.write_text(f"# {row['task_id']} 人工审核资料\n\n状态：尚未提交整题完整资料，尚未获人工批准。\n\n本目录固定保存本case的原文证据、条件与测点映射、已有仿真、误差对比及人工意见。当前只建立独立归档入口，不代表材料已齐备。\n\n- [原有逐题资料](../../references/review/feature_mape_20261105/tasks/{row['task_id']}.json)\n- [当前审核总表](../README.md)\n", encoding='utf-8')
        p = case / 'case_status.json'
        if not p.exists():
            save(p, {'task_id': row['task_id'], 'status': 'not_yet_reviewed',
                     'human_case_qualified': False, 'selected_for_benchmark': False,
                     'complete_package_archived': False})


def a03():
    case = OUT / 'A03'
    manifest = []

    def archive(src, rel, role):
        dest = case / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        # The reviewed material is immutable; a later revision needs a new path.
        if dest.exists():
            assert sha(dest) == sha(src), f'Archive content differs: {dest}'
        else:
            shutil.copyfile(src, dest)
        manifest.append({'archive_path': rel, 'original_path': src.resolve().as_posix(),
                         'sha256': sha(src), 'bytes': src.stat().st_size, 'role': role})

    for src in sorted(OLD.rglob('*')):
        if src.is_file() and src.name not in ('README.md', 'review_state.json'):
            archive(src, 'reviewed_package/' + src.relative_to(OLD).as_posix(), 'reviewed_evidence')
    exp = ROOT / 'references/experiments/mendeley-zv7y78twd9-v2'
    for name in ['Kristoffersen et al - 2024 SW - Semi-confined blast loading.pdf',
                 'setup_sketch_200mm_1.pdf', *[f'C4_20g00{i}.txt' for i in [1, 2, 3, 4]]]:
        archive(exp / 'raw' / name, 'sources/' + name, 'original_publication_or_instrument_data')
    for name in ['download_manifest.json', 'experiment_metadata.yaml', 'mapping.yaml',
                 'trigger_and_baseline_audit.json', 'data_quality.json', 'paper_text.txt']:
        archive(exp / name, 'sources/' + name, 'source_identity_and_interpretation')
    run = ROOT / 'references/runs/20261022-a03'
    for name in ['A03-run.json', 'A03-audit.json', 'A03-build.json', 'A03-pressure.csv',
                 'A03/postProcessing/probes/0/p']:
        archive(run / name, 'simulation/' + name, 'existing_operator_reference')
    for rel in ['tasks/A03/task.yaml', 'references/contracts/A03.yaml',
                'references/review/round6/tasks/A03.json',
                'references/review/round6/source-mass-energy/A03.json',
                'references/review/round6/temperature/A03.json',
                'tools/build_a03_complete_review.py', 'tools/build_a03_review_pdf.py']:
        archive(ROOT / rel, 'reproduction/' + rel, 'reviewed_conditions_or_analysis_recipe')
    vis = Path('C:/Users/28027/.codex/visualizations/2026/11/05/01a1ab30-2d62-7041-865c-27325362d1e9/a03-complete-review.html')
    archive(vis, 'reviewed_package/a03-complete-review.html', 'inline_visual_as_reviewed')
    preview = ROOT.parents[2] / '.codex_tmp/a03-complete-preview.html'
    archive(preview, 'reviewed_package/a03-complete-review-standalone.html', 'standalone_visual_as_reviewed')
    save(case / 'archive_manifest.json', {'task_id': 'A03', 'archived_on': DATE,
         'purpose': 'Private review and later thesis citation; not Agent input.',
         'files': manifest})
    decision = {'decision_id': 'A03-human-admission-20261105', 'task_id': 'A03', 'date': DATE,
        'reviewer': '负责人（当前会话用户）', 'recorded_by': '助手按原话转录',
        'source': 'current_conversation_explicit_user_feedback', 'verbatim_feedback': QUOTE,
        'decision': 'qualified_for_benchmark_use', 'human_case_qualified': True,
        'selected_for_benchmark': True,
        'scope': 'Accept the A03 case as presented in the complete visual and six-page package for benchmark admission under key-feature evaluation.',
        'reviewed_package': 'reviewed_package/output/pdf/A03_complete_review.pdf',
        'reviewed_pdf_sha256': sha(case / 'reviewed_package/output/pdf/A03_complete_review.pdf'),
        'reviewed_metrics_sha256': sha(case / 'reviewed_package/complete_review_metrics.json'),
        'retained_diagnostic_mape_percent': {'trial_1': 7.10799024520436,
            'trial_2': 13.781862173799228, 'trial_4': 6.778101069213865},
        'reference_trial_or_aggregation_selected_by_this_feedback': None,
        'technical_limitations_are_not_claimed_repaired': True,
        'legacy_gold_or_scorer_automatically_modified': False,
        'new_solver_or_model_authorization': False,
        'approval_process': 'AI整理并提出建议；负责人查看可视化后明确确认；助手转录。'}
    save(case / 'decisions/20261105_acceptance.json', decision)
    (case / 'decisions/20261105_acceptance.md').write_text(
        '# A03 人工审核结论\n\n日期：2026-11-05。审核人：负责人（当前会话用户）；记录方式：助手按原话转录。\n\n'
        f'> {QUOTE}\n\n'
        '**结论：A03人工审核合格，纳入首版benchmark。** 审核对象为已展示的完整资料包。该结论更新此前“暂缓入选”的建议，不再将A03列为等待人工入选决定。\n\n'
        '审核过程为AI整理和建议、负责人查看并确认，不能表述为无AI辅助的独立盲审。资料包中的原始技术限制、三个试次的全部误差及未核实事项按原样保留；未由本次反馈推定选定一个误差更小的参考试次，未宣称完成了模型修复或Agent实验。正式评分实现、参考试次聚合和协议冻结的整理另行记录，不撤回本次case入选决定。\n', encoding='utf-8')
    save(case / 'case_status.json', {'task_id': 'A03', 'updated_on': DATE,
         'status': 'human_qualified_selected', 'human_case_qualified': True,
         'selected_for_benchmark': True, 'complete_package_archived': True,
         'decision_record': 'decisions/20261105_acceptance.json',
         'legacy_ready_flag': False, 'legacy_gold_validated_flag': False,
         'legacy_flag_note': 'Historical implementation flags are separate from current human admission and have not been rewritten.'})
    (case / 'README.md').write_text('''# A03 人工审核资料

**当前结论：人工审核合格，纳入首版benchmark。** 负责人于2026-11-05看过完整可视化后明确确认；[原话与记录](decisions/20261105_acceptance.md)。

## 审核资料

- [六页完整审核PDF](reviewed_package/output/pdf/A03_complete_review.pdf)
- [可离线打开的完整对比](reviewed_package/a03-complete-review-standalone.html)
- [全部数值、假设与MAPE](reviewed_package/complete_review_metrics.json)、[九项逐点误差CSV](reviewed_package/peak_comparison_diagnostic.csv)
- [MAPE图](reviewed_package/diagnostic-mape.png)、[APE图](reviewed_package/pointwise-ape.png)、[未平移压力曲线](reviewed_package/pressure-curves-unshifted.png)
- [原文PDF](sources/Kristoffersen%20et%20al%20-%202024%20SW%20-%20Semi-confined%20blast%20loading.pdf)、[原始数据与下载血缘](sources/download_manifest.json)
- [原生压力数据](simulation/A03/postProcessing/probes/0/p)、[导出压力CSV](simulation/A03-pressure.csv)、[实际运行收据](simulation/A03-run.json)
- [逐文件来源与SHA256](archive_manifest.json)、[当前状态](case_status.json)

## 论文引用范围

本case采用第一组内径200mm钢筒、名义20g C4及Pi02/Pi03/Pi04三点；已有22g等效源数值条件及其差异详见审核PDF。试次1/2/4的条件性峰值MAPE为7.11%/13.78%/6.78%，全部试次和测点保留。试次2的Pi02单点APE为32.14%。没有独立时钟依据的到达MAPE或时程误差。

`reviewed_package/`是批准时材料的原样快照，内部“Gold待审”等状态属于材料提交时的历史状态；当前人工入选决定以`decisions/`和`case_status.json`为准。后续技术或参考规则修改应增加修订记录，不覆盖本次审核依据。此处的仿真为操作员参考算例，不能写成Agent端到端成功或未经建议的独立人评。

`sources/`保存原文、原始仪器数据与解释依据；`simulation/`保存用于比较的原生压力及运行证据；`reproduction/`保存题面、合同和复算脚本快照。大体积全场仍位于原运行归档，其文件血缘由收据记录。本目录属于私有审核/评分资料，不向被测Agent提供。
''', encoding='utf-8')


def refresh():
    rows = []
    for row in catalog():
        i = row['task_id']
        s = load(OUT / i / 'case_status.json')
        rows.append({'task_id': i, 'directory': i, 'status': s['status'],
                     'human_case_qualified': s['human_case_qualified'],
                     'selected_for_benchmark': s['selected_for_benchmark'],
                     'complete_package_archived': s['complete_package_archived'],
                     'future_simulation_requested': s.get('future_simulation_requested', False)})
    selected = [x['task_id'] for x in rows if x['selected_for_benchmark']]
    save(OUT / 'index.json', {'updated_on': DATE, 'candidate_directories': len(rows),
        'human_qualified_cases': selected, 'selected_for_first_benchmark': selected,
        'legacy_screening_snapshot': 'docs/screening_20261105.json',
        'legacy_snapshot_is_not_current_human_admission': True, 'cases': rows})
    lines = ['# Benchmark逐case人工审核归档', '',
        f'2026-11-05：已为现有{len(rows)}个候选建立独立目录；人工审核合格并入选：' + ('、'.join(selected) or '暂无') + '。', '',
        '每个case固定在`case_reviews/<case_id>/`维护，保存原文证据、仿真结果、条件与测点映射、全部误差、人工意见和修订记录。材料未齐的目录明确记为未审核；不由建目录推断批准。', '',
        '已提交的材料按文件哈希归档；人工意见保留原话、日期、审核对象与转录身份。原论文与仿真文件保持来源身份。此目录是当前人工入选状态入口，旧轮次筛选表和未批准快照保留历史身份。', '',
        '| Case | 当前结论 | 资料 |', '| --- | --- | --- |']
    for x in rows:
        label = ('人工审核合格，首版入选' if x['human_case_qualified'] else
                 '人工同意暂缓，后续补仿真及APE/MAPE' if x['status'] == 'human_deferred_pending_simulation' else
                 '整题资料待审' if x['complete_package_archived'] else '待整理及审核')
        lines.append(f"| {x['task_id']} | {label} | [{x['task_id']}目录]({x['task_id']}/README.md) |")
    (OUT / 'README.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')


def seal(case_id):
    assert case_id in {r['task_id'] for r in catalog()}
    case = OUT / case_id
    manifest = load(case / 'archive_manifest.json')
    known = {r['archive_path'] for r in manifest['files']}
    for path in sorted(case.rglob('*')):
        rel = path.relative_to(case).as_posix()
        if not path.is_file() or rel in known or rel in ['archive_manifest.json', 'case_status.json', 'README.md'] or rel.startswith('decisions/'):
            continue
        manifest['files'].append({'archive_path': rel, 'sha256': sha(path),
            'bytes': path.stat().st_size, 'role': 'review_artifact_prepared_for_human_feedback'})
    save(case / 'archive_manifest.json', manifest)
    status = load(case / 'case_status.json')
    status.update(updated_on=DATE, complete_package_archived=True)
    if not status['human_case_qualified'] and not status.get('decision_record'):
        status['status'] = 'awaiting_whole_case_feedback'
    save(case / 'case_status.json', status)


def check():
    index = load(OUT / 'index.json')
    assert len(index['cases']) == len(catalog()) == 30
    for row in index['cases']:
        case = OUT / row['task_id']
        s = load(case / 'case_status.json')
        assert (case / 'README.md').is_file()
        assert all(row[k] == s[k] for k in ['status', 'human_case_qualified', 'selected_for_benchmark', 'complete_package_archived'])
        if s['complete_package_archived']:
            for r in load(case / 'archive_manifest.json')['files']:
                assert sha(case / r['archive_path']) == r['sha256'], r
        if s.get('decision_record'):
            d = load(case / s['decision_record'])
            assert d['verbatim_feedback']
            assert d['human_case_qualified'] == s['human_case_qualified']
            assert d['selected_for_benchmark'] == s['selected_for_benchmark']
        if s['human_case_qualified']:
            assert s.get('decision_record')
    print(json.dumps({'case_directories': len(index['cases']), 'human_qualified': index['human_qualified_cases'],
        'archive_hashes_verified': True, 'new_solver_runs': 0}, ensure_ascii=False))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--initialize', action='store_true')
    p.add_argument('--record-a03-approval', action='store_true')
    p.add_argument('--refresh', action='store_true')
    p.add_argument('--seal-package')
    p.add_argument('--check', action='store_true')
    args = p.parse_args()
    if args.initialize:
        initialize()
    if args.record_a03_approval:
        a03()
    if args.seal_package:
        seal(args.seal_package)
    if args.initialize or args.record_a03_approval or args.refresh or args.seal_package:
        refresh()
    if args.check:
        check()
