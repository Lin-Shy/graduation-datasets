"""Archive the current reviewable construction delivery and exact native bytes."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,io,json,shutil,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from tools.validate_round5 import sources

def bundle(target,paths):
    manifest=[]
    with tarfile.open(target,'w:gz',compresslevel=3) as tar:
        for path in sorted(set(paths)):
            if not path.is_file():continue
            data=path.read_bytes();name=path.relative_to(ROOT).as_posix()
            info=tarfile.TarInfo(name);info.size=len(data);info.mtime=int(path.stat().st_mtime);tar.addfile(info,io.BytesIO(data))
            manifest.append({'path':name,'sha256':hashlib.sha256(data).hexdigest(),'size_bytes':len(data)})
    dump(target.with_suffix('.manifest.json'),{'archive_sha256':sha256(target),'files':manifest})
    return {'path':target.name,'sha256':sha256(target),'files':len(manifest),'source_bytes':sum(r['size_bytes'] for r in manifest)}

def main():
    archive=ROOT.parents[2]/'graduation-experiment-results/chapter3_end_to_end_evaluation/benchmark_build_v1_20261025_round5'
    verification=load(archive/'software-verification.json')
    current=[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in sources()]
    if not verification['passed'] or current!=verification['software_sources_after']:raise SystemExit('verified_current_software_required')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');out=archive/('delivery-'+stamp);out.mkdir(parents=True)
    subprocess.run([sys.executable,'tools/round5_integrity.py','--output',str(out/'immutable-integrity.json')],cwd=ROOT,check=True)
    manifests=[]
    manifests.append(bundle(out/'current-source-snapshot.tar.gz',sources()+[p for p in (ROOT/'splits').rglob('*') if p.is_file()]+[ROOT/'README.md',ROOT/'benchmark.yaml']))
    manifests.append(bundle(out/'current-task-and-review.tar.gz',[p for d in ('tasks','references/contracts','references/gold','references/review/round5','sources/round5','docs') for p in (ROOT/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts]))
    # Keep long native field paths as tar members. Transport exports are not
    # duplicated because all their native payload files are archived here.
    native=[p for group in (ROOT/'references/runs').glob('20261025-*') for p in group.rglob('*')
        if p.is_file() and p.name!='export-completed.tar.gz' and 'native-archives' not in p.parts]
    manifests.append(bundle(out/'new-native-runs.tar.gz',native))
    extra=[p for d in ('references/construction','references/experiments') for folder in (ROOT/d).glob('*20261025*') for p in folder.rglob('*') if p.is_file()]
    extra += list((ROOT/'references/experiments/round5-johansson-msb450-shot10').rglob('*'))
    manifests.append(bundle(out/'new-reference-construction.tar.gz',extra))
    for name in ('delivery_report.md','scientific_review_readiness.md','human_review_decisions.md','gold_scientific_validation.md','construction_progress.json','construction_progress.md','data_metric_coverage.json'):
        target=out/'docs'/name;target.parent.mkdir(exist_ok=True);shutil.copyfile(ROOT/'docs'/name,target)
    for cwd,name in ((ROOT,'git-status-final.log'),(ROOT.parents[2],'workspace-git-status-final.log')):
        r=subprocess.run(['git','status','--short'],cwd=cwd,capture_output=True);(out/name).write_bytes(r.stdout)
    release=subprocess.run([sys.executable,'-m','evaluator.cli','audit','--require-ready','--output',str(out/'final-release-gate.json')],cwd=ROOT,capture_output=True)
    (out/'release.stdout.log').write_bytes(release.stdout);(out/'release.stderr.log').write_bytes(release.stderr)
    if release.returncode!=2:raise SystemExit('unexpected_release_gate')
    summary=load(ROOT/'references/review/round5/delivery-summary.json');shutil.copyfile(ROOT/'references/review/round5/remote/latest.json',out/'remote-state.json')
    text='''# 第五轮 Benchmark 实际续建归档

入口为最新 delivery 目录中的 docs/delivery_report.md；全部30题、原生数值证据、来源和审核记录均已更新。新作者候选、短时诊断、完整原任务Gold分别计数，科学复核就绪与人工批准分开。没有Agent性能实验、模型调用、消融或论文结果。

`round5-archive-manifest.json`指向最新交付；`software-verification.json`记录当前软件回归、真实组件控制及预期发布拒绝。原生数据在new-native-runs.tar.gz内保留原相对路径；传输用重复压缩包未二次封装，其全部原生载荷已封装。历史20261022运行仍在Benchmark原目录，原始字节核查见validation的original-integrity.json。

按需重建当前时点状态（不会运行Agent）：

```powershell
python tools/round5_remote_state.py --sync-ended
python tools/round5_analyze_basic.py
python tools/round5_analyze_special.py
python tools/round5_priority_physics.py
python tools/round5_caloric_consistency.py
python tools/write_round5_report.py --allow-live
python tools/round5_experimental_mapping.py
python tools/write_data_metric_coverage.py
```

运行中作业以时点快照明确列出；结束前不得计为完整Gold。准备器和部署器拒绝覆盖已有组号，不应重复运行。原任务窗口、物理输入、契约和分集不变；不将新作者候选当作实验数据。

`tools/observe_round5_delivery.py` 是最多6小时的单写入收集器；实际进程/心跳在Benchmark的`references/review/round5/delivery-monitor/`。它收集已结束算例，严格登记完整B07-2，更新全部30题并在队列结束后另建带时间戳的最终归档。它不改求解器预算或签署批准。启动前须停止旧Basic-only收集器，避免双写。
'''
    (archive/'README.md').write_text(text,encoding='utf8')
    result={'delivery_directory':str(out),'captured_utc':datetime.now(timezone.utc).isoformat(),'counts':summary['counts'],
        'remote_capture_utc':summary['remote_capture_utc'],'active_cfd_processes_at_snapshot':summary['remote_cfd_process_count'],
        'software_verification':str(archive/'software-verification.json'),'software_verification_sha256':sha256(archive/'software-verification.json'),
        'packages':manifests,'release_exit_code':release.returncode,'original_task_physics_changed':False,
        'files':[{'path':p.relative_to(out).as_posix(),'sha256':sha256(p),'size_bytes':p.stat().st_size} for p in sorted(out.rglob('*')) if p.is_file()]}
    dump(archive/'round5-archive-manifest.json',result)
    print(json.dumps({'archive':str(out),'packages':manifests,'counts':summary['counts']}))
if __name__=='__main__':main()
