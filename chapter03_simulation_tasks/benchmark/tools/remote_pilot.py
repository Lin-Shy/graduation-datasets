"""Bounded, non-root parent-case pilot, launched on Linux over SSH.

This is NOT a Gold builder. It preserves the official parent's physical inputs.
Only this reviewed runner executes commands; downloaded Allrun is not executed.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import resource
import shutil
import signal
import subprocess
import time
from datetime import datetime, timezone


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if os.geteuid() == 0:
        raise SystemExit("root execution forbidden")
    # operator pilot limits, NOT benchmark task thresholds
    source = Path(os.environ["BLASTFOAM_BENCHMARK_TUTORIALS"]) / "blastFoam/twoChargeDetonation"
    root = Path.home() / "principia/benchmark-build"
    root.mkdir(parents=True, exist_ok=True)
    run = root / ("parent-pilot-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    run.mkdir()
    case=run/"case"
    shutil.copytree(source,case)
    record={"kind":"real_parent_pilot_not_gold","user_uid":os.geteuid(),"source":str(source),
            "started_at":datetime.now(timezone.utc).isoformat(),"steps":[],"run_directory":str(run),
            "input_files":{p.relative_to(case).as_posix():digest(p) for p in case.rglob('*') if p.is_file()}}
    (run/"input_manifest.json").write_text(json.dumps(record,indent=2))

    def limit():
        os.setsid()
        resource.setrlimit(resource.RLIMIT_AS,(4*1024**3,4*1024**3))
        resource.setrlimit(resource.RLIMIT_FSIZE,(128*1024**2,128*1024**2))
        resource.setrlimit(resource.RLIMIT_CPU,(120,125))
    allowed={"blockMesh","setRefinedFields","checkMesh","blastFoam"}
    deadline=time.monotonic()+240
    for argv in (["blockMesh"],["setRefinedFields"],["checkMesh"],["blastFoam"]):
        if argv[0] not in allowed or shutil.disk_usage(run).free<2*1024**3:
            record["blocked"]="command_or_disk_preflight";break
        start=time.monotonic()
        log=run/("log."+argv[0])
        with log.open('wb') as output:
            proc=subprocess.Popen(argv,cwd=case,stdout=output,stderr=subprocess.STDOUT,preexec_fn=limit,
                                  env={**os.environ,"OMP_NUM_THREADS":"1","OPENBLAS_NUM_THREADS":"1"})
            timed_out=False
            try: code=proc.wait(timeout=max(1,min(120,deadline-time.monotonic())))
            except subprocess.TimeoutExpired:
                timed_out=True;os.killpg(proc.pid,signal.SIGTERM)
                try: code=proc.wait(timeout=5)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);code=proc.wait()
        record["steps"].append({"argv":argv,"exit_code":code,"timed_out":timed_out,
                               "wall_seconds":time.monotonic()-start,"log":log.name,"log_sha256":digest(log)})
        (run/"pilot.json").write_text(json.dumps(record,indent=2))
        if code or timed_out:break
    record["completed_at"]=datetime.now(timezone.utc).isoformat()
    record["output_size_bytes"]=sum(p.stat().st_size for p in case.rglob('*') if p.is_file())
    (run/"pilot.json").write_text(json.dumps(record,indent=2))
    print(json.dumps(record,indent=2))


if __name__=="__main__": main()
