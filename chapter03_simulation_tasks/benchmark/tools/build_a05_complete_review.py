"""Prepare the complete A05 review from existing publications and interface tests.

No physical simulation exists for this condition; all prediction errors stay null.
"""
import csv
import hashlib
import json
import shutil
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'case_reviews/A05'
EXP = ROOT / 'references/experiments/round5-johansson-msb450-shot10'
FONT = FontProperties(fname='C:/Windows/Fonts/msyh.ttc')


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    task = load(ROOT / 'tasks/A05/task.yaml')
    source = load(EXP / 'source-and-applicability.json')
    assert sha(ROOT / source['source']['path']) == source['source']['sha256']
    rows = list(csv.DictReader((EXP / 'experimental_R2.csv').open(encoding='utf-8-sig')))
    sensors = {s['sensor_id']: s for s in task['agent_input']['target_conditions']['sensors']}
    mapping = load(ROOT / 'references/review/round6/surface-mapping-result.json')
    native = {s['sensor_id']: s for s in mapping['sensors']}
    assert set(sensors) == set(native) == {r['sensor_id'] for r in rows}
    assert len(rows) == 25 and sum(r['source_valid'] == 'True' for r in rows) == 24
    paper = (ROOT / 'sources/round5/johansson-msb450-2012.txt').read_text(encoding='utf-8').split('\f')
    page119 = paper[118]
    parsed = {line.split()[0]: line.split()[-4:] for line in page119.splitlines()
              if line.strip() and line.split()[0] in sensors}
    assert len(parsed) == 25
    results = []
    for row in rows:
        sid = row['sensor_id']
        assert native[sid]['mapping_check_passed']
        assert all(abs(a-b) < 1e-12 for a, b in zip(sensors[sid]['position_m'], native[sid]['native_position_m']))
        f = native[sid]['file']
        assert sha(ROOT / f['path']) == f['sha256']
        if row['source_valid'] == 'True':
            expected = [float(row[k]) for k in ['peak_overpressure_pa', 'source_arrival_time_s',
                         'total_positive_impulse_pa_s', 'total_negative_impulse_magnitude_pa_s']]
            converted = [float(v.replace(',', '.')) for v in parsed[sid]]
            converted[0] *= 1000
            converted[1] /= 1000
            assert all(abs(a-b) < 1e-8 for a, b in zip(expected, converted)), sid
        else:
            assert sid == 'BA3C' and parsed[sid] == ['-'] * 4
        results.append({'sensor_id': sid, 'position_m': sensors[sid]['position_m'],
            'normal': sensors[sid]['normal_from_solid_to_fluid'], 'patch': native[sid]['patch'],
            'source_valid': row['source_valid'] == 'True',
            'reference_peak_kpa': float(row['peak_overpressure_pa'])/1000 if row['peak_overpressure_pa'] else None,
            'source_arrival_clock_ms': float(row['source_arrival_time_s'])*1000 if row['source_arrival_time_s'] else None,
            'simulation_peak_kpa': None, 'ape_percent': None,
            'missing_reason': 'no_authenticated_task_matched_physical_simulation',
            'interface_label_test_passed': True})
    save(OUT / 'evidence/comparison_and_findings.json', {
        'task_id': 'A05', 'date': '2026-11-05', 'review_status': 'awaiting_whole_case_feedback',
        'technical_recommendation': 'defer_first_release_currently_no_complete_material_bound_physical_run',
        'reference_identity': 'MSB450/TableB.2/shot10/location4/experimental_columns',
        'reference_rows_total': 25, 'reference_rows_reliable': 24,
        'source_table_all_96_nonmissing_scalars_rechecked': True,
        'source_invalid_sensors': ['BA3C'], 'delivered_sensor_set_proposed': list(sensors),
        'peak_metric_sensor_set_proposed': [r['sensor_id'] for r in results if r['source_valid']],
        'minimum_valid_reference_peak_kpa': min(r['reference_peak_kpa'] for r in results if r['source_valid']),
        'source_pressure': 'published positive peak overpressure; wall/roof/ground-normal sampling',
        'independent_time_zero': 'unverified',
        'physical_solver_window_required_s': .05, 'authenticated_complete_physical_run': False,
        'interface_test_is_not_physical_run': True,
        'peak_mape_percent': None, 'arrival_mape_percent': None, 'accuracy_band': None,
        'task_completion_pass': False, 'agent_e2e_success': None,
        'error_reason': 'missing_all_task_matched_physical_predictions; never zero or a reduced-denominator pass',
        'material_mapping': source['source_model_mapping'],
        'definition_conflict': source['FF02_definition_conflict_preserved'],
        'rows': results, 'new_solver_runs': 0, 'new_model_calls': 0, 'solver_modifications': 0})
    with (OUT / 'evidence/comparison_all_25.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(results[0]));w.writeheader();w.writerows(results)
    # Source figure crops, retaining page and bounds for later citation.
    crops = {'source-geometry.png': (14, (96, 548, 966, 1368)),
             'source-table-b2.png': (119, (96, 142, 966, 970)),
             'source-material.png': (33, (96, 412, 966, 1167)),
             'source-ground-location4.png': (19, (144, 998, 928, 1357)),
             'source-wall-sensors.png': (17, (96, 245, 966, 1190))}
    for name, (page, box) in crops.items():
        Image.open(OUT / f'evidence/source-page-{page:03}.png').crop(box).save(OUT / 'evidence' / name)
    save(OUT / 'evidence/source_crop_provenance.json', {
        name: {'source_pdf_page_1based': page, 'pixel_crop_box': box,
               'rendered_page': f'source-page-{page:03}.png'} for name, (page, box) in crops.items()})
    valid = [r for r in results if r['source_valid']]
    fig, ax = plt.subplots(figsize=(8.4, 8.8), layout='constrained')
    values = [r['reference_peak_kpa'] for r in valid]
    ax.barh(range(len(valid)), values, color='#326CAC', height=.65)
    ax.set_yticks(range(len(valid)), [r['sensor_id'] for r in valid]);ax.invert_yaxis()
    ax.set_xlim(0, max(values)*1.14)
    for i, val in enumerate(values):
        ax.text(val+4, i, f'{val:g}', va='center', fontsize=10)
    ax.set_xlabel('出版峰值超压 (kPa)', fontproperties=FONT)
    ax.set_title('试次10 / 位置4：24个可信参考；仿真峰值与MAPE缺失', fontproperties=FONT)
    ax.grid(axis='x', alpha=.15);ax.set_axisbelow(True)
    ax.spines[['top', 'right']].set_visible(False)
    fig.savefig(OUT / 'evidence/published-peaks-24.png', dpi=140);plt.close(fig)

    manifest = []
    def archive(src, relative, role):
        dst = OUT / relative
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists():
            assert sha(dst) == sha(src), dst
        else:
            shutil.copyfile(src, dst)
        manifest.append({'archive_path': relative, 'original_path': src.resolve().as_posix(),
                         'sha256': sha(src), 'bytes': src.stat().st_size, 'role': role})
    for rel in ['sources/round5/johansson-msb450-2012.pdf', 'sources/round5/johansson-msb450-2012.txt',
                'sources/round5/johansson-msb450-2012.pdf.receipt.json',
                'sources/downloaded/johansson-pdf-20261022.pdf',
                'references/experiments/johansson-2007/location4_table2.csv',
                'references/experiments/round5-johansson-msb450-shot10/source-and-applicability.json',
                'references/experiments/round5-johansson-msb450-shot10/experimental_R2.csv']:
        archive(ROOT / rel, 'sources/' + Path(rel).name, 'publication_and_reference_data')
    for rel in ['tasks/A05/task.yaml', 'references/contracts/A05.yaml', 'references/gold/A05/reference.yaml',
                'references/review/round6/tasks/A05.json', 'references/review/round6/temperature/A05.json',
                'references/review/round6/gold-recount.json',
                'references/review/round6/surface-mapping-result.json',
                'tools/build_a05_complete_review.py', 'tools/build_a05_review_pdf.py',
                'tools/build_a03_review_pdf.py']:
        archive(ROOT / rel, 'reproduction/' + rel, 'conditions_and_existing_evidence')
    for s in mapping['sensors']:
        archive(ROOT / s['file']['path'], 'interface_test/' + s['sensor_id'] + '/p', 'prescribed_static_label_not_physical_pressure')
    save(OUT / 'archive_manifest.json', {'task_id': 'A05', 'archived_on': '2026-11-05',
        'purpose': 'Private review and thesis evidence; no completed physical simulation implied.', 'files': manifest})
    print(json.dumps({'source_scalar_checks': 96, 'sensor_interface_checks': 25,
                      'physical_predictions': 0, 'MAPE': None, 'new_solver_runs': 0}))


if __name__ == '__main__':
    main()
