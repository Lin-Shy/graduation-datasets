from .case_validator import assertions_valid
from .task_loader import safe_path
from .foam_mesh import read_mesh,centre_signature


def validate_mesh(case,contract,evidence,evidence_root):
    errors=[]
    for name in ('points','faces','owner','neighbour','boundary'):
        if not safe_path(case,'constant/polyMesh/'+name).is_file():errors.append('missing_mesh:'+name)
    checks=[r for r in evidence.get('commands',[]) if r.get('argv',[None])[0]=='checkMesh']
    if not checks:return errors+['missing_checkMesh_receipt']
    row=checks[-1]
    text=safe_path(evidence_root,row['log']).read_text(encoding='utf8',errors='replace')
    if row.get('exit_code')!=0 or 'Mesh OK.' not in text or 'Failed' in text:errors.append('mesh_quality_failed')
    errors+=assertions_valid(contract['geometry_assertions'],evidence.get('dictionary_entries',{}))
    expected=contract.get('mesh_geometry')
    if expected:
        try:
            mesh=read_mesh(safe_path(case,'constant/polyMesh'),contract.get('binary_layout',{}))
            if mesh['cell_count']!=expected['cell_count'] or centre_signature(mesh['cell_centres_m'])!=expected['centre_signature_sha256']:
                errors.append('actual_mesh_geometry_mismatch')
        except (ValueError,OSError,KeyError) as e:errors.append('actual_mesh_geometry:'+str(e))
    return errors
