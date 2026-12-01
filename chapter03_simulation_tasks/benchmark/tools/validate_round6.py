"""Current software regression and real controls; no Agent or CFD experiment."""
from pathlib import Path
from datetime import datetime,timezone
import subprocess,sys,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256

def sources():return sorted(p for d in ('evaluator','tools','tests','schemas') for p in (ROOT/d).rglob('*') if p.is_file() and p.suffix in ('.py','.json') and '__pycache__' not in p.parts)
def main():
    archive=ROOT.parents[2]/'graduation-experiment-results/chapter3_end_to_end_evaluation/benchmark_build_v1_20261027_round6'
    out=archive/('validation-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));out.mkdir(parents=True)
    before=[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in sources()];records=[]
    commands=[
        ('unit-tests',[sys.executable,'-m','pytest','tests','-q','--junitxml='+str(out/'unit-tests.xml')],0),
        ('compile',[sys.executable,'-m','compileall','-q','evaluator','tools','tests'],0),
        ('static-audit',[sys.executable,'-m','evaluator.cli','audit','--output',str(out/'static-audit.json')],0),
        ('report',[sys.executable,'-m','evaluator.cli','report'],0),
        ('release-gate',[sys.executable,'-m','evaluator.cli','audit','--require-ready','--output',str(out/'release-gate.json')],2),
        ('isolation-archive',[sys.executable,'tools/verify_isolation_archive.py','--output',str(out/'isolation-verification.json')],0),
        ('r3-rejection-controls',[sys.executable,'tools/check_r3_release_controls.py','--output-directory',str(out/'r3-controls')],0),
        ('R2-rejection-controls',[sys.executable,'tools/check_round5_R2_controls.py','--output-directory',str(out/'R2-controls')],0),
        ('real-native-controls',[sys.executable,'tools/check_round4_real_controls.py','--output-directory',str(out/'real-native-controls')],0),
        ('linux-real-components',[sys.executable,'tools/rerun_round3_component_controls.py'],0),
        ('immutable-integrity',[sys.executable,'tools/round6_integrity.py','--output',str(out/'original-integrity.json')],0),
        ('round6-evidence-controls',[sys.executable,'tools/check_round6_evidence.py'],0),
        ('construction-acceptance',[sys.executable,'tools/acceptance.py','--output-directory',str(out/'acceptance')],0)]
    for name,argv,expected in commands:
        start=datetime.now(timezone.utc).isoformat()
        try:r=subprocess.run(argv,cwd=ROOT,capture_output=True,timeout=900);code=r.returncode;stdout=r.stdout;stderr=r.stderr
        except subprocess.TimeoutExpired as e:code=124;stdout=e.stdout or b'';stderr=(e.stderr or b'')+b'\nVerification900second timeout.'
        for label,data in (('stdout',stdout),('stderr',stderr)):(out/(name+'.'+label+'.log')).write_bytes(data)
        records.append({'name':name,'argv':argv,'started_utc':start,'finished_utc':datetime.now(timezone.utc).isoformat(),'exit_code':code,'expected_exit_code':expected,'passed':code==expected,
            'stdout_sha256':sha256(out/(name+'.stdout.log')),'stderr_sha256':sha256(out/(name+'.stderr.log'))})
        print(name,code,'expected',expected,flush=True)
    root=ET.parse(out/'unit-tests.xml').getroot();suites=[root] if root.tag=='testsuite' else list(root.iter('testsuite'))
    junit={k:sum(int(s.get(k,0)) for s in suites) for k in ('tests','failures','errors','skipped')}
    after=[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in sources()]
    result={'commands':records,'junit':junit,'passed':all(r['passed'] for r in records) and before==after,
        'software_sources_before':before,'software_sources_after':after,'sources_unchanged_during_verification':before==after,
        'output_directory':str(out),'meaning':'Software regression only. Release exit2 and experimental rejection controls must remain refusals; no scientific approval.'}
    dump(out/'software-verification.json',result);dump(archive/'software-verification.json',result)
    dump(ROOT/'docs/validation/round6-software-verification.json',result)
    print(junit,flush=True);return 0 if result['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
