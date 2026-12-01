"""Linux evaluator-owned process runner, using reviewed explicit argv only.

Run in a separate evaluator account/context; never expose evidence_root to Agent.
No shell, Allrun, downloaded script, model or coordinator is involved.
"""
from __future__ import annotations
import os
from pathlib import Path
import shutil
import subprocess
import time
from .task_loader import dump,sha256,safe_path,load


def run(case,evidence_root,task_id,contract_path,plan,initial_input_sha256):
    if os.name!='posix' or os.geteuid()==0:raise ValueError('Linux_nonroot_required')
    import resource
    import signal
    case=Path(case).resolve();evidence_root=Path(evidence_root).resolve()
    if evidence_root.exists() or evidence_root.is_relative_to(case) or case.is_relative_to(evidence_root):raise ValueError('new_external_evidence_directory_required')
    contract=load(contract_path)
    limits=contract['resources']
    allowed={'blockMesh','snappyHexMesh','surfaceFeatureExtract','setFields','setRefinedFields','checkMesh','blastFoam','foamFormatConvert'}
    safe_flags={'-overwrite','-allGeometry','-allTopology','-latestTime'}
    if not plan or any(not a or a[0] not in allowed or any(x not in safe_flags for x in a[1:]) for a in plan):raise ValueError('unapproved_command_plan')
    # Cases can contain #codeStream, #calc or dynamic libraries. Enforce reviewed
    # input approval by evaluator before execution; this runner is not a sandbox.
    if contract.get('execution_input_reviewed') is not True:raise ValueError('case_dynamic_code_review_required')
    for p in case.rglob('*'):safe_path(case,p.relative_to(case))
    evidence_root.mkdir(parents=True)
    receipt={'task_id':task_id,'uid':os.geteuid(),'contract_sha256':sha256(contract_path),
             'initial_input_sha256':initial_input_sha256,'commands':[],'dictionary_entries':{}}
    def limit():
        os.setsid()
        resource.setrlimit(resource.RLIMIT_AS,(int(limits['memory_mib']*1024**2),)*2)
        resource.setrlimit(resource.RLIMIT_FSIZE,(int(limits['file_size_mib']*1024**2),)*2)
        resource.setrlimit(resource.RLIMIT_CPU,(int(limits['wall_seconds']),int(limits['wall_seconds'])+1))
        permitted=sorted(os.sched_getaffinity(0))[:int(limits['cpus'])]
        os.sched_setaffinity(0,permitted)
    start_all=time.monotonic()
    for index,argv in enumerate(plan):
        if shutil.disk_usage(case).free<limits['minimum_free_mib']*1024**2:raise ValueError('disk_preflight_failed')
        log=evidence_root/f'{index:02}-{argv[0]}.log'
        start=time.monotonic();timed_out=False
        with log.open('wb') as out:
            proc=subprocess.Popen(argv,cwd=case,stdout=out,stderr=subprocess.STDOUT,preexec_fn=limit,
                                  env={**os.environ,'OMP_NUM_THREADS':str(limits['cpus'])})
            deadline=max(0.001,limits['wall_seconds']-(time.monotonic()-start_all))
            while proc.poll() is None:
                if time.monotonic()-start>=deadline or shutil.disk_usage(case).free<limits['minimum_free_mib']*1024**2:
                    timed_out=True;os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL)
                    break
                time.sleep(.1)
            code=proc.wait()
        receipt['commands'].append({'argv':argv,'exit_code':code,'timed_out':timed_out,'wall_seconds':time.monotonic()-start,'log':log.name})
        if code or timed_out:break
    assertions=contract['configuration_assertions']+contract['geometry_assertions']
    for a in assertions:
        file=safe_path(case,a['file'])
        # OpenFOAM.org 9 has no -disableFunctionEntries switch. Parsing therefore
        # shares the reviewed isolated execution context, including #calc code.
        argv=['foamDictionary',str(file),'-entry',a['entry'],'-value']
        r=subprocess.run(argv,cwd=case,capture_output=True,text=True,timeout=30)
        receipt['dictionary_entries'][a['file']+':'+a['entry']]={'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr,'argv':argv}
    receipt['case_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
    receipt['evidence_files']=[{'path':p.name,'sha256':sha256(p)} for p in sorted(evidence_root.glob('*.log'))]
    receipt['wall_seconds_total']=time.monotonic()-start_all
    dump(evidence_root/'evidence.json',receipt)
    return receipt
