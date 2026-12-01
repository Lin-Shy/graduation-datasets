"""Archive the reviewable delivery, current code, raw run exports and hashes."""
from pathlib import Path
from datetime import datetime,timezone
import shutil
import subprocess
import sys
import tarfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256


def main():
    archive=ROOT.parents[2]/'graduation-experiment-results/chapter3_end_to_end_evaluation/benchmark_build_v1_20261023_round4'
    verification=load(archive/'software-verification.json')
    if verification['passed'] is not True:
        raise SystemExit('current_software_verification_failed_delivery_not_finalized')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out=archive/('delivery-'+stamp);out.mkdir(parents=True,exist_ok=False)
    previous=ROOT.parents[2]/'graduation-experiment-results/chapter3_end_to_end_evaluation/benchmark_build_v1_20261022_round3/final/benchmark-file-manifest.json'
    old=load(previous)['files'];changes=[];frozen_changes=[];removed=[]
    for row in old:
        path=ROOT/row['path']
        if not path.is_file():removed.append(row['path']);continue
        digest=sha256(path)
        if digest!=row['sha256']:
            changes.append({'path':row['path'],'old_sha256':row['sha256'],'new_sha256':digest})
            if row['path'].startswith(('references/construction/','references/experiments/','sources/','public/','parent_cases/')):
                frozen_changes.append(row['path'])
    if frozen_changes or removed:
        dump(out/'integrity-failure.json',{'frozen_changes':frozen_changes,'removed_original_files':removed})
        raise SystemExit('original_source_or_input_changed_or_file_removed')
    dump(out/'changes-from-round3.json',{'baseline':str(previous),'baseline_sha256':sha256(previous),
         'changed_existing_files':changes,'original_source_and_initial_inputs_changed':frozen_changes,
         'removed_original_files':removed,'new_original_task_physics':False,'source_tier_changes':False})
    for source,destination in ((ROOT/'references/review/round4',out/'review'),
                                (ROOT/'references/review/round4-contracts',out/'contracts-review'),
                                (ROOT/'sources/round4',out/'source-acquisition')):
        shutil.copytree(source,destination,ignore=shutil.ignore_patterns('native-source'))
    # Keep long native source paths inside a tar member instead of creating a
    # second deeply nested Windows directory tree (MAX_PATH can be 260).
    with tarfile.open(out/'native-source.tar.gz','w:gz') as tar:
        tar.add(ROOT/'references/review/round4/native-source',arcname='native-source')
    # Historical Gold filenames contain64-character identities. Store these
    # paths as tar members as well, preserving history without MAX_PATH issues.
    with tarfile.open(out/'current-task-manifests.tar.gz','w:gz') as tar:
        for directory in ('tasks','references/contracts','references/gold'):
            for path in sorted((ROOT/directory).rglob('*')):
                if path.is_file() and path.suffix in ('.json','.yaml'):
                    tar.add(path,arcname=path.relative_to(ROOT).as_posix(),recursive=False)
    for name in ('delivery_report.md','construction_progress.md','construction_progress.json','outstanding_issues.md',
                 'gold_scientific_validation.md','experimental_data_digitization_report.md','metrics_spec.md',
                 'human_review_decisions.md','scientific_review_readiness.md','source_verification.md',
                 'benchmark_status.json','benchmark_status.md','runtime_isolation.md',
                 'candidate_component_checks.json','real-component-controls.json'):
        target=out/'docs'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'docs'/name,target)
    linux=sorted((ROOT/'docs/validation').glob('round3-component-controls-20261023*/controls.json'))[-1].parent
    shutil.copytree(linux,out/'linux-component-controls')
    shutil.copytree(ROOT/'docs/validation/round4-real-controls',out/'round4-real-controls')
    for group in ('20261022-a10-finer-v2','20261022-b07-round3-1','20261022-b07-round3-2'):
        folder=ROOT/'references/runs'/group
        for path in folder.glob('*'):
            if path.is_file() and path.suffix in ('.json','.csv','.gz'):
                target=out/'runs'/group/path.name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
    source_files=[p for directory in ('evaluator','tools','tests','schemas','splits') for p in (ROOT/directory).rglob('*')
                  if p.is_file() and '__pycache__' not in p.parts and p.suffix in ('.py','.json','.txt')]
    source_files += [ROOT/'README.md',ROOT/'benchmark.yaml',ROOT/'requirements-test.txt']
    package=out/'current-source-snapshot.tar.gz'
    with tarfile.open(package,'w:gz') as tar:
        for path in sorted(source_files):tar.add(path,arcname=path.relative_to(ROOT).as_posix(),recursive=False)
    dump(out/'current-source-manifest.json',{'files':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in sorted(source_files)],
         'package_sha256':sha256(package)})
    status=subprocess.run(['git','status','--short'],cwd=ROOT,capture_output=True)
    (out/'git-status-final.log').write_bytes(status.stdout)
    finalaudit=subprocess.run([sys.executable,'-m','evaluator.cli','audit','--require-ready','--output',str(out/'final-release-gate.json')],cwd=ROOT,capture_output=True)
    (out/'final-release-gate.stdout.log').write_bytes(finalaudit.stdout);(out/'final-release-gate.stderr.log').write_bytes(finalaudit.stderr)
    if finalaudit.returncode!=2:raise SystemExit('unexpected_final_release_gate')
    summary=load(ROOT/'references/review/round4/delivery-summary.json')
    text='''# 第四轮实际续建交付

新增完整任务Gold候选1道（B07-1），合计21/30；科学复核就绪、科学验证、契约冻结及ready均0。
三组指定R3资产的用户视觉确认已绑定第三轮原版本哈希；正式可评分实验资产仍0。
当前没有只差签字的任务。未运行Agent或新求解作业。

复现顺序（从Benchmark根执行）：

```powershell
python tools/register_round4_visual_reviews.py
python tools/round4_remote_sync.py
python tools/update_construction_progress.py
python tools/round4_native_source_audit.py
python tools/round4_candidate_diagnostics.py
python tools/round4_scientific_evidence.py
python tools/write_round4_report.py
python -c "from tools.prepare_round3_contract_review import prepare; prepare('round4-contracts')"
python tools/validate_round4.py
python tools/finalize_round4.py
```

来源请求在sources/round4/中已有实际回执，重建不必重复下载。
先前失败验收保留各自validation目录；以software-verification.json指向的最新通过版本为准。
发布门禁预期退出2。软件通过不构成科学批准。
'''
    (archive/'README.md').write_text(text,encoding='utf8')
    inventory=[{'path':p.relative_to(out).as_posix(),'sha256':sha256(p),'size_bytes':p.stat().st_size}
               for p in sorted(out.rglob('*')) if p.is_file()]
    dump(archive/'round4-archive-manifest.json',{'delivery_directory':str(out),'counts':summary['counts'],
        'software_verification':str(archive/'software-verification.json'),'software_verification_sha256':sha256(archive/'software-verification.json'),
        'final_release_exit_code':finalaudit.returncode,'files':inventory})
    print({'archive':str(out),'files':len(inventory),'changed_original_sources_or_inputs':len(frozen_changes),
           'removed_original_files':len(removed),'release_exit_code':finalaudit.returncode})


if __name__=='__main__':main()
