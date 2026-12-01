"""Archive current regression, real controls, audit and expected release refusal."""
from pathlib import Path
from datetime import datetime,timezone
import subprocess
import sys
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256


def main():
    archive=ROOT.parents[2]/'graduation-experiment-results/chapter3_end_to_end_evaluation/benchmark_build_v1_20261023_round4'
    out=archive/('validation-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    out.mkdir(parents=True,exist_ok=False)
    software=[p for d in ('evaluator','tools','tests','schemas') for p in (ROOT/d).rglob('*')
              if p.is_file() and p.suffix in ('.py','.json') and '__pycache__' not in p.parts]
    before=[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in sorted(software)]
    records=[]
    commands=[
       ('unit-tests',[sys.executable,'-m','pytest','tests','-q','--junitxml='+str(out/'unit-tests.xml')],0),
       ('compile',[sys.executable,'-m','compileall','-q','evaluator','tools','tests'],0),
       ('static-audit',[sys.executable,'-m','evaluator.cli','audit','--output',str(out/'static-audit.json')],0),
       ('report',[sys.executable,'-m','evaluator.cli','report'],0),
       ('release-gate',[sys.executable,'-m','evaluator.cli','audit','--require-ready','--output',str(out/'release-gate.json')],2),
       ('isolation-archive',[sys.executable,'tools/verify_isolation_archive.py'],0),
       ('r3-rejection-controls',[sys.executable,'tools/check_r3_release_controls.py','--output-directory',str(out/'r3-controls')],0),
       ('round4-real-controls',[sys.executable,'tools/check_round4_real_controls.py'],0),
       ('linux-real-components',[sys.executable,'tools/rerun_round3_component_controls.py'],0),
       ('construction-acceptance',[sys.executable,'tools/acceptance.py','--output-directory',str(out/'acceptance')],0),
    ]
    for name,argv,expected in commands:
        start=datetime.now(timezone.utc).isoformat()
        try:
            result=subprocess.run(argv,cwd=ROOT,capture_output=True,timeout=600)
            code=result.returncode;stdout=result.stdout;stderr=result.stderr
        except subprocess.TimeoutExpired as error:
            code=124;stdout=error.stdout or b'';stderr=(error.stderr or b'')+b'\nValidation exceeded600 seconds.'
        for label,data in (('stdout',stdout),('stderr',stderr)):(out/(name+'.'+label+'.log')).write_bytes(data)
        records.append({'name':name,'argv':argv,'started_utc':start,'finished_utc':datetime.now(timezone.utc).isoformat(),
                        'exit_code':code,'expected_exit_code':expected,'passed':code==expected,
                        'stdout_sha256':sha256(out/(name+'.stdout.log')),'stderr_sha256':sha256(out/(name+'.stderr.log'))})
        print(name,code,'expected',expected,flush=True)
    root=ET.parse(out/'unit-tests.xml').getroot()
    suites=[root] if root.tag=='testsuite' else list(root.iter('testsuite'))
    junit={key:sum(int(s.get(key,0)) for s in suites) for key in ('tests','failures','errors','skipped')}
    after=[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in sorted(software)]
    result={'commands':records,'junit':junit,'passed':all(r['passed'] for r in records) and before==after,
            'software_sources_before':before,'software_sources_after':after,
            'sources_unchanged_during_verification':before==after,'output_directory':str(out),
            'meaning':'Expected exit2 is verified release refusal; software controls grant no scientific approval.'}
    dump(out/'software-verification.json',result);dump(archive/'software-verification.json',result)
    print(junit,flush=True)
    return 0 if result['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
