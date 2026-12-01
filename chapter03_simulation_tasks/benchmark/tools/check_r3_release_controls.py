"""Exercise formal-scoring rejection on the actual digitized paper curves.

The empty prediction is intentional: applicability must fail before a Gold or
Agent curve is consulted. No experimental condition mapping or approval is
invented here. Outputs are release-gate controls, not scientific error results.
"""
from pathlib import Path
from datetime import datetime,timezone
import csv
import json
import subprocess
import sys
import argparse

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.experimental_reference import load_series


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output-directory',type=Path,default=ROOT/'docs/validation/round3_r3_release_controls')
    output=parser.parse_args().output_directory.resolve()
    output.mkdir(parents=True,exist_ok=True)
    folders=sorted(p.parent for p in (ROOT/'references/experiments/round3-digitization').glob('*/digitized_curve.csv'))
    results=[]
    for folder in folders:
        csv_path=folder/'digitized_curve.csv'
        with csv_path.open(encoding='utf8',newline='') as handle:sensor=next(csv.DictReader(handle))['sensor_id']
        quality=load(folder/'digitization_quality.json')
        provenance=[{'path':(folder/name).relative_to(ROOT).as_posix(),'sha256':sha256(folder/name),'role':role}
            for name,role in (('source_panel.png','source_image'),('calibration.json','calibration'),
                              ('pixel_points.csv','picked_points'),('digitized_curve.csv','digitized_csv'))]
        reference={'data_tier':'R3','path':csv_path.relative_to(ROOT).as_posix(),'sensor_id':sensor,
            'time_unit':'s','pressure_unit':'Pa','digitization':{**quality,'provenance':provenance},
            'control_scope':'No verified Gold condition mapping. This is a real-source rejection control only.'}
        work=output/folder.name;work.mkdir(exist_ok=True)
        dump(work/'reference.json',reference);dump(work/'prediction.json',{})
        series=load_series(ROOT,reference)
        dump(work/'contract.json',{'window_s':[series['time_s'][0],series['time_s'][-1]],'metrics':['peak']})
        cmd=[sys.executable,'-m','evaluator.experimental_reference','--root',str(ROOT),'--reference',str(work/'reference.json'),
             '--prediction',str(work/'prediction.json'),'--contract',str(work/'contract.json'),
             '--comparison-kind','gold_vs_experiment','--output',str(work/'result.json')]
        proc=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=30)
        (work/'stdout.log').write_text(proc.stdout,encoding='utf8');(work/'stderr.log').write_text(proc.stderr,encoding='utf8')
        result=load(work/'result.json')
        passed=proc.returncode==2 and result.get('status')=='not_evaluable' and not result.get('formal_scoring_eligible') and result.get('metrics')=={} and 'digitization_human_review_required' in result.get('reasons',[]) and 'unverified_physical_match' in result.get('reasons',[]) and not any('digitized_payload:' in error for error in result.get('reasons',[]))
        results.append({'source_directory':folder.relative_to(ROOT).as_posix(),'sensor_id':sensor,'csv_samples':len(series['time_s']),
            'command':cmd,'exit_code':proc.returncode,'passed':passed,'result':result,
            'source_files':provenance,
            'control_files_root':str(output),
            'control_files':[{'path':p.relative_to(output).as_posix(),'sha256':sha256(p)} for p in sorted(work.glob('*')) if p.is_file()]})
    report={'kind':'actual_published_R3_formal_scoring_rejection_controls','generated_utc':datetime.now(timezone.utc).isoformat(),
        'passed':bool(results) and all(row['passed'] for row in results),'results':results,
        'limitation':'No Agent runs, no Gold/experiment numerical scores, no condition matching or human approvals are asserted.'}
    dump(output/'report.json',report)
    print(json.dumps({'passed':report['passed'],'controls':len(results),'output':str(output)},indent=2))
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
