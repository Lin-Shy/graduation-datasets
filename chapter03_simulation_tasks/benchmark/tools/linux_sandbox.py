"""Rootless user/mount/PID/network namespace launcher for public inputs only.

Operator invokes this OUTSIDE the Agent. Private references are never mounted.
Requires unprivileged user namespaces, mount, chroot, setpriv; fails closed.
The entry-command allowlist is not an in-jail execve filter. Runtime directories
are an operator-approved read-only surface and must not contain reference data.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import resource
from pathlib import Path
import shutil
import subprocess
import stat
import tempfile

USER_DROPPER=r'''import ctypes,errno,os,sys
libc=ctypes.CDLL(None,use_errno=True)
if libc.unshare(0x10000000):raise OSError(ctypes.get_errno(),'nested_user_namespace')
with open('/proc/self/setgroups','w') as f:f.write('deny')
with open('/proc/self/uid_map','w') as f:f.write('1000 0 1\n')
with open('/proc/self/gid_map','w') as f:f.write('1000 0 1\n')
if os.getuid()!=1000 or os.getgid()!=1000:raise RuntimeError('nonzero_mapping_failed')
os.chroot(sys.argv[1])
os.chdir('/work')
for cap in range(64):
    if libc.prctl(24,cap,0,0,0) and ctypes.get_errno()!=errno.EINVAL:
        raise OSError(ctypes.get_errno(),'capability_bounding_drop')
class Header(ctypes.Structure):_fields_=[('version',ctypes.c_uint32),('pid',ctypes.c_int)]
class Data(ctypes.Structure):_fields_=[('effective',ctypes.c_uint32),('permitted',ctypes.c_uint32),('inheritable',ctypes.c_uint32)]
header=Header(0x20080522,0);data=(Data*2)()
if libc.capset(ctypes.byref(header),ctypes.byref(data)):raise OSError(ctypes.get_errno(),'capset')
if libc.prctl(38,1,0,0,0):raise OSError(ctypes.get_errno(),'no_new_privileges')
os.execve(sys.argv[2],sys.argv[2:],{'PATH':'/usr/lib64/openmpi/bin:/usr/bin:/bin','HOME':'/tmp','TMPDIR':'/tmp','LANG':'C','USER':'benchmark','LOGNAME':'benchmark'})
'''

SCRIPT=r'''#!/bin/bash
set -euo pipefail
root=$1; public=$2; work=$3; dropper=$4; shift 4
mount --make-rprivate /
ip link set lo up
mount -t tmpfs -o size=128m,nosuid,nodev tmpfs "$root"
mkdir -p "$root"/{usr,bin,sbin,lib,lib64,dev,proc,tmp,input,work,etc}
printf '%s\n' 'benchmark:x:1000:1000:Benchmark:/tmp:/bin/bash' > "$root/etc/passwd"
printf '%s\n' 'benchmark:x:1000:' > "$root/etc/group"
for p in /usr /bin /sbin /lib /lib64; do
    if [ -d "$p" ]; then
        mount --rbind "$p" "$root$p"
        mount -o remount,bind,ro,nosuid,nodev "$root$p"
    fi
done
for p in null zero urandom random; do
    touch "$root/dev/$p"
    mount --bind "/dev/$p" "$root/dev/$p"
done
if [ -f /etc/ld.so.cache ]; then
    touch "$root/etc/ld.so.cache"
    mount --bind /etc/ld.so.cache "$root/etc/ld.so.cache"
    mount -o remount,bind,ro "$root/etc/ld.so.cache"
fi
if [ -d /etc/alternatives ]; then
    mkdir -p "$root/etc/alternatives"
    mount --bind /etc/alternatives "$root/etc/alternatives"
    mount -o remount,bind,ro,nosuid,nodev "$root/etc/alternatives"
fi
mount -t proc -o nosuid,nodev,noexec proc "$root/proc"
mount -t tmpfs -o size=256m,nosuid,nodev tmpfs "$root/tmp"
mount --bind "$public" "$root/input"
mount -o remount,bind,ro,nosuid,nodev "$root/input"
mount --bind "$work" "$root/work"
while [ "$1" != -- ]; do
    runtime=$1; shift
    mkdir -p "$root$runtime"
    mount --bind "$runtime" "$root$runtime"
    mount -o remount,bind,ro,nosuid,nodev "$root$runtime"
    # Tutorial/validation solutions and source history are not Agent inputs.
    for hidden in tutorials validation .git; do
        if [ -d "$root$runtime/$hidden" ]; then
            mount -t tmpfs -o size=1m,ro,nosuid,nodev,noexec tmpfs "$root$runtime/$hidden"
        fi
    done
done
shift
cd "$root"
exec /usr/bin/python3 "$dropper" "$root" "$@"
'''


def manifest(root):
    root=Path(root)
    rows=[]
    for p in sorted(root.rglob('*')):
        if p.is_symlink():raise ValueError('symlink_in_input:'+str(p))
        if not p.is_dir() and not stat.S_ISREG(p.stat().st_mode):raise ValueError('special_file_in_input:'+str(p))
        if p.is_file():
            if p.stat().st_nlink!=1:raise ValueError('hardlink_in_input:'+str(p))
            rows.append({'path':p.relative_to(root).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    return rows


def launch(public,work,private_roots,argv,runtimes=(),timeout=120):
    if os.name!='posix' or os.getuid()==0:raise ValueError('requires_nonroot_linux')
    public=Path(public).absolute();work=Path(work).absolute()
    for p in (public,work):
        if p.resolve()!=p:raise ValueError('symlink_directory_forbidden')
    if public==work or public in work.parents or work in public.parents:raise ValueError('input_work_overlap')
    if work.exists() and any(work.iterdir()):raise ValueError('fresh_empty_work_required')
    protected=[Path(p).resolve() for p in private_roots]
    for runtime in map(Path,runtimes):
        if not runtime.is_absolute() or runtime.resolve()!=runtime or runtime==Path('/'):
            raise ValueError('runtime_must_be_explicit_resolved_directory')
    for p in (public,work,*map(Path,runtimes)):
        for secret in protected:
            if p==secret or p in secret.parents or secret in p.parents:raise ValueError('private_mount_overlap')
    if argv[0] not in {'/usr/bin/python3','/bin/bash','/usr/bin/env'}:raise ValueError('entry_command_not_allowed')
    before=manifest(public)
    secrets={str(p):manifest(p) for p in protected}
    work.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='blast-bench-sandbox-') as temp:
        temp=Path(temp);root=temp/'root';root.mkdir()
        script=temp/'namespace.sh';script.write_text(SCRIPT)
        dropper=temp/'sandbox-user.py';dropper.write_text(USER_DROPPER)
        cmd=['unshare','--user','--map-root-user','--mount','--net','--ipc','--pid','--fork','--kill-child',
             '/bin/bash',str(script),str(root),str(public),str(work),str(dropper),*runtimes,'--',*argv]
        def limits():
            resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
            resource.setrlimit(resource.RLIMIT_FSIZE,(256*1024**2,256*1024**2))
            resource.setrlimit(resource.RLIMIT_CPU,(timeout,timeout+5))
        p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=timeout,
                         preexec_fn=limits,
                         env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C'},close_fds=True)
        after=manifest(public)
        return {'kind':'real_rootless_namespace_execution','host_uid':os.getuid(),'argv':argv,
            'launcher_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'runtime_mounts':list(runtimes),'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr,
            'public_manifest':before,'public_unchanged':before==after,
            'private_manifests':secrets,'private_unchanged':all(manifest(k)==v for k,v in secrets.items()),
            'network':'isolated_namespace_loopback_only_no_external_interfaces','capabilities':'all_dropped','environment':'allowlist_only',
            'inside_uid':1000,'inside_gid':1000,'identity':'nested_namespace_maps1000_to_outer0_to_ordinary_host_uid',
            'identity_name':'benchmark','MPI_bin_allowlist':'/usr/lib64/openmpi/bin',
            'limits':{'address_space_bytes':2*1024**3,'per_file_bytes':256*1024**2,'cpu_seconds':timeout,'wall_seconds':timeout},
            'limitations':['Entry allowlist only; commands inside the jail are not individually filtered.',
                          'No aggregate cgroup quota or VM-level side-channel guarantee.']}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--public',required=True,type=Path)
    p.add_argument('--work',required=True,type=Path);p.add_argument('--private',action='append',default=[])
    p.add_argument('--runtime',action='append',default=[]);p.add_argument('--receipt',required=True,type=Path)
    p.add_argument('command',nargs=argparse.REMAINDER);a=p.parse_args()
    result=launch(a.public,a.work,a.private,a.command[1:] if a.command[:1]==['--'] else a.command,a.runtime)
    a.receipt.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
    raise SystemExit(result['exit_code'])
