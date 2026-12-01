"""Exercise the proposed P-temperature policy on actual native control fields."""
from pathlib import Path
import copy,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.temperature_applicability import validate_temperature_rules
from tools.audit_reference_runs import LAYOUT
out=ROOT/'references/review/round6';proposal=load(out/'temperature/B02-1-policy-proposal.json')
contract={'binary_layout':LAYOUT,'temperature_checks':proposal['temperature_checks']};results=[]
for group,name,expected in [('20261027-thermo-r6','B02-1-early-native',False),('20261027-thermo-r6','B02-1-early-noEnergyReset',False),
    ('20261027-transport-r6','B02-1-early-upwindDiagnostic',True)]:
    case=ROOT/'references/runs'/group/name;errors=validate_temperature_rules(case,contract)
    results.append({'case':case.relative_to(ROOT).as_posix(),'expected_sampled_constraints_pass':expected,'errors':errors,'check_passed':(not errors)==expected,
        'scope':'Saved five-step temperature constraints; no full scientific-validity or new-Gold claim.'})
bad=copy.deepcopy(contract);bad['temperature_checks'][0]['model_binding']['sha256']='0'*64
errors=validate_temperature_rules(ROOT/'references/runs/20261027-thermo-r6/B02-1-early-native',bad)
results.append({'control':'model_binding_changed','errors':errors,'check_passed':any('binding_hash' in e for e in errors)})
dump(out/'temperature-policy-controls.json',{'passed':all(r['check_passed'] for r in results),'results':results,'original_contracts_modified':False,
    'proposal':{'path':(out/'temperature/B02-1-policy-proposal.json').relative_to(ROOT).as_posix(),'sha256':sha256(out/'temperature/B02-1-policy-proposal.json')},
    'scientific_approval':'pending'})
print('native-field temperature policy controls',sum(r['check_passed'] for r in results),'/',len(results))
