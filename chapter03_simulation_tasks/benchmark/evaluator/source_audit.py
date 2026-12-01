from .task_loader import ROOT,load,safe_path,sha256,tasks


def audit_sources(root=ROOT):
    errors=[];unverified=[]
    registry=load(root/'sources/registry.yaml')
    ids=[s['source_id'] for s in registry['sources']]
    if len(ids)!=len(set(ids)):errors.append('duplicate_source_id')
    for t in tasks(root):
        for source in t['source_refs']:
            if source not in ids:errors.append('unregistered_task_source:'+source)
    for s in registry['sources']:
        for key in ('title','url','source_kind','license','can_redistribute','verification_status','available_form','limitations','task_ids'):
            if key not in s:errors.append(s['source_id']+':missing:'+key)
        if s.get('verification_status')=='unverified':unverified.append(s['source_id'])
        for f in s.get('retrieved_files',[]):
            try:
                path=safe_path(root,f['path'])
                if not path.is_file() or sha256(path)!=f['sha256'] or path.stat().st_size!=f['size_bytes']:errors.append('source_hash:'+f['path'])
            except ValueError as e:errors.append(str(e))
    return {'passed':not errors,'errors':errors,'unverified_sources':unverified,'registered':len(ids)}
