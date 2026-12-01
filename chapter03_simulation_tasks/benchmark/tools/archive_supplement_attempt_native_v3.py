"""Archive a terminal attempt's receipts, logs and sensor histories, not field dumps."""
import argparse, hashlib, json, tarfile
from pathlib import Path

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while chunk:=f.read(1024*1024):h.update(chunk)
    return h.hexdigest()

def archive(package):
    receipt=json.loads((package/'run.json').read_text())
    assert receipt.get('finished_at'), 'Live attempts are not terminal archives'
    output=package.parent/(package.name+'-terminal.tar.gz')
    assert not output.exists(), 'Existing archive refused before any manifest mutation'
    files={package/'run.json'}
    files.update(package.glob('*.log'))
    for name in ['source_initialization.json', 'specification.json', 'queue.json', 'execution_segment.json', 'continuation_preparation.json']:
        if (package/name).exists(): files.add(package/name)
    for name in ['diagnostics', 'run-case/postProcessing', 'checkpoint_validation', 'runtime_cache']:
        if (package/name).exists(): files.update(p for p in (package/name).rglob('*') if p.is_file())
    manifest={'case_id':receipt['case_id'], 'terminal_receipt':receipt,
              'scope':'all package logs/diagnostics and native postProcessing sensor files; no full volume field dumps',
              'files':[{'path':p.relative_to(package).as_posix(), 'sha256':digest(p),
                        'bytes':p.stat().st_size} for p in sorted(files)]}
    manifest_path=package/'terminal_archive_manifest.json'
    manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
    with tarfile.open(output,'w:gz') as tar:
        for p in sorted(files|{manifest_path}):tar.add(p,arcname=p.relative_to(package).as_posix())
    print(json.dumps({'path':str(output),'sha256':digest(output),
                      'bytes':output.stat().st_size,'file_count':len(files)}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True)
    archive(p.parse_args().package.resolve())
