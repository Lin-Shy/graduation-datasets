"""Non-release scientific evidence gate. Human approval is a separate step."""
from .experimental_reference import verify_records

REQUIRED = ('complete_task_matched_run','model_applicability','source_mass_and_support',
            'mesh_and_boundary_sensitivity','time_step_sensitivity','all_required_sensors',
            'thermodynamics_and_conservation','repeatability','reference_identity','threshold_basis')


def assess_scientific_readiness(checks, root):
    blockers=[]
    for key in REQUIRED:
        check=checks.get(key,{})
        if not isinstance(check,dict) or check.get('status')!='passed':
            blockers.append(key+':'+(str(check.get('reason','missing_objective_evidence')) if isinstance(check,dict) else 'invalid_evidence'))
            continue
        errors=verify_records(root,check.get('files'))
        blockers.extend(key+':'+e for e in errors)
    return {'scientific_review_ready':not blockers,
            'objective_evidence_complete':not blockers,
            'status':'scientific_review_ready' if not blockers else 'technical_evidence_incomplete',
            'technical_blockers':blockers,'human_scientific_approval':'pending',
            'scientific_acceptance':'not_determined','human_review_required':True,
            'gold_validated':False,'ready':False,
            'meaning':'Review-ready only means objective evidence is complete; it grants no scientific signoff, contract freezing, or release.'}
