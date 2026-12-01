"""Build a dated, read-only summary of complete operator diagnostics.

This never dispatches a solver or changes source references, scoring or admission.
Every displayed APE is recalculated from the entire fixed upstream comparison CSV.
"""
import argparse
import csv
import datetime as dt
import hashlib
import html
import json
import math
import os
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path('D:/1/graduation-projects')
B = ROOT / 'graduation-datasets/chapter03_simulation_tasks/benchmark'
REV = B / 'case_reviews'
P = B / 'supplementary_simulations/20261105'

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def save(p, value):
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf8')

def csvread(p):
    with p.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

parser = argparse.ArgumentParser()
parser.add_argument('--output', required=True)
parser.add_argument('--snapshot', required=True)
parser.add_argument('--include-erdc', action='store_true')
args = parser.parse_args()
out = Path(args.output).resolve()
assert out.is_relative_to(REV) and not out.exists(), 'Use a new review directory.'
snapshot_path = Path(args.snapshot).resolve()
snapshot = read(snapshot_path)
queue = read(P / 'all_case_simulation_queue.json')
assert len(queue['registered_cases']) == 30

inputs = {}
manifest_checks = []
def bind(p):
    p = p.resolve()
    inputs[str(p)] = {'path': str(p), 'bytes': p.stat().st_size, 'sha256': sha(p)}
    return p

def verify_review(folder):
    mp = bind(folder / 'review_manifest.json')
    mf = read(mp)
    for row in mf['files']:
        target = (folder / row['path']).resolve()
        assert target.is_relative_to(folder.resolve())
        assert sha(target) == row['sha256'], str(target)
    manifest_checks.append({'path': str(mp), 'sha256': sha(mp),
                            'members_rehashed': len(mf['files'])})
    for name in ['comparison.csv', 'independent_recalculation.json']:
        bind(folder / name)
    return read(folder / 'independent_recalculation.json')

rows, group_expected, group_labels, group_links, group_notes = [], {}, {}, {}, {}
attempts = []
unscored = []

def add_group(case, attempt, group, label, expected, review, note):
    key = '|'.join([case, attempt, group])
    assert key not in group_expected
    group_expected[key] = expected
    group_labels[key] = label
    group_links[key] = review
    group_notes[key] = note
    return key

def add_row(key, case, attempt, group, point, trial, reference, prediction, upstream_ape, kind, path):
    reference, prediction = float(reference), float(prediction)
    assert reference > 0 and math.isfinite(reference) and math.isfinite(prediction)
    ape = abs(prediction - reference) / abs(reference) * 100
    assert math.isclose(ape, float(upstream_ape), rel_tol=1e-12, abs_tol=1e-9)
    rows.append({'case': case, 'attempt': attempt, 'group': group, 'group_key': key,
                 'sensor': point, 'trial': str(trial), 'reference_kind': kind,
                 'reference_peak_kPa': reference, 'simulation_peak_kPa': prediction,
                 'APE_percent': ape, 'source_comparison': str(path),
                 'complete_window': True, 'formal_DSH_score': False})

# A03 is the existing, explicitly human-selected case; retain all three trials.
a03 = REV / 'A03/reviewed_package'
a03m = bind(REV / 'A03/archive_manifest.json')
for name in ['complete_review_metrics.json', 'peak_comparison_diagnostic.csv']:
    path = bind(a03 / name)
    match = [r for r in read(a03m)['files'] if r['archive_path'] == 'reviewed_package/' + name]
    assert len(match) == 1 and sha(path) == match[0]['sha256']
am = read(a03 / 'complete_review_metrics.json')
assert am['numerical_result']['solver_completed']
arows = csvread(a03 / 'peak_comparison_diagnostic.csv')
assert len(arows) == 9
for trial in am['trials']:
    t = str(trial['trial'])
    key = add_group('A03', 'existing-reviewed', 'trial' + t, 'A03 · 实验试次' + t,
                    trial['diagnostic_peak_mape_percent'], a03 / 'a03-complete-review-standalone.html',
                    '既有诊断，负责人已认可入选；试次3由论文剔除，保留试次1/2/4。')
    rr = [r for r in arows if r['trial'] == t]
    assert len(rr) == trial['n_expected'] == trial['n_compared'] == 3
    for r in rr:
        add_row(key, 'A03', 'existing-reviewed', 'trial' + t, r['experiment_sensor'] + '→' + r['numerical_sensor'],
                t, r['reference_table1_kpa'], r['simulation_peak_overpressure_kpa'], r['ape_percent'],
                'experimental', a03 / 'peak_comparison_diagnostic.csv')
attempts.append({'case': 'A03', 'attempt': 'existing-reviewed', 'mandatory': 3, 'complete': 3,
                 'run_window_ms': 4, 'metric_window_ms': 4, 'note': '负责人已认可首版入选；Gold无新增批准。'})

a04 = REV / 'A04/followup/both_orientations_result_20261106'
av = verify_review(a04)
acsv = csvread(a04 / 'comparison.csv')
assert len(acsv) == 12 and av['all_four_required_predictions_complete']
for orientation, label in [('flat', '平放'), ('edge', '立放')]:
    v = av['orientations'][orientation]
    assert v['task_completion_pass'] and v['required_sensor_count'] == v['full_window_sensor_count'] == 2
    for group, glabel in [('B1_target_trials1_3', 'B1目标点'), ('A_control_trials1_3', 'A控制点')]:
        key = add_group('A04', orientation, group, f'A04 · {label} · {glabel}',
                        v['MAPE_percent_by_fixed_group'][group], a04 / 'index.html',
                        '200g近似砖源；原文绝对尺寸单位冲突未解决，两种朝向均保留。')
        rr = [r for r in acsv if r['orientation'] == orientation and r['group'] == group]
        assert len(rr) == 3
        for r in rr:
            add_row(key, 'A04', orientation, group, r['sensor'], r['source_trial'],
                    r['reference_peak_kPa'], r['simulation_peak_kPa'], r['APE_percent'],
                    'experimental', a04 / 'comparison.csv')
    attempts.append({'case': 'A04', 'attempt': orientation, 'mandatory': 2, 'complete': 2,
                     'run_window_ms': 8, 'metric_window_ms': 4, 'note': '完整运行0–8ms；取峰固定0–4ms。'})

for case, folder, expected_rows, labels, note, window in [
    ('Beyer1986-Test4', REV / 'Beyer1986-Test4/followup/complete_result_20261106', 43,
     {'ground9': '地面9点', 'all17_table_height': '全部17点·表高', 'all17_figure_height': '全部17点·图高'},
     '原Test4诊断，不替代B04/B10变体；S8-2表高与图高分别报告，三组有重叠。', 60),
    ('Denny2022-Corner400g', REV / 'Denny2022-Corner400g/followup/complete_result_20261106', 23,
     {'experimental_means4': '实验均值4项', 'experimental_repeats15': '原实验15项', 'published_numerical4': '论文仿真4项'},
     '400g独立粗网格近似，不替代A04/200g；实验均值、原试次和论文仿真分别评价。', 10),
]:
    v = verify_review(folder)
    assert v['task_completion_pass'] and v['required_sensor_count'] == v['full_window_sensor_count']
    rr = csvread(folder / 'comparison.csv')
    assert len(rr) == expected_rows
    for group, label in labels.items():
        key = add_group(case, 'local-complete', group,
                        ('Beyer Test4' if case.startswith('Beyer') else 'Denny 400g') + ' · ' + label,
                        v['MAPE_percent_by_fixed_group'][group], folder / 'index.html', note)
        selected = [r for r in rr if r['group'] == group]
        assert len(selected) == {'ground9': 9, 'all17_table_height': 17, 'all17_figure_height': 17,
                                 'experimental_means4': 4, 'experimental_repeats15': 15, 'published_numerical4': 4}[group]
        for r in selected:
            add_row(key, case, 'local-complete', group, r['sensor'], r.get('source_trial', ''),
                    r['reference_peak_kPa'], r['simulation_peak_kPa'], r['APE_percent'],
                    'published_numerical' if group == 'published_numerical4' else 'experimental', folder / 'comparison.csv')
    attempts.append({'case': case, 'attempt': 'local-complete', 'mandatory': v['required_sensor_count'],
                     'complete': v['full_window_sensor_count'], 'run_window_ms': window,
                     'metric_window_ms': window, 'note': note})
    if case.startswith('Beyer'):
        p = bind(folder / 'sensor_predictions.csv')
        missing = [r for r in csvread(p) if not r['reference_peak_kPa']]
        assert len(missing) == 1 and missing[0]['sensor'] == 'S2-2'
        unscored.append({'case': case, 'attempt': 'local-complete', 'sensor': 'S2-2',
                         'simulation_peak_kPa': float(missing[0]['simulation_peak_kPa']),
                         'reference_peak_kPa': None, 'APE_percent': None,
                         'reason': '必需预测已完成；无可信匹配参考，不计算APE。'})

for attempt, folder, label in [
    ('C-8933820-a05', REV / 'A05/followup/c_cluster_scheduler_20261106/ch3-c-full-20261106t153847z/complete_review', 'C集群'),
    ('a05-fullbudget-local1', REV / 'A05/followup/full_window_review_20261106/local_independent', '原本机'),
]:
    v = verify_review(folder)
    assert v['task_completion_pass'] and v['required_sensor_count'] == v['full_window_sensor_count'] == 25
    rr = csvread(folder / 'comparison.csv')
    assert len(rr) == v['fixed_APE_denominator'] == 24
    key = add_group('A05', attempt, 'trial10', 'A05 · ' + label + ' · 试次10',
                    v['per_trial_MAPE_percent']['10'], folder / 'index.html',
                    '0.344kg PETN近似0.4kg m/46；模型匹配未批准。两个尝试分开保留，不择低误差。')
    for r in rr:
        add_row(key, 'A05', attempt, 'trial10', r['sensor'], r['trial'], r['reference_peak_kPa'],
                r['simulation_peak_kPa'], r['APE_percent'], 'experimental', folder / 'comparison.csv')
    pp = bind(folder / 'sensor_predictions.csv')
    mandatory = csvread(pp)
    assert len(mandatory) == 25
    missing = [r for r in mandatory if r['included_in_APE'] == 'False']
    assert len(missing) == 1 and missing[0]['sensor'] == 'BA3C'
    unscored.append({'case': 'A05', 'attempt': attempt, 'sensor': 'BA3C',
                     'simulation_peak_kPa': float(missing[0]['peak_kPa']), 'reference_peak_kPa': None,
                     'APE_percent': None, 'reason': '必需预测已完成；无可信匹配参考，不计算APE。'})
    attempts.append({'case': 'A05', 'attempt': attempt, 'mandatory': 25, 'complete': 25,
                     'run_window_ms': 50, 'metric_window_ms': 50, 'note': '同一固定工况的两个尝试分别报告；人工暂缓。'})

if args.include_erdc:
    erdc = REV / 'ERDC-SL99-5-0p11kg/followup/c_cluster_scheduler_20261107/ch3-c-full-20261106t203434z/complete_review'
    ev = verify_review(erdc)
    entry = queue['completed_native_diagnostics']['ERDC-SL99-5-0p11kg-v3-products']
    assert sha(erdc / 'review_manifest.json') == entry['review_manifest_sha256']
    assert ev['task_completion_pass'] and ev['required_sensor_count'] == ev['full_window_sensor_count'] == 6
    assert ev['fixed_APE_denominator'] == 18
    rr = csvread(erdc / 'comparison.csv')
    assert len(rr) == 18
    for trial in ['1', '2', '3']:
        key = add_group('ERDC-SL99-5-0p11kg', 'C-8936261-endpad1', 'trial' + trial,
                        'ERDC · 实验试次' + trial, ev['per_trial_MAPE_percent'][trial], erdc / 'index.html',
                        '固定原0.11kg C4工况的瞬时JWL产物近似；六点×三次实验18项全部保留，总体MAPE117.9931%。模型匹配未批准，不替代B07变体。')
        selected = [r for r in rr if r['trial'] == trial]
        assert len(selected) == 6
        for r in selected:
            add_row(key, 'ERDC-SL99-5-0p11kg', 'C-8936261-endpad1', 'trial' + trial, r['sensor'],
                    trial, r['reference_peak_kPa'], r['simulation_peak_kPa'], r['APE_percent'],
                    'experimental', erdc / 'comparison.csv')
    assert math.isclose(sum(r['APE_percent'] for r in rows if r['case'] == 'ERDC-SL99-5-0p11kg') / 18,
                        ev['pooled_MAPE_percent'], abs_tol=1e-9)
    attempts.append({'case': 'ERDC-SL99-5-0p11kg', 'attempt': 'C-8936261-endpad1', 'mandatory': 6,
                     'complete': 6, 'run_window_ms': 540.02, 'metric_window_ms': 540,
                     'note': '六点完整0–540ms；积分端点540.02ms只用于覆盖，540ms后样本排除。原本机尝试仍运行。'})

assert len(rows) == (153 if args.include_erdc else 135)
assert len(group_expected) == (18 if args.include_erdc else 15)
assert len(attempts) == (8 if args.include_erdc else 7) and len(unscored) == 3
groups = []
for key, expected in group_expected.items():
    rr = [r for r in rows if r['group_key'] == key]
    mape = sum(r['APE_percent'] for r in rr) / len(rr)
    assert math.isclose(mape, expected, rel_tol=1e-12, abs_tol=1e-9), key
    groups.append({'key': key, 'label': group_labels[key], 'case': rr[0]['case'],
                   'attempt': rr[0]['attempt'], 'group': rr[0]['group'], 'n': len(rr),
                   'MAPE_percent': mape, 'APE_min_percent': min(r['APE_percent'] for r in rr),
                   'APE_max_percent': max(r['APE_percent'] for r in rr),
                   'reference_kind': rr[0]['reference_kind'], 'review_html': str(group_links[key]),
                   'qualified_at_30': mape <= 30, 'higher_accuracy_at_15': mape <= 15,
                   'note': group_notes[key]})
    for r in rr:
        r['fixed_group_MAPE_percent'] = mape
assert sum(g['qualified_at_30'] for g in groups) == 3
assert any(r['case'] == 'A03' and r['APE_percent'] > 30 for r in rows)
assert sum(r['reference_kind'] == 'published_numerical' for r in rows) == 4

out.mkdir(parents=False)
bind(snapshot_path)
queue_copy = out / 'candidate_queue_snapshot.json'
queue_copy.write_bytes((P / 'all_case_simulation_queue.json').read_bytes())
(out / 'native_observation_snapshot.json').write_bytes(snapshot_path.read_bytes())
bind(queue_copy)
shutil_source = out / 'build_complete_accuracy_overview.py'
shutil_source.write_bytes(Path(__file__).read_bytes())
rowfile = f'all{len(rows)}_comparisons.csv'
groupfile = f'all{len(groups)}_fixed_groups.csv'
attemptfile = f'all{len(attempts)}_complete_attempts.csv'
casecount = len(set(r['case'] for r in rows))
for name, data in [(rowfile, rows), (groupfile, groups),
                   (attemptfile, attempts), ('mandatory_without_reference.csv', unscored)]:
    with (out / name).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)

plt.rcParams.update({'font.family': 'Microsoft YaHei', 'axes.unicode_minus': False, 'font.size': 10})
fig, axes = plt.subplots(1, 2, figsize=(16, max(10, len(groups) * .55 + 2.5)), gridspec_kw={'width_ratios': [1, 1]})
for ax in axes:
    ax.axvspan(0, 15, color='#e5f2ec', zorder=0)
    ax.axvline(15, color='#208366', ls=':', lw=1.4)
    ax.axvline(30, color='#c77716', ls='--', lw=1.4)
    ax.set_xlim(0, 105)
    ax.set_ylim(len(groups) - .3, -.7)
    ax.grid(axis='x', alpha=.16)
    ax.spines[['top', 'right']].set_visible(False)
ys = list(range(len(groups)))
colors = ['#208366' if g['qualified_at_30'] else '#6b5ca5' if g['reference_kind'] == 'published_numerical' else '#bd6255' for g in groups]
axes[0].barh(ys, [g['MAPE_percent'] for g in groups], color=colors, height=.58)
axes[0].set_xlim(0, max(105, max(g['MAPE_percent'] for g in groups) * 1.20))
right_limit = max(105, max(r['APE_percent'] for r in rows) * 1.2)
axes[1].set_xlim(0, right_limit)
if args.include_erdc:
    axes[1].set_xscale('symlog', linthresh=30, linscale=1)
    axes[1].set_xticks([0, 15, 30, 100, 300, 1000], ['0', '15', '30', '100', '300', '1000'])
axes[0].set_yticks(ys, [g['label'] for g in groups])
axes[0].set_xlabel('固定分组 MAPE (%)')
axes[0].set_title(f'分组平均误差：保留全部{len(groups)}组')
for y, g in enumerate(groups):
    axes[0].text(g['MAPE_percent'] + 1.1, y, f"{g['MAPE_percent']:.2f}%", va='center', fontsize=9)
    rr = [r for r in rows if r['group_key'] == g['key']]
    for i, r in enumerate(rr):
        jitter = (i - (len(rr) - 1) / 2) * .50 / max(1, len(rr) - 1)
        axes[1].scatter(r['APE_percent'], y + jitter, s=20, alpha=.65, color=colors[y], edgecolors='none')
    axes[1].text(right_limit * .96, y, f"n={len(rr)}", ha='right', va='center', fontsize=8, color='#48505c')
axes[1].set_yticks(ys, [''] * len(groups))
axes[1].set_title(f'全部{len(rows)}项 APE：重复试次与重叠组均保留')
axes[1].set_xlabel('逐项 APE (%) · 30%以内线性，以上对数刻度' if args.include_erdc else '逐项 APE (%) · 点位仅做纵向错开以便阅读')
fig.suptitle('已完成算例的峰值误差总览', fontsize=18, y=.98)
fig.text(.50, .935, '绿色：MAPE≤30%　红色：实验参考且未达标　紫色：论文仿真参考且未达标', ha='center', fontsize=11)
tail = 'ERDC的C完整结果已纳入，原本机尝试仍运行。' if args.include_erdc else 'ERDC运行中，不纳入完整成绩。'
fig.text(.5, .025, '虚线30%为合格线，点线15%为较高精度线；各组不可合并平均，重叠项不代表独立样本。\n仅A03已获人工入选；其余为条件诊断，均非正式DSH成绩。' + tail, ha='center', fontsize=10)
fig.subplots_adjust(left=.26, right=.97, top=.89, bottom=.12, wspace=.08)
fig.savefig(out / 'overview.png', dpi=180)
plt.close(fig)

def esc(v):
    return html.escape(str(v), quote=True)

def link(path, label):
    return '<a href="' + esc(os.path.relpath(path, out).replace(os.sep, '/')) + '">' + esc(label) + '</a>'

group_html = ''.join('<tr><td>' + link(g['review_html'], g['label']) + '</td><td>' + ('实验' if g['reference_kind'] == 'experimental' else '论文仿真') +
                     f"</td><td>{g['n']}</td><td>{g['MAPE_percent']:.4f}%</td><td>{g['APE_min_percent']:.2f}–{g['APE_max_percent']:.2f}%</td><td>" +
                     ('较高精度档' if g['higher_accuracy_at_15'] else '合格' if g['qualified_at_30'] else '未达30%标准') + '</td></tr>' for g in groups)
point_html = ''.join(f'<tr data-case="{esc(r["case"])}" data-group="{esc(r["group_key"])}" data-kind="{r["reference_kind"]}"><td>{esc(r["case"])}</td><td>{esc(r["attempt"])}</td><td>{esc(r["group"])}</td><td>{esc(r["sensor"])}</td><td>{esc(r["trial"])}</td><td>{r["reference_peak_kPa"]:.6f}</td><td>{r["simulation_peak_kPa"]:.6f}</td><td>{r["APE_percent"]:.4f}%</td><td>{r["fixed_group_MAPE_percent"]:.4f}%</td></tr>' for r in rows)
attempt_html = ''.join(f'<tr><td>{esc(a["case"])}</td><td>{esc(a["attempt"])}</td><td>{a["complete"]}/{a["mandatory"]}</td><td>0–{a["run_window_ms"]}ms</td><td>0–{a["metric_window_ms"]}ms</td><td>{esc(a["note"])}</td></tr>' for a in attempts)
unscored_html = ''.join(f'<tr><td>{esc(r["case"])}</td><td>{esc(r["attempt"])}</td><td>{esc(r["sensor"])}</td><td>{r["simulation_peak_kPa"]:.6f}</td><td>—</td><td>{esc(r["reason"])}</td></tr>' for r in unscored)
live_rows = []
for key in ['C-8936261-erdc', 'erdc-fullbudget-local1']:
    r = snapshot['runs'][key]
    time = r.get('last_collected_time_s', r.get('latest_started_time_s'))
    outcome = '已完整回收；18项MAPE117.9931%' if args.include_erdc and key.startswith('C-') else '该尝试待完整回收'
    live_rows.append(f'<tr><td>{esc(key)}</td><td>{esc(r["actual_state"])}</td><td>{time * 1000:.3f}/540ms</td><td>{outcome}</td></tr>')
states = {
    'independent_experimental_or_published_numerical_reference_not_established': '尚未建立独立实验或论文数值参考',
    'source_EOS_and_global_source_position_pending': '爆源EOS及全局位置待闭合',
    'existing_experimental_diagnostics_and_human_acceptance_retained': '已有人工作为合格case认可，既有误差保留',
    'published_brick_unit_inconsistency_pending_not_silently_resolved': '双朝向诊断已完成，原文尺寸单位冲突待解决',
    'conditional_native_complete_accuracy_failed_model_match_unapproved': '条件诊断完成，误差未达标，模型匹配未批准',
    'selected_condition_geometry_material_and_reference_values_not_yet_closed': '工况、几何、材料或参考值尚未闭合',
    'registered_variant_unmatched_to_Beyer_single_wall_experiment': '变体与Beyer原实验未匹配，不能转移原工况误差',
    'registered_variant_unmatched_to_original_experiment': '变体与原实验未匹配，不能转移原工况误差',
}
candidate_html = ''.join('<tr><td>' + link(REV / r['task_id'] / 'README.md', r['task_id']) + '</td><td>' +
                          esc(states.get(r['state'], r['state'])) + '</td><td>' + ('已认可入选' if r['human_selected'] else '没有新增入选批准') + '</td></tr>' for r in queue['registered_cases'])
group_options = ''.join(f'<option value="{esc(g["key"])}">{esc(g["label"])}</option>' for g in groups)
case_options = ''.join(f'<option>{esc(c)}</option>' for c in dict.fromkeys(r['case'] for r in rows))
notes_html = ''.join('<li>' + esc(note) + '</li>' for note in dict.fromkeys(group_notes.values()))
body = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>已完成算例误差总览</title>
<style>body{margin:0;background:#f1f4f8;color:#17283a;font:15px/1.65 "Microsoft YaHei",sans-serif}main{max-width:1180px;margin:auto;padding:32px 24px}h1{font-size:30px;margin:0}h2{font-size:21px;margin:24px 0 12px}p{margin:10px 0}section{background:white;border:1px solid #dce3eb;border-radius:12px;padding:20px;margin:18px 0}.muted{color:#586a7b}.notice{border-left:4px solid #c77716;padding-left:15px}img{width:100%;height:auto}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;font-size:13px}th,td{padding:9px 10px;border-bottom:1px solid #e1e7ed;text-align:left;vertical-align:top}th{background:#edf2f6;position:sticky;top:0}a{color:#176f9d}select{padding:8px;max-width:100%;margin:5px 10px 5px 0}#points{min-width:1080px}#points td:nth-last-child(-n+4){white-space:nowrap}.pill{display:inline-block;background:#e8f0f6;border-radius:20px;padding:6px 14px;margin:8px 10px 8px 0}.formula{font-family:Consolas,monospace}li{margin:7px 0}@media(max-width:700px){main{padding:15px 10px}section{padding:12px}h1{font-size:24px}}</style><main>
<h1>已完成算例的峰值误差总览</h1><p class="muted">归档日期：2026-11-07 · 原文、完整压力曲线、逐点误差和原生场均保留在各case独立目录。</p>
<div><span class="pill">5个原工况身份</span><span class="pill">7个完整运行尝试</span><span class="pill">15个固定评价组</span><span class="pill">135项APE</span></div>
<p class="notice">只有A03已获负责人明确认可入选。其他已完成运行是事前声明近似条件下的诊断，模型匹配、入选及Gold没有新增批准；全部结果均非正式DSH端到端成绩。</p>
<section><h2>先看误差分布</h2><img src="overview.png" alt="十五个固定组的MAPE及全部一百三十五项APE"><p>MAPE≤30%为合格，≤15%为较高精度档。A03三个试次MAPE均在15%以内，但试次2的Pi02单项APE为32.14%，该点照常保留。其余12组均未达到30%标准。</p><p>135项包含重复实验、重叠评价组及同工况不同尝试，不代表135个独立实验。不同组之间不合并平均，也不依据误差选择高度、朝向或运行尝试。</p></section>
<section><h2>完整固定分组</h2><p>点击组名进入该题原文、条件映射、实际仿真输出和完整审核包。这里重新核算每一项APE及原固定组MAPE，未重新求解。</p><div class="scroll"><table id="groups"><thead><tr><th>算例／固定分组及资料</th><th>参考类型</th><th>固定项数</th><th>MAPE</th><th>逐项APE范围</th><th>数值误差档</th></tr></thead><tbody>__GROUPS__</tbody></table></div><ul>__NOTES__</ul></section>
<section><h2>全部135项逐点对比</h2><p class="formula">APE = |仿真−参考| / |参考| ×100%；MAPE = 组内全部固定APE的算术平均。</p><p>参考与预测均为峰值超压，单位kPa；每题压力基线、测点和时间零点沿用各自审核包。所有纳入MAPE的参考均非零。筛选仅改变显示，不重新计算MAPE或改变分母。</p><label>算例 <select id="case"><option value="">全部</option>__CASES__</select></label><label>固定组 <select id="group"><option value="">全部</option>__OPTIONS__</select></label><label>参考 <select id="kind"><option value="">全部</option><option value="experimental">实验</option><option value="published_numerical">论文仿真</option></select></label><p id="shown">显示135/135项</p><div class="scroll" style="max-height:640px"><table id="points"><thead><tr><th>算例</th><th>尝试</th><th>固定组</th><th>测点</th><th>试次</th><th>参考kPa</th><th>仿真kPa</th><th>APE</th><th>原固定组MAPE</th></tr></thead><tbody>__POINTS__</tbody></table></div><p>下载：<a href="all135_comparisons.csv">全部135项CSV</a> · <a href="all15_fixed_groups.csv">15个固定组CSV</a></p></section>
<section><h2>任务完成与误差分开判断</h2><div class="scroll"><table><thead><tr><th>原工况</th><th>完整尝试</th><th>必需点齐备</th><th>运行窗口</th><th>取峰窗口</th><th>说明</th></tr></thead><tbody>__ATTEMPTS__</tbody></table></div><h2>有预测、无匹配参考的必需点</h2><p>以下三条记录均有完整预测；参考为空，因此APE为空。这些点仍参加任务完成核对，不能从必需点清单删除。</p><div class="scroll"><table><thead><tr><th>原工况</th><th>尝试</th><th>测点</th><th>仿真峰值kPa</th><th>APE</th><th>原因</th></tr></thead><tbody>__UNSCORED__</tbody></table></div></section>
<section><h2>ERDC仍在运行，完整误差留空</h2><p>以下是归档快照，不是实时页面。比较固定为0–540ms、六个测点×三次实验共18项。C积分终点540.02ms仅用于覆盖端点；540ms后样本全部排除，不用于取峰。旧C尝试短缺123.108ns，仍保留为窗口未完成、18项误差为空。</p><p class="muted">快照：__SNAPSHOT__</p><div class="scroll"><table><thead><tr><th>真实运行句柄</th><th>快照状态</th><th>物理时程</th><th>完整APE/MAPE</th></tr></thead><tbody>__LIVE__</tbody></table></div><p>__ERDC_LINK__ · <a href="native_observation_snapshot.json">快照原始证据</a></p></section>
<section><h2>原30候选全部保留</h2><p>完成若干原工况诊断，不等于其派生变体已匹配参考。缺项和暂缓状态完整保留，30%误差容限不替代工况匹配。</p><div class="scroll"><table id="candidates"><thead><tr><th>候选及独立目录</th><th>条件与参考状态</th><th>人工入选状态</th></tr></thead><tbody>__CANDIDATES__</tbody></table></div></section>
<p class="muted">__VERIFY_LINK__ · <a href="input_bindings.json">输入哈希</a> · <a href="candidate_queue_snapshot.json">原30候选台账快照</a> · <a href="all7_complete_attempts.csv">完整尝试CSV</a></p></main>
<script>function filterRows(){const c=document.getElementById('case').value,g=document.getElementById('group').value,k=document.getElementById('kind').value;let n=0;document.querySelectorAll('#points tbody tr').forEach(r=>{const show=(!c||r.dataset.case===c)&&(!g||r.dataset.group===g)&&(!k||r.dataset.kind===k);r.hidden=!show;if(show)n++;});document.getElementById('shown').textContent=`显示${n}/135项；原固定组MAPE及分母保持不变`;}['case','group','kind'].forEach(id=>document.getElementById(id).addEventListener('change',filterRows));</script></html>'''
body = body.replace('all135_comparisons.csv', rowfile).replace('all15_fixed_groups.csv', groupfile).replace('all7_complete_attempts.csv', attemptfile)
if args.include_erdc:
    body = body.replace('135', str(len(rows))).replace('5个原工况身份', f'{casecount}个原工况身份').replace('7个完整运行尝试', f'{len(attempts)}个完整运行尝试')
    body = body.replace('15个固定评价组', f'{len(groups)}个固定评价组').replace('15个固定组CSV', f'{len(groups)}个固定组CSV').replace('其余12组', f'其余{len(groups)-3}组')
    body = body.replace('ERDC仍在运行，完整误差留空', 'ERDC的C完整结果已纳入，原本机仍在运行')
    body = body.replace('归档日期：2026-11-07 ·', '归档日期：2026-11-07 · 右图APE在30%以内采用线性、以上采用对数刻度，数值不变 ·')
for tag, value in {'__GROUPS__': group_html, '__POINTS__': point_html, '__ATTEMPTS__': attempt_html,
                   '__UNSCORED__': unscored_html, '__LIVE__': ''.join(live_rows), '__CANDIDATES__': candidate_html,
                   '__CASES__': case_options, '__OPTIONS__': group_options, '__NOTES__': notes_html,
                   '__SNAPSHOT__': esc(snapshot_path.stem + ' UTC'),
                   '__ERDC_LINK__': link(REV / 'ERDC-SL99-5-0p11kg/CURRENT_REVIEW.md' if args.include_erdc else REV / 'ERDC-SL99-5-0p11kg/CURRENT_EXECUTION.md', 'ERDC当前结果与原文资料'),
                   '__VERIFY_LINK__': '<a href="verification.json">全部误差重新核算与范围说明</a>'}.items():
    body = body.replace(tag, value)
(out / 'index.html').write_text(body, encoding='utf8')
save(out / 'input_bindings.json', {'inputs': list(inputs.values()), 'upstream_review_manifests': manifest_checks})
save(out / 'verification.json', {
    'at_UTC': dt.datetime.now(dt.timezone.utc).isoformat(),
    'scope': 'Derived overview of all currently complete diagnostic comparison groups; arithmetic rechecked, upstream review-member hashes checked. Not a new native recomputation or a full-objective completion audit.',
    'case_identities_with_complete_diagnostics': casecount, 'complete_attempts': len(attempts),
    'all_fixed_groups': len(groups), 'all_comparison_rows': len(rows), 'experimental_rows': len(rows) - 4,
    'published_numerical_rows': 4, 'mandatory_predictions_without_reference': 3,
    'all_APEs_and_group_MAPEs_recalculated': True, 'all_included_references_positive': True,
    'APE_and_MAPE_agreement_tolerance_percent': 1e-9,
    'original30_candidates_retained': 30, 'all_original_group_denominators_retained': True,
    'groups': groups, 'attempts': attempts, 'unscored_mandatory_predictions': unscored,
    'groups_or_attempts_pooled_or_selected': False, 'native_inputs_or_scores_modified': False,
    'new_native_dispatch': False, 'human_admission_changed': False, 'Gold_approval_changed': False,
    'formal_DSH_score': False, 'objective_complete': False,
    'ERDC_C_complete_MAPE_percent': ev['pooled_MAPE_percent'] if args.include_erdc else None,
    'running_ERDC_local_full_APE_MAPE': None, 'upstream_review_manifests_verified': manifest_checks,
})
(out / 'README.md').write_text(f'# 已完成算例误差总览\n\n[打开可筛选总览](index.html)。{casecount}个原工况身份、{len(attempts)}个完整尝试、{len(groups)}个固定组、{len(rows)}项APE，另保留3条无匹配参考的必需点预测。所有误差依原固定组重新核算，不合并不同组、不选择较低误差尝试。\n\n仅A03已获明确人工入选；其他诊断不构成模型匹配、Gold或正式DSH成绩。原30候选与未闭合条件保留；{tail}\n', encoding='utf8')
save(out / 'manifest.json', {'files': [{'path': str(p.relative_to(out)).replace(os.sep, '/'),
                                      'sha256': sha(p), 'bytes': p.stat().st_size}
                                     for p in sorted(out.iterdir()) if p.is_file()]})
print(json.dumps({'output': str(out), 'rows': len(rows), 'groups': len(groups), 'complete_attempts': len(attempts),
                  'new_native_dispatch': False, 'new_accuracy_measurements': False, 'objective_complete': False}))
