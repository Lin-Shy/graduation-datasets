"""Construction acceptance, distinct from official release readiness.

Usage: python tools/acceptance.py --output-directory <experiment-archive>
Does not run a solver or an Agent. Tests are run separately with pytest.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,load,tasks,sha256
from evaluator.split_audit import audit_splits
from evaluator.source_audit import audit_sources
from evaluator.scoring import reference_gate


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output-directory',required=True,type=Path)
    args=parser.parse_args();out=args.output_directory.resolve();out.mkdir(parents=True,exist_ok=True)
    items=tasks();split=audit_splits();sources=audit_sources()
    commands=[]
    def invoke(args):
        argv=[sys.executable,'-m','evaluator.cli',*args]
        result=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,encoding='utf8')
        commands.append({'argv':argv,'exit_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
        return result.returncode
    audit=invoke(['audit','--output',str(out/'static-audit.json')])
    release=invoke(['audit','--require-ready','--output',str(out/'release-gate.json')])
    score=invoke(['score','--task','A03','--case',str(out/'absent-agent-case'),'--evidence',str(out/'absent-agent-evidence'),'--output',str(out/'not-ready-score.json')])
    result=load(out/'not-ready-score.json')
    ready=sum(not reference_gate(t,ROOT) for t in items)
    evidence={
        'accepted_construction':bool(split['passed'] and sources['passed'] and audit==0 and release==2 and score==2 and result['evaluability']=='not_evaluable' and result['strict_pass'] is None),
        'official_release_ready':ready==30,'planned':30,'registered':len(items),'ready':ready,
        'validated_gold':sum(t['reference']['gold_status']=='reference_validated' for t in items),
        'warning':'Construction acceptance does not mean any task is ready or any Agent passed.',
        'commands':commands}
    dump(out/'construction-acceptance.json',evidence)
    inventory=[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p),'size_bytes':p.stat().st_size}
               for p in sorted(ROOT.rglob('*')) if p.is_file() and not any(part in {'__pycache__','.pytest_cache'} for part in p.parts)]
    dump(out/'benchmark-file-manifest.json',{'files':inventory,'file_count':len(inventory),'bytes':sum(p['size_bytes'] for p in inventory)})
    print({k:v for k,v in evidence.items() if k!='commands'})
    return 0 if evidence['accepted_construction'] else 2


if __name__=='__main__':raise SystemExit(main())
