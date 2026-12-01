import math, statistics
from judge_statistics import dual_eas, cluster_intervals

def score_known(x):
    return type(x) in (float, int) and math.isfinite(x)

def metric_bounds(m, key):
    if key in ('EAS_arith', 'EAS_geo'): return m['eas_'+key[4:]+'_bounds']
    if key == 'K': return m['coverage_bounds']
    if key == 'Strict': return m['strict_bounds']
    x = m[key]
    return [x, x] if score_known(x) else [0., 1.]

def mean_metrics(a, b):
    result = dual_eas([a, b])
    for key in ('K', 'F', 'A', 'Strict'):
        result[key] = statistics.mean([a[key], b[key]]) if all(score_known(x[key]) for x in (a, b)) else 'not_applicable' if key == 'A' and a[key] == b[key] == 'not_applicable' else None
    result['coverage_bounds'] = [statistics.mean([a['coverage_bounds'][i], b['coverage_bounds'][i]]) for i in (0, 1)]
    result['strict_bounds'] = [statistics.mean([a['strict_bounds'][i], b['strict_bounds'][i]]) for i in (0, 1)]
    for key in ('F', 'A'):
        result[key+'_bounds'] = [statistics.mean([metric_bounds(a, key)[i], metric_bounds(b, key)[i]]) for i in (0, 1)]
    return result

def comparison(rows, target, key, include_failed=True):
    applicable = [r for r in rows if (include_failed or not r['generation_failed']) and (key != 'A' or r['conditional'])]
    pairs = [(r['question_id'], r[target][key]-r['human'][key]) for r in applicable if score_known(r[target][key]) and score_known(r['human'][key])]
    low_abs = high_abs = low_diff = high_diff = 0.
    for r in applicable:
        a = metric_bounds(r['human'], key); b = r[target].get(key+'_bounds') if key in ('F', 'A') and target == 'dual_mean' else metric_bounds(r[target], key)
        lo, hi = b[0]-a[1], b[1]-a[0]
        low_abs += 0 if lo <= 0 <= hi else min(abs(lo), abs(hi)); high_abs += max(abs(lo), abs(hi))
        low_diff += lo; high_diff += hi
    n = len(applicable); errors = [d for _, d in pairs]
    return dict(full_denominator=n, identified_pairs=len(pairs), unknown_or_missing_pairs=n-len(pairs),
                mae=statistics.mean(map(abs, errors)) if errors else None,
                bias_AI_minus_human=statistics.mean(errors) if errors else None,
                rmse=math.sqrt(statistics.mean(d*d for d in errors)) if errors else None,
                exact_rate=sum(abs(d) < 1e-9 for d in errors)/len(errors) if errors else None,
                within_025_rate=sum(abs(d) <= .25+1e-9 for d in errors)/len(errors) if errors and key in ('K', 'F', 'A') else None,
                within_025_full_denominator=sum(abs(d) <= .25+1e-9 for d in errors)/n if n and key in ('K', 'F', 'A') else None,
                fixed_denominator_mae_bounds=[low_abs/n, high_abs/n] if n else None,
                fixed_denominator_bias_bounds=[low_diff/n, high_diff/n] if n else None,
                uncertainty=cluster_intervals(pairs))
