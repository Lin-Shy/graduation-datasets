"""Independent consistency checks on actual Round6 evidence, not an Agent run."""
from pathlib import Path
import csv,math,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.scientific_readiness import assess_scientific_readiness
from evaluator.experimental_reference import verify_records
OUT=ROOT/'references/review/round6';checks={}
def record(name,value):checks[name]=bool(value)
g=load(OUT/'gold-recount.json');summary=load(OUT/'delivery-summary.json');m=load(OUT/'C4-mechanism.json');thermal=load(OUT/'C4-thermal-controls.json')
record('gold_recount_all30',g['total']==30 and g['candidate_gold_count']==22 and all(not r['errors'] for r in g['rows']))
b=next(r for r in g['rows'] if r['task_id']=='B07-2');record('original_B07_5ms_all9',b['target_time_s']==.005 and len(b['sensors'])==9 and all(r['window_s'][0]==0 and r['window_s'][1]>=.005 for r in b['sensors']))
record('no_diagnostic_promoted',summary['new_original_gold_this_round']==[] and summary['counts']['gold_generated']==g['candidate_gold_count'])
record('observation_preserves_every_common_native_output',all(not thermal[k]['changed_common_files'] for k in ('early_observation_equivalence','full_observation_equivalence_to_original')) and not m['observation_equivalence']['changed_common_files'])
cell=m['native_clamp_cell'];faces=m['actual_face_rows_at_first_failure'];actual=math.fsum((1 if r['owner']==3347 else -1)*r['lambda_mass_flux_kg_s'] for r in faces)/cell['cell_volume_m3']
record('six_native_faces_close_activation_divergence',len(faces)==6 and math.isclose(actual,m['logged_native_divergence'],rel_tol=1e-13))
stage=next(r for r in m['actual_activation_stages_at_first_failure'] if r['stage']=='after_advection')
predicted=(float(stage['lambda_enter'])*float(stage['prevIterAlphaRho'])-float(stage['dt_s'])*float(stage['div_alphaRhoPhi_lambda']))/float(stage['alphaRho'])
record('recorded_native_advection_equation',math.isclose(predicted,float(stage['lambda']),rel_tol=1e-13) and float(stage['lambda'])>1 and float(stage['ddtLambda_before_advection'])==0)
record('meaningful_negative_mixture_temperature',cell['C4_mass_fraction']>.99 and cell['T_root_K']<0 and cell['T_after_K']==0 and cell['he_after_J_kg']>cell['he_before_J_kg'])
record('full_original_pressure_window_compared',len(thermal['pressure_controls'])==3 and all(r['original_native_observed']['samples']>1500 for r in thermal['pressure_controls']))
for ref in m['files']:
    if sha256(ROOT/ref['path'])!=ref['sha256']:raise ValueError('mechanism_proof_changed:'+ref['path'])
surface=load(OUT/'surface-mapping-result.json');record('native_25_surface_maps',surface['passed'] and surface['A05_native_sensor_count']==25)
record('native_temperature_policy_controls',load(OUT/'temperature-policy-controls.json')['passed'])
packets=sorted((OUT/'tasks').glob('*.json'));ready=[];hash_errors=[]
for path in packets:
    p=load(path);a=assess_scientific_readiness(p['objective_checks'],ROOT);ready.append(a['scientific_review_ready'])
    if a!=p['objective_evidence_assessment']:hash_errors.append(p['task_id']+':readiness_changed')
    for key,r in p['objective_checks'].items():
        if r['status']=='passed':hash_errors.extend(p['task_id']+':'+key+':'+e for e in verify_records(ROOT,r['files']))
    hash_errors.extend(p['task_id']+':support:'+e for e in verify_records(ROOT,p['supporting_evidence']))
record('all30_objective_readiness_recomputed',len(packets)==30 and sum(ready)==summary['counts']['scientific_review_ready'])
record('all_passed_and_support_evidence_hashes_valid',not hash_errors)
record('20Basic10AdvancedDev6Test24_families',load(OUT/'split-audit.json')['passed'])
result={'passed':all(checks.values()),'checks':checks,'hash_errors':hash_errors,'human_approval':'pending','scope':'Authenticity and consistency of observed diagnostics; not scientific model acceptance.'}
dump(OUT/'evidence-consistency.json',result);print('Round6 evidence controls',sum(checks.values()),'/',len(checks),'errors',hash_errors)
raise SystemExit(0 if result['passed'] else 1)
