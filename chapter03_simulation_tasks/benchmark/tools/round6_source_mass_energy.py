"""Recompute real source geometry/mass and material-input scope, with wedge scaling explicit."""
from pathlib import Path
import math,re,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.physical_validator import validate_initial_phase_mass
from tools.check_reference_physics import inspect as cartesian
from tools.check_wedge_physics import inspect as wedge
OUT=ROOT/'references/review/round6/source-mass-energy';OUT.mkdir(exist_ok=True)
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
def block(text,path):
    for key in path.split('/'):
        m=re.search(r'\b'+re.escape(key)+r'\s*\{',text)
        if not m:raise ValueError('missing_material_block:'+path)
        level=1;i=m.end();start=i
        while level and i<len(text):
            if text[i]=='{':level+=1
            elif text[i]=='}':level-=1
            i+=1
        if level:raise ValueError('invalid_material_braces')
        text=text[start:i-1]
    return text
def value(text,path):
    parent,key=path.rsplit('/',1);text=block(text,parent);m=re.search(r'\b'+re.escape(key)+r'\s+([^;{}]+);',text)
    if not m:raise ValueError('missing_material_entry:'+path)
    v=m[1].strip()
    try:return float(v)
    except ValueError:return v
rows=[]
for tp in sorted((ROOT/'tasks').glob('*/task.yaml')):
    task=load(tp);tid=tp.parent.name;g=load(ROOT/task['reference']['gold_manifest']);row={'task_id':tid,'source_check_completed':False,'scientific_approval':'pending'}
    bp=g.get('candidate_input',{}).get('build_record',{}).get('path')
    if not bp:row['reason']='Original source/EOS not yet fully specified; an author candidate does not replace the experimental source.';rows.append(row);continue
    case=ROOT/g['case_directory'] if g.get('case_directory') else ROOT/'references/runs/20261022-fixed-b10'/tid
    if not case.exists():rows.append(row);continue
    material=(case/'constant/phaseProperties').read_text();material=re.sub(r'/\*.*?\*/|//[^\n]*','',material,flags=re.S)
    if not re.search(r'\bphases\s*\(c4\s+air\)',material):
        row['reason']='Three-phase RDX/TNT/gas source requires native refined initial mesh and independent kinetics calibration; C4 checks not applicable.'
        row['existing_closure_evidence']=proof(ROOT/'references/review/round5/special/B03-static-controls.json');rows.append(row);continue
    dest=OUT/(tid+'-native-source.json')
    result=wedge(case,output_path=dest) if tid in ('A03','B07-1','B07-2') else cartesian(case,output_path=dest)
    contract=load(ROOT/task['private_contract']);constraints=contract.get('initial_phase_mass_constraints',[])
    errors=validate_initial_phase_mass(case,constraints,contract.get('binary_layout')) if constraints else []
    source=result.get('source_resolution',{});paths=['c4/reactants/thermoType/equationOfState','c4/products/thermoType/equationOfState',
        'c4/reactants/equationOfState/K0','c4/reactants/equationOfState/Gamma','c4/reactants/thermodynamics/Cv','c4/products/thermodynamics/Cv',
        'c4/products/equationOfState/A','c4/products/equationOfState/B','c4/products/equationOfState/R1','c4/products/equationOfState/R2','c4/products/equationOfState/omega',
        'c4/reactants/equationOfState/rho0','c4/initiation/E0','c4/initiation/vDet','c4/residualAlpha']
    # residualAlpha is a scalar in c4, supported by the same lexical block reader.
    parameters={p:value(material,p) for p in paths}
    actual_mass=source.get('actual_initial_C4_mass_kg');rho0=parameters['c4/reactants/equationOfState/rho0'];e0=parameters['c4/initiation/E0']
    fv_energy=actual_mass/rho0*e0 if actual_mass is not None else None
    schemes=(case/'system/fvSchemes').read_text()
    common_flux=bool(re.search(r'fluxScheme\s+Kurganov\s*;',schemes) and re.search(r'div\(alphaRhoPhi.c4,lambda.c4\)\s+Riemann\s*;',schemes))
    row.update(source_check_completed=True,source_diagnostics=proof(dest),actual_source=source,material_parameters=parameters,
        applicable_existing_initial_mass_constraints=len(constraints),initial_mass_constraint_errors=errors,
        initial_mass_constraint_status='passed' if constraints and not errors else 'failed' if errors else 'not_defined_for_this_geometry',
        declared_chemical_potential_energy_J=fv_energy,
        chemical_energy_scope='E0/rho0 times actual initialized C4 mass, not measured deposited heat. For wedge cases this is360/angle-scaled finite-volume energy; actual wedge and axial-revolution energies remain separately identifiable in source diagnostics.',
        common_Riemann_Kurganov_activation_path=common_flux,original_material_input=proof(case/'constant/phaseProperties'),
        original_numerics=proof(case/'system/fvSchemes'),
        full_RK_energy_budget_validated=False,acceptance='Source geometry/mass diagnostics only; no fitted pressure or conservation tolerance and no physical-material calibration approval.')
    rows.append(row);dump(OUT/(tid+'.json'),row);print(tid,row['initial_mass_constraint_status'],common_flux,flush=True)
dump(OUT/'index.json',{'tasks':rows,'source_checks_completed':sum(r['source_check_completed'] for r in rows),
    'common_activation_path_task_ids':[r['task_id'] for r in rows if r.get('common_Riemann_Kurganov_activation_path')],
    'objective_mass_constraint_failures':[r['task_id'] for r in rows if r.get('initial_mass_constraint_errors')],
    'full_RK_energy_budget_validated':False,'scientific_approval':'pending'})
