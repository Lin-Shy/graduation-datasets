"""Record complete current tests and release checks without a solver run."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluator.task_loader import dump, sha256
from tools.digitize_experiment import WORKBENCH


def main():
    archive = ROOT.parents[2]/'graduation-experiment-results/chapter3_end_to_end_evaluation/benchmark_build_v1_20261022_round3'
    out = archive/('validation-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    out.mkdir(parents=True, exist_ok=False)
    js = out/'workbench.js'
    js.write_text(re.search(r'<script>(.*)</script>', WORKBENCH, re.S).group(1), encoding='utf8')
    records = []
    commands = [
        ('unit-tests', [sys.executable, '-m', 'pytest', 'tests', '-q', '--junitxml='+str(out/'unit-tests.xml')], 0),
        ('compile', [sys.executable, '-m', 'compileall', '-q', 'evaluator', 'tools', 'tests'], 0),
        ('workbench-javascript-syntax', ['node', '--check', str(js)], 0),
        ('static-audit', [sys.executable, '-m', 'evaluator.cli', 'audit', '--output', str(out/'static-audit.json')], 0),
        ('report', [sys.executable, '-m', 'evaluator.cli', 'report'], 0),
        ('release-gate', [sys.executable, '-m', 'evaluator.cli', 'audit', '--require-ready', '--output', str(out/'release-gate.json')], 2),
        ('isolation-archive', [sys.executable, 'tools/verify_isolation_archive.py'], 0),
        ('r3-real-data-gate', [sys.executable, 'tools/check_r3_release_controls.py'], 0),
        ('construction-acceptance', [sys.executable, 'tools/acceptance.py', '--output-directory', str(out)], 0),
    ]
    code_files = [p for directory in ('evaluator', 'tools', 'tests', 'schemas') for p in (ROOT/directory).rglob('*')
                  if p.is_file() and '__pycache__' not in p.parts and p.suffix in ('.py', '.json')]
    initial = [{'path': p.relative_to(ROOT).as_posix(), 'sha256': sha256(p)} for p in sorted(code_files)]
    for name, argv, expected in commands:
        start = datetime.now(timezone.utc).isoformat()
        try:
            result = subprocess.run(argv, cwd=ROOT, capture_output=True, timeout=600)
            exit_code = result.returncode
            stdout, stderr = result.stdout, result.stderr
        except subprocess.TimeoutExpired as error:
            exit_code = 124
            stdout, stderr = error.stdout or b'', (error.stderr or b'')+b'\nValidation command timed out at 600 seconds.'
        for suffix, data in [('stdout', stdout), ('stderr', stderr)]:
            (out/(name+'.'+suffix+'.log')).write_bytes(data)
        row = {'name': name, 'argv': argv, 'started_utc': start, 'finished_utc': datetime.now(timezone.utc).isoformat(),
               'exit_code': exit_code, 'expected_exit_code': expected, 'passed': exit_code==expected,
               'stdout': str(out/(name+'.stdout.log')), 'stdout_sha256': sha256(out/(name+'.stdout.log')),
               'stderr': str(out/(name+'.stderr.log')), 'stderr_sha256': sha256(out/(name+'.stderr.log'))}
        records.append(row)
        print(name, exit_code, 'expected', expected, flush=True)
    junit = ET.parse(out/'unit-tests.xml').getroot()
    suites = [junit] if junit.tag=='testsuite' else list(junit.iter('testsuite'))
    counts = {key: sum(int(s.get(key, 0)) for s in suites) for key in ('tests', 'failures', 'errors', 'skipped')}
    after = [{'path': p.relative_to(ROOT).as_posix(), 'sha256': sha256(p)} for p in sorted(code_files)]
    report = {'commands': records, 'passed': all(r['passed'] for r in records), 'junit': counts,
              'software_sources_before': initial, 'software_sources_after': after,
              'sources_unchanged_during_verification': initial==after,
              'output_directory': str(out), 'browser_interaction': 'not_performed_no_connected_browser',
              'meaning': 'Expected release rejection is an observed result. Software acceptance does not approve Gold or any human review.'}
    dump(out/'software-verification.json', report)
    dump(archive/'software-verification.json', report)
    return 0 if report['passed'] and initial==after else 1


if __name__=='__main__':
    raise SystemExit(main())
