"""Create a verified point-in-time Round6 delivery; active runs remain separate."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,io,json,shutil,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from tools.validate_round6 import sources

def bundle(path,files):
    manifest=[]
    with tarfile.open(path,'w:gz',compresslevel=3) as tar:
        for p in sorted(set(files)):
            if not p.is_file():continue
            raw=p.read_bytes();name=p.relative_to(ROOT).as_posix();info=tarfile.TarInfo(name);info.size=len(raw);info.mtime=int(p.stat().st_mtime)
            tar.addfile(info,io.BytesIO(raw));manifest.append({'path':name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
    expected={r['path']:r['sha256'] for r in manifest};verified=0
    with tarfile.open(path) as tar:
        for m in tar:
            if not m.isfile() or m.name not in expected:raise ValueError('unexpected_archive_member')
            h=hashlib.sha256()
            with tar.extractfile(m) as f:
                for block in iter(lambda:f.read(1048576),b''):h.update(block)
            if h.hexdigest()!=expected[m.name]:raise ValueError('archive_readback_hash')
            verified+=1
    if verified!=len(manifest):raise ValueError('archive_member_count')
    result={'path':path.name,'sha256':sha256(path),'files':manifest,'readback_verified':verified}
    dump(path.with_suffix('.manifest.json'),result)
    return {k:v for k,v in result.items() if k!='files'}

def main():
    archive=ROOT.parents[2]/'graduation-experiment-results/chapter3_end_to_end_evaluation/benchmark_build_v1_20261027_round6'
    verification=load(archive/'software-verification.json');current=[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in sources()]
    if not verification['passed'] or current!=verification['software_sources_after']:raise SystemExit('verified_current_software_required')
    summary=load(ROOT/'references/review/round6/delivery-summary.json');stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out=archive/('delivery-'+stamp);out.mkdir(parents=True,exist_ok=False)
    subprocess.run([sys.executable,'tools/round6_integrity.py','--output',str(out/'original-integrity.json')],cwd=ROOT,check=True)
    packages=[]
    packages.append(bundle(out/'software-and-protocol.tar.gz',sources()+[p for p in (ROOT/'splits').rglob('*') if p.is_file()]+[ROOT/'README.md',ROOT/'benchmark.yaml']))
    metadata=[p for d in ('tasks','references/contracts','references/gold','references/review/round6','docs') for p in (ROOT/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name not in ('owner.lock','background.stdout.log','background.stderr.log')]
    packages.append(bundle(out/'task-and-scientific-review.tar.gz',metadata))
    native=[];included=[];deferred=[]
    for group in sorted((ROOT/'references/runs').glob('20261027-*')):
        for rp in sorted(group.glob('*-run.json')):
            run=load(rp);case=group/rp.name.removesuffix('-run.json');audit=group/(case.name+'-audit.json')
            if not(run.get('completed_utc') and audit.exists() and run.get('output_files')):
                deferred.append(case.relative_to(ROOT).as_posix());continue
            for row in run['output_files']:
                if not(case/row['path']).is_file() or sha256(case/row['path'])!=row['sha256']:raise ValueError('new_native_hash:'+str(case))
            native.extend(case/r['path'] for r in run['output_files'])
            native.extend([rp,group/(case.name+'-build.json'),audit,group/(case.name+'-pressure.csv'),group/run['environment_file']])
            native.extend((group/(case.name+'-logs')).glob('log.*'));included.append(case.relative_to(ROOT).as_posix())
    packages.append(bundle(out/'ended-native-runs.tar.gz',native))
    construction=[p for folder in (ROOT/'references/construction').glob('20261027-*') if folder.is_dir() for p in folder.rglob('*') if p.is_file()]
    construction+=list((ROOT/'references/construction').glob('20261027-*-input.tar.gz'))
    packages.append(bundle(out/'new-construction-inputs.tar.gz',construction))
    relocated=list((ROOT/'references/runs/20261025-basic-r5-v3/native-archives').glob('*.tar.gz'))
    packages.append(bundle(out/'relocated-prior-native-archives.tar.gz',relocated))
    for name in ('delivery_report.md','scientific_review_readiness.md','gold_scientific_validation.md','human_review_decisions.md','construction_progress.json','construction_progress.md','data_metric_coverage.json'):
        target=out/'docs'/name;target.parent.mkdir(exist_ok=True);shutil.copyfile(ROOT/'docs'/name,target)
    for name in ('gold-recount.json','C4-mechanism.json','C4-thermal-controls.json','surface-mapping-result.json','delivery-summary.json','evidence-consistency.json'):
        shutil.copyfile(ROOT/'references/review/round6'/name,out/name)
    shutil.copyfile(archive/'software-verification.json',out/'software-verification.json')
    for directory,name in ((ROOT,'git-status.log'),(ROOT.parents[2],'workspace-git-status.log')):
        r=subprocess.run(['git','status','--short'],cwd=directory,capture_output=True);(out/name).write_bytes(r.stdout)
    result={'captured_utc':datetime.now(timezone.utc).isoformat(),'delivery_directory':str(out),'counts':summary['counts'],
        'packages':packages,'included_ended_native_cases':included,'deferred_native_cases':deferred,
        'remote_snapshot_utc':summary['remote_capture_utc'],'remote_cfd_count_at_snapshot':len(summary['active_cfd_at_snapshot']),
        'scope':'Point-in-time delivery. Active/incomplete candidates are not original Gold or experimental data. Later collector outputs remain separately timestamped.',
        'software_verification_sha256':sha256(archive/'software-verification.json'),'agent_experiments':0,
        'files':[{'path':p.relative_to(out).as_posix(),'sha256':sha256(p)} for p in sorted(out.rglob('*')) if p.is_file()]}
    dump(out/'delivery-manifest.json',result);dump(archive/'round6-archive-manifest.json',result)
    (archive/'README.md').write_text('''# 第六轮 Benchmark 科学诊断归档

`round6-archive-manifest.json` 指向最新带时间戳交付。每个包均包含成员哈希并已解包读回核验。`software-verification.json` 包含软件回归、真实Linux组件、原生证据控制与预期发布拒绝。

公共C4激活输运、负温、焓重置和压力影响的证据与原模型分开；原始30题、输入、合同、原生结果和三组人工视觉确认版本保留。没有Agent实验或论文结果。

活动作者候选按5ms/1.5ms原声明窗口运行，并由Benchmark中的`tools/round6_collect.py`在10800秒预算内收集。心跳在`references/review/round6/collector/latest.json`，不把预算结束写成队列完成。当前交付是快照，后续收集结果不倒写快照。

在Benchmark目录内可复现证据分析：
```powershell
python tools/round6_recount_gold.py
python tools/round6_analyze_thermal_controls.py
python tools/round6_analyze_transport.py
python tools/round6_temperature_inventory.py
python tools/round6_source_mass_energy.py
python tools/round6_b03_localize.py
python tools/round6_analyze_surface_mapping.py
python tools/round6_check_temperature_policy.py
python tools/write_round6_report.py
python tools/check_round6_evidence.py
python tools/validate_round6.py
python tools/finalize_round6.py
```
这些命令不运行Agent。准备/部署受控算例的脚本会拒绝覆盖既有组号，重算须采用新版本。原始候选数与科学复核就绪、人工批准、正式ready分别计数。
''',encoding='utf8')
    print('Round6 delivery',out,'packages',[(p['path'],p['readback_verified']) for p in packages])
if __name__=='__main__':main()
