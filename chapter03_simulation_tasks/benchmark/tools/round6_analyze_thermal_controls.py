"""Analyze real interposed native calls and field/pressure causal controls."""
from pathlib import Path
import csv,math,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.foam_mesh import read_mesh
from evaluator.foam_fields import read_field
from evaluator.output_validator import read_probe
from evaluator.numerical_metrics import positive_impulse
from tools.audit_reference_runs import LAYOUT
from tools.check_reference_physics import scalar_values
OUT=ROOT/'references/review/round6';BASE=ROOT/'references/runs/20261027-thermo-r6'
from tools.round6_thermal_helpers import proof,readcsv,equal_outputs,transient_energy

rows=[]
for p in sorted(BASE.glob('*-run.json')):
    run=load(p)
    if not run.get('completed_utc'):continue
    case=BASE/p.name.removesuffix('-run.json');row={'case':case.name,'run_receipt':proof(p),'completed_full_declared_window':run.get('solver_completed') is True,
        'declared_window_s':run['target_time_s'],'official_gold':False,'human_scientific_approval':'pending'}
    trace=case/'thermoTrace-summary.csv'
    if trace.exists():
        s=readcsv(trace);details=readcsv(case/'thermoTrace-cells.csv');clamped=[r for r in s if r['clamped_cells']>0]
        row.update(trace_executed=len(s)>0,trace_calls=len(s),maximum_clamped_cell_count=max(r['clamped_cells'] for r in s),
            first_clamp_call=clamped[0] if clamped else None,
            sum_unweighted_per_call_internal_energy_corrections_J=math.fsum(r['delta_internal_energy_J'] for r in s),
            correction_scope='Sum of internal-cell thermo corrector adjustments before RK blending; NOT net energy production over a physical interval. Boundary enthalpy reset is not included in this cell-volume sum.',
            minimum_observed_pre_reset_root_temperature_K=min((r['T_root_K'] for r in details),default=None),
            first_affected_cells=details[:6],trace_files=[proof(trace),proof(case/'thermoTrace-cells.csv')])
    if '-early-' in case.name:row['actual_saved_conserved_energy']=transient_energy(case)
    rows.append(row)
early_a=BASE/'B02-1-early-native';early_b=BASE/'B02-1-early-observe'
result={'runs':rows,'early_observation_equivalence':equal_outputs(early_a,early_b),
    'temperature_floor_changed':False,'original_solver_sources_changed':False,'diagnostic_controls_adopted':False,
    'native_energy_path':{'file':proof(OUT/'native-execution-paths/src/compressibleSystem/compressibleBlastSystem/compressibleBlastSystem.C'),
        'decode_sequence':'e=rhoE/rho-|U|^2/2; thermo.correct(); rhoE=rho*(e+|U|^2/2). Native internal-enthalpy correction therefore re-enters the conserved total-energy field.'},
    'interpretation':'A negative pre-reset mixture T in positive-density C4-dominated cells is a meaningful thermal admissibility failure, not an inactive-phase display artifact. EOS cold energy changes with activation; a post-reset caloric identity alone cannot establish admissibility or energy conservation.',
    'remaining_mechanism_question':'Upstream RK activation/mass/source synchronization requires stage evidence; activation before a programmed clock alone is not proof of a bug because advection is allowed.',
    'official_candidate_gold_added':0,'scientific_review_ready_added':0,'pressure_controls':[]}
full=BASE/'B02-1-full-observe';other=BASE/'B02-1-full-noEnergyReset'
if all((c.parent/(c.name+'-run.json')).exists() and load(c.parent/(c.name+'-run.json')).get('completed_utc') for c in (full,other)):
    if all(load(c.parent/(c.name+'-run.json')).get('solver_completed') for c in (full,other)):
        result['full_observation_equivalence_to_original']=equal_outputs(ROOT/'references/runs/20261022-fixed-b02/B02-1',full)
        b=load(full.parent/(full.name+'-build.json'));contract={'condition_id':b['condition_id'],'coordinate_system':'right-handed Cartesian SI m','pressure_definition':'gauge_static'}
        for i,point in enumerate(b['probes_m']):
            probe={'path':'postProcessing/probes/0/p','column_index':i,'position_m':point,'sensor_id':'P'+str(i+1),'sampling_kind':'point_static','normal':None,
                'input_pressure_unit':'Pa','input_pressure_definition':'absolute_static','baseline_pa':b.get('baseline_pa',101298.)}
            pair=[read_probe(c,probe,contract) for c in (full,other)];values=[]
            for s in pair:values.append({'peak_overpressure_Pa':max(s['overpressure_pa']),'positive_impulse_Pa_s':positive_impulse(s['time_s'],s['overpressure_pa'],0.,b['end_time_s']),'samples':len(s['time_s'])})
            metrics={key:100*abs(values[1][key]-values[0][key])/abs(values[0][key]) if values[0][key] else None for key in ('peak_overpressure_Pa','positive_impulse_Pa_s')}
            result['pressure_controls'].append({'sensor_id':probe['sensor_id'],'original_native_observed':values[0],'noEnergyReset_nonphysical_control':values[1],'difference_percent_relative_to_native':metrics,
                'clock_fitted':False,'scope':'Same original1.5ms physical window; changes demonstrate sensitivity to the enthalpy reset, not the scientific validity of the causal intervention.'})
        result['full_native_pressure_files']=[proof(c/'postProcessing/probes/0/p') for c in (full,other)]
    else:result['full_control_failure']='A causal control failed or did not reach the original target; no incomplete pressure comparison is promoted.'
activation=ROOT/'references/runs/20261027-construction-r6/B02-1-early-activationTrace'
if (activation/'activationTrace-summary.csv').exists():
    with (activation/'activationTrace-summary.csv').open() as f:data=list(csv.DictReader(f))
    result['activation_RK_trace']={'summary_file':proof(activation/'activationTrace-summary.csv'),'cell_file':proof(activation/'activationTrace-cells.csv'),
        'observed_stage_rows':len(data),'native_state_equivalence':equal_outputs(early_a,activation),'rows':data}
dump(OUT/'C4-thermal-controls.json',result)
print('thermal controls',len(rows),'pressure sensors compared',len(result['pressure_controls']))
