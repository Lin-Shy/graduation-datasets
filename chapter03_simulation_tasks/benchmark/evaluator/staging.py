from __future__ import annotations
import hashlib
import shutil
from pathlib import Path
from .task_loader import ROOT,load,dump,safe_path,sha256
from .scoring import reference_gate,verify_files


def detect_private_inputs(directory,root=ROOT,approved_public_hashes=()):
    private={sha256(p) for p in (root/'references').rglob('*') if p.is_file()}
    never_public=set()
    for folder in ('contracts','gold','experiments'):
        never_public.update(sha256(p) for p in (root/'references'/folder).rglob('*') if p.is_file())
    for p in (root/'references/runs').rglob('*'):
        if not p.is_file():continue
        # Numerical time fields, raw pressure, solver logs and evaluator receipts
        # cannot be authorised merely by listing their hash as a public asset.
        numerical_time=False
        for part in p.relative_to(root/'references/runs').parts[:-1]:
            try:numerical_time=numerical_time or float(part)>0
            except ValueError:pass
        if numerical_time or p.suffix in {'.csv','.json','.log'} or p.name.startswith('log.'):
            never_public.add(sha256(p))
    for path in (root/'references/gold').glob('*/reference.yaml'):
        private.update(f['sha256'] for f in load(path).get('files',[]))
    for manifest in (root/'references/experiments').glob('*/download_manifest.json'):
        private.update(f['sha256'] for f in load(manifest))
    private-=set(approved_public_hashes)-never_public
    return [p.relative_to(directory).as_posix() for p in Path(directory).rglob('*') if p.is_file() and sha256(p) in private]


def stage(t,destination,root=ROOT):
    errors=reference_gate(t,root)
    if errors:raise ValueError('task_not_stageable:'+','.join(errors))
    destination=Path(destination).resolve()
    if destination.exists():raise ValueError('destination_already_exists')
    if destination.is_relative_to(root.resolve()):raise ValueError('work_directory_must_be_outside_benchmark')
    assets=t['agent_input']['allowed_geometry_assets']+t['agent_input'].get('public_materials',[])
    approved_public_hashes={a['sha256'] for a in assets}
    for asset in assets:
        if safe_path(root,asset['path']).is_relative_to((root/'references').resolve()):raise ValueError('private_asset_as_input')
        if sha256(safe_path(root,asset['path']))!=asset['sha256']:raise ValueError('input_asset_hash')
    if t['level']=='basic':
        parent=load(safe_path(root,t['agent_input']['initial_case_manifest']))
        if parent.get('runnable_verified') is not True or parent.get('physical_semantics_verified') is not True:raise ValueError('parent_not_validated')
        errors=verify_files(root,parent['files'])
        if errors:raise ValueError(','.join(errors))
        source=safe_path(root,parent['snapshot'])
        if not source.is_relative_to((root/'public/parent_cases').resolve()):
            raise ValueError('parent_requires_separate_public_initial_case')
        expected={safe_path(root,r['path']).relative_to(source).as_posix() for r in parent['files']}
        actual={p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file()}
        if actual!=expected:raise ValueError('public_parent_manifest_incomplete')
        for p in source.rglob('*'):
            safe_path(source,p.relative_to(source))
            if p.is_file() and p.stat().st_nlink!=1:raise ValueError('public_parent_hardlink_forbidden')
        shutil.copytree(source,destination/'case')
        approved_public_hashes.update(r['sha256'] for r in parent['files'])
    else:(destination/'case').mkdir(parents=True)
    for asset in assets:
        target=safe_path(destination/'materials',asset['name'])
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(safe_path(root,asset['path']),target)
    public={'id':t['id'],'version':t['version'],'level':t['level'],'split':t['split'],
            **{key:t['agent_input'][key] for key in ('instruction_zh','target_conditions','permitted_reference_policy','required_deliverables')}}
    dump(destination/'request.json',public)
    leaked=detect_private_inputs(destination,root,approved_public_hashes)
    if leaked:raise ValueError('private_input_detected:'+','.join(leaked))
    manifest=[{'path':p.relative_to(destination).as_posix(),'sha256':sha256(p)} for p in sorted(destination.rglob('*')) if p.is_file()]
    # Operator stores this return value outside the agent workspace.
    digest=hashlib.sha256(__import__('json').dumps(manifest,sort_keys=True).encode()).hexdigest()
    return {'task_id':t['id'],'initial_input_sha256':digest,'files':manifest,'advanced_case_empty':t['level']=='advanced' and not list((destination/'case').iterdir())}
