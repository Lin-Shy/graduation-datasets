"""Per-task evidence/data/metric coverage; does not infer absent experiments."""
from pathlib import Path
import csv
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import tasks,load,dump

rows=[]
for t in tasks():
    tid=t['id'];p=t.get('construction_progress',{});c=load(ROOT/t['private_contract'])
    form=t['reference']['experimental_available_form']
    row={'task_id':tid,'split':t['split'],'physical_input_built':p.get('reference_input_built',False),
        'full_contract_frozen':c['frozen'],'numerical_pressure_history_generated':p.get('gold_generated',False),
        'numerical_gold_validated':p.get('gold_validated',False),'experimental_form':form,
        'experimental_history_comparable':False,'experimental_quantities_comparable':False,
        'experimental_quantities_in_source':('R3 Figure16 dimensionless pressure-ratio scalars; no pressure history' if tid=='A02' else
            'recorded_pressure_history; sampled_peak_time_differences' if tid=='A03' else
            'published_peak_overpressure; published_arrival; published_impulse' if tid in ('A04','A05') or tid.startswith('B07') else
            'Beyer published single-wall baseline peak/total_impulse; unmatched current author variants' if tid.startswith(('B04','B10')) else
            'not_applicable_author_numerical' if 'self-designed' in t['source_refs'] else 'not_acquired'),
        'history_nrmse_from_published_tables':False,'experimental_impulse_window_verified':tid=='A05',
        'experimental_impulse_window_s':.05 if tid=='A05' else None,
        'new_source_reliable_R2_rows':24 if tid=='A05' else 0,
        'required_final_time_s':c.get('minimum_physical_end_time_s'),
        'native_sampling':'patchProbes' if tid=='A03' else 'point_probes' if p.get('reference_input_built') else 'pending',
        'actual_acquired_experimental_form':('R3 pressure-ratio scalars' if tid=='A02' else
            'R2 published scalars and local incomplete R3 pressure segment' if tid=='A04' else
            'R2 shot10:25 mapped sensors/24 source-reliable rows, total impulse to50ms; R3 histories, only location4 visually confirmed' if tid=='A05' else form),
        'visual_review_user_confirmed':tid in ('A02','A04','A05'),
        'scientific_review_ready':p.get('scientific_review_ready',False),
        'human_scientific_approval':'pending',
        'formal_experimental_metric_eligibility':False,
        'unresolved':'; '.join(t['unresolved'])}
    rows.append(row)
with (ROOT/'docs/data_metric_coverage.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
dump(ROOT/'docs/data_metric_coverage.json',{'tasks':rows,
    'policy':'A data form in a source is distinct from a calibrated condition-matched measurable quantity. No fabricated experiment error or NRMSE from scalar tables.'})
print('wrote actual data/metric coverage for',len(rows),'tasks')
