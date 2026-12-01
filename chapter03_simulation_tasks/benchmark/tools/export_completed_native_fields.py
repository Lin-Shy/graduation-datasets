"""Archive complete, stopped native run-case trees without changing source data."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import tarfile

B = Path(__file__).resolve().parents[1]
P = B / 'supplementary_simulations/20261105'
WORK = P / 'runtime_execution/full_native_field_exports_20261106'
LOCAL = P / 'runtime_execution/local_docker_20261106'


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.write-tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    temp.replace(path)


def call(args):
    result = subprocess.run(args, capture_output=True, text=True, encoding='utf8', errors='replace', timeout=90)
    assert result.returncode == 0, (args[:3], result.stderr[-1500:])
    return result.stdout.strip()


def inspect(cid):
    obj = json.loads(call(['docker', 'inspect', cid]))[0]
    assert obj['Id'] == cid
    state = obj['State']
    assert state['Status'] == 'exited' and state['Pid'] == 0 and not state['Running']
    assert state['ExitCode'] == 0 and not state['OOMKilled'] and not state['Error']
    return obj


PACKER = r'''import datetime,hashlib,io,json,os,sys,tarfile
from pathlib import Path
cfg=json.loads(Path('/tmp/field-export-config.json').read_text())
root=Path(cfg['package_path'])/'run-case'
assert os.getuid()==1001 and root.is_dir()
def digest(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  while chunk:=f.read(1024*1024):h.update(chunk)
 return h.hexdigest()
files=[]
for p in sorted(root.rglob('*')):
 name='run-case/'+p.relative_to(root).as_posix()
 if p.is_symlink():
  files.append({'path':name,'type':'symlink','link_target':os.readlink(p)})
 elif p.is_file():files.append({'path':name,'type':'regular','bytes':p.stat().st_size,'sha256':digest(p)})
 elif not p.is_dir():raise RuntimeError('Unsupported source node: '+str(p))
manifest={'created_at_UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'scope':'all existing native run-case files, mesh, processor states, checkpoints and postProcessing; no field synthesis',
 'case_id':cfg['case_id'],'physical_container_id':cfg['physical_container_id'],
 'specification_sha256':cfg['specification_sha256'],'source_mount_readonly':True,
 'restart_validated':False,'files':files}
raw=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf8')
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz',compresslevel=1)as archive:
 info=tarfile.TarInfo('export_manifest.json');info.size=len(raw)
 archive.addfile(info,io.BytesIO(raw))
 archive.add(root,arcname='run-case',recursive=True)
'''


def export(key):
    cfg = read(LOCAL / 'controller_capacity_config.json')
    job = next(j for j in cfg['jobs'] if j['key'] == key)
    native = Path(job['output'])
    report = read(native / 'review-output/review.json')
    receipt = read(native / 'evidence/run.json')
    terminal_path = native / 'evidence/terminal_archive_manifest.json'
    terminal = read(terminal_path)
    meta = read(LOCAL / 'cases' / key / 'physical_container.json')
    physical = inspect(meta['container_id'])
    assert report['task_completion_pass'] and receipt['completed'] and not receipt['health_failure']
    assert not receipt.get('stop_reason') and receipt == terminal['terminal_receipt']
    assert receipt['specification_sha256'] == meta['specification_sha256'] == report['input_specification_sha256']
    assert sha(terminal_path) == report['terminal_manifest_sha256']
    out = native.parents[2] / 'followup/full_native_fields_20261106' / key
    out.mkdir(parents=True, exist_ok=True)
    target, partial = out / 'complete_run_case.tar.gz', out / 'complete_run_case.tar.gz.part'
    assert not target.exists() and not partial.exists(), 'Existing export refused'
    fixed = {'case_id': receipt['case_id'], 'physical_container_id': physical['Id'],
             'package_path': meta['package_path'], 'specification_sha256': meta['specification_sha256']}
    save(out / 'export_configuration.json', fixed)
    script_path = out / 'pack_readonly_native_fields.py'
    script_path.write_text(PACKER, encoding='utf8')
    create = ['docker', 'create', '--name', 'ch3-fields-' + key + '-20261106',
        '--label', 'chapter3.field_export=20261106', '--label', 'chapter3.phase=field_archive',
        '--network', 'none', '--cpus', '1', '--memory', '1g', '--memory-swap', '1g', '--restart', 'no',
        '--mount', f'type=volume,source={meta["volume"]},target=/data/chapter3-agent-development/supplement-20261105,readonly',
        meta['image_id'], '/usr/bin/python3', '/tmp/pack_readonly_native_fields.py']
    cid = call(create)
    started = {'started_at_UTC': utc(), 'key': key, 'physical_container': physical['State'],
        'physical_container_id': physical['Id'], 'archive_helper_id': cid, 'create_argv': create,
        'source_mount_readonly': True, 'partial_archive': str(partial)}
    save(out / 'export_started.json', started)
    call(['docker', 'cp', str(script_path), cid + ':/tmp/pack_readonly_native_fields.py'])
    call(['docker', 'cp', str(out / 'export_configuration.json'), cid + ':/tmp/field-export-config.json'])
    with partial.open('wb') as sink, (out / 'archive_helper.stderr.log').open('wb') as errors:
        process = subprocess.run(['docker', 'start', '--attach', cid], stdout=sink, stderr=errors, timeout=7200)
    assert process.returncode == 0, (out / 'archive_helper.stderr.log').read_text(errors='replace')[-1500:]
    helper = inspect(cid)
    after = inspect(meta['container_id'])
    assert after['State'] == physical['State']
    files = {}
    with tarfile.open(partial, 'r|gz') as archive:
        manifest = None
        for item in archive:
            name = PurePosixPath(item.name)
            assert not name.is_absolute() and '..' not in name.parts
            assert item.name == 'export_manifest.json' or name.parts[0] == 'run-case'
            if item.name == 'export_manifest.json':
                assert manifest is None
                manifest = json.load(archive.extractfile(item))
                assert manifest['physical_container_id'] == physical['Id'] and manifest['source_mount_readonly']
                assert manifest['specification_sha256'] == meta['specification_sha256']
                continue
            if item.isfile():
                h = hashlib.sha256(); size = 0
                stream = archive.extractfile(item)
                while chunk := stream.read(1024 * 1024):
                    h.update(chunk); size += len(chunk)
                files[item.name] = {'path': item.name, 'type': 'regular', 'bytes': size, 'sha256': h.hexdigest()}
            elif item.issym():
                files[item.name] = {'path': item.name, 'type': 'symlink', 'link_target': item.linkname}
            else:
                assert item.isdir(), item.name
    expected = {r['path']: r for r in manifest['files']}
    assert files == expected, 'Complete archive bytes differ from source manifest'
    frozen_subset = [r for r in terminal['files'] if r['path'].startswith('run-case/')]
    for row in frozen_subset:
        assert files[row['path']]['sha256'] == row['sha256'], row['path']
    partial.rename(target)
    save(out / 'export_manifest.json', manifest)
    proof = {'collected_at_UTC': utc(), 'scope': 'full native field preservation for later scientific visualization; not a new simulation or new score',
        'case_id': receipt['case_id'], 'physical_container_id': physical['Id'], 'archive_helper_id': cid,
        'archive_helper_finished_state': helper['State'], 'archive': str(target), 'archive_bytes': target.stat().st_size,
        'archive_sha256': sha(target), 'complete_source_file_count': len(files),
        'regular_file_bytes': sum(r.get('bytes', 0) for r in files.values()),
        'all_archive_members_hash_verified': True, 'frozen_native_subset_matched': len(frozen_subset),
        'terminal_manifest_sha256': sha(terminal_path), 'original_source_retained_readonly': True,
        'restart_validated': False, 'new_APE_MAPE_computed': False,
        'solver_input_reference_scoring_or_human_status_modified': False}
    save(out / 'collection_receipt.json', proof)
    (out / 'README.md').write_text('# 完整原生网格与场输出归档\n\n'
        '[完整run-case归档](complete_run_case.tar.gz)保留原生网格、分区、所有已写出的时间目录、场文件和postProcessing。'
        '源卷只读挂载，原文件保留；没有重跑求解器或补造字段。\n\n'
        '[逐文件清单](export_manifest.json)与[收集核验](collection_receipt.json)保存全部归档成员哈希及既有原生压力文件的一致性核对。'
        '该归档用于后续论文制图与数据复用，未验证检查点可重启性，没有新APE/MAPE或入选结论。\n', encoding='utf8')
    save(WORK / (key + '.json'), proof)
    print(json.dumps({'key': key, 'archive': str(target), 'bytes': proof['archive_bytes'],
        'source_files': len(files), 'all_bytes_verified': True, 'frozen_native_subset_matched': len(frozen_subset)}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--key', choices=['a04-flat-local2', 'beyer-local2', 'denny-local2', 'a04-edge-local1'], action='append', required=True)
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    for key in args.key:
        export(key)
