"""A04 fixed early-phase peaks, gated by complete healthy 8 ms delivery."""
import argparse, csv, importlib.util, json, math
from pathlib import Path

loader = importlib.util.spec_from_file_location(
    'a04_frozen_core', Path(__file__).with_name('score_reference_core_snapshot.py'))
core = importlib.util.module_from_spec(loader)
loader.loader.exec_module(core)


def analyze(package, case):
    spec = json.loads((package/'specification.json').read_text(encoding='utf8'))
    c = spec['comparison']
    result = core.analyze(package, case)
    lo, hi = c['peak_metric_window_s']
    run = json.loads((package/'run.json').read_text()) if (package/'run.json').exists() else {}
    eligible = (result['full_window_all_sensors'] and run.get('completed') is True
                and not run.get('health_failure'))
    for sensor, pred in result['predictions'].items():
        values = []
        for f in sorted((case/'postProcessing'/sensor).glob('*/p')):
            for line in f.read_text().splitlines():
                if not line.strip() or line.lstrip().startswith('#'):
                    continue
                try:
                    row = [float(x) for x in line.split()]
                    if len(row) == 2 and all(math.isfinite(v) for v in row) and lo <= row[0] <= hi:
                        values.append(row[1])
                except ValueError:
                    pass  # Frozen core records malformed rows and blocks completion.
        pred['full_delivery_window_peak_Pa'] = pred.pop('full_peak_Pa')
        pred['observed_early_phase_peak_Pa'] = max(values)-c['pressure_baseline_Pa'] if values else None
        pred['full_peak_Pa'] = pred['observed_early_phase_peak_Pa'] if eligible else None
    for row, reference in zip(result['rows'], c['reference_rows']):
        pred = result['predictions'][row['sensor_id']]['full_peak_Pa']
        row.update(source_trial=reference['source_trial'], simulation_peak_Pa=pred,
                   APE_percent=100*abs(pred-row['reference_peak_Pa'])/row['reference_peak_Pa'] if pred is not None else None)
    groups = c['MAPE_groups']
    assert {g: sum(r['trial'] == g for r in result['rows']) for g in groups} == groups
    assert len(result['required_sensors']) == c['required_prediction_count']
    result['per_trial_MAPE_percent'] = {
        g: math.fsum(r['APE_percent'] for r in result['rows'] if r['trial'] == g)/n if eligible else None
        for g, n in groups.items()}
    result.update(pooled_MAPE_percent=None, peak_metric_window_s=[lo, hi],
                  required_delivery_window_s=c['window_s'],
                  pooled_MAPE_not_defined_reason='Target B1 and source-control A are separate fixed populations; both orientations must be reported.',
                  source_orientation=spec['source']['orientation_id'], arrival_accuracy='not_scored')
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--case', type=Path, required=True)
    a = p.parse_args()
    result = analyze(a.package, a.case)
    out = a.package/'diagnostics'
    out.mkdir(exist_ok=True)
    (out/'peak_comparison.json').write_text(json.dumps(result, indent=2)+'\n')
    with (out/'peak_comparison.csv').open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(result['rows'][0]))
        w.writeheader()
        w.writerows(result['rows'])
    print(json.dumps({'status': result['status'], 'per_group_MAPE_percent': result['per_trial_MAPE_percent'], 'pooled_MAPE_percent': None}))
