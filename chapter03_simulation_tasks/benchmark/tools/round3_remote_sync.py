"""Capture live read-only state and fetch only runs absent or changed locally.

This never starts/restarts a solver. Existing exporter preserves incomplete runs
as progress only and validates materialised archives before local extraction.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import json
import shlex
import subprocess
import sys
import shutil

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluator.task_loader import dump, sha256

BASE = '/home/agent/principia/benchmark-build'

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='yan_yun_agent')
    parser.add_argument('--sync', action='store_true')
    args = parser.parse_args()
    out = ROOT / 'references/review/round3-numerical'
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    for name in ('sync-manifest.json', 'remote-progress.json', 'remote-inventory.json'):
        existing = out/name
        if existing.exists():
            shutil.copyfile(existing, out/(existing.stem+'-'+stamp+existing.suffix))
    cmd = ['ssh', '-o', 'BatchMode=yes', args.host,
           '/data/miniconda3/bin/python3', BASE + '/inspect_reference_progress.py']
    p = subprocess.run(cmd, capture_output=True)
    (out / 'remote-progress.stdout.log').write_bytes(p.stdout)
    (out / 'remote-progress.stderr.log').write_bytes(p.stderr)
    p.check_returncode()
    subprocess.run(['scp', '-q', args.host + ':' + BASE + '/continuation-progress.json',
                    str(out / 'remote-progress.json')], check=True)
    script = '''from pathlib import Path
import hashlib,json,subprocess
b=Path('/home/agent/principia/benchmark-build')
rows=[]
for p in sorted(b.glob('continuation-20261022-*/*-run.json')):
 r=json.loads(p.read_text());rows.append({'group':p.parent.name.removeprefix('continuation-'),'case':p.name.removesuffix('-run.json'),'run':r,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
print(json.dumps({'runs':rows,'uname':subprocess.check_output(['uname','-a'],text=True),'blast_git':subprocess.check_output(['git','-C','/data/OpenFOAM/blastfoam','rev-parse','HEAD'],text=True),'foam_git':subprocess.check_output(['git','-C','/data/OpenFOAM/OpenFOAM-9','rev-parse','HEAD'],text=True)}))'''
    p = subprocess.run(['ssh', '-o', 'BatchMode=yes', args.host,
                        shlex.join(['/data/miniconda3/bin/python3', '-c', script])],
                       capture_output=True)
    (out / 'inventory.stderr.log').write_bytes(p.stderr)
    p.check_returncode()
    inventory = json.loads(p.stdout)
    dump(out / 'remote-inventory.json', inventory)
    changed = set()
    for row in inventory['runs']:
        local = ROOT / 'references/runs' / row['group'] / (row['case'] + '-run.json')
        row['local_receipt_before_sha256'] = sha256(local) if local.exists() else None
        row['sync_needed'] = bool(row['run'].get('completed_utc')) and row['sha256'] != row['local_receipt_before_sha256']
        if row['sync_needed']:
            changed.add(row['group'])
    results = []
    if args.sync:
        for group in sorted(changed):
            cmd = [sys.executable, str(ROOT / 'tools/sync_reference_runs.py'), '--host', args.host, '--group', group]
            with (out / (group + '-sync.stdout.log')).open('wb') as stdout, (out / (group + '-sync.stderr.log')).open('wb') as stderr:
                p = subprocess.run(cmd, stdout=stdout, stderr=stderr)
            results.append({'group': group, 'command': cmd, 'exit_code': p.returncode})
    dump(out / 'sync-manifest.json', {'captured_utc': datetime.now(timezone.utc).isoformat(),
        'new_solver_computations': 0, 'changed_groups': sorted(changed), 'sync_results': results,
        'remote_runs': [{k:v for k,v in r.items() if k != 'run'} for r in inventory['runs']],
        'files': [{'path': p.relative_to(ROOT).as_posix(), 'sha256': sha256(p)}
                  for p in sorted(out.glob('*.log'))]})
    print(json.dumps({'changed_groups': sorted(changed), 'results': results}, indent=2))
    if any(r['exit_code'] for r in results):
        raise SystemExit(1)

if __name__ == '__main__':
    main()
