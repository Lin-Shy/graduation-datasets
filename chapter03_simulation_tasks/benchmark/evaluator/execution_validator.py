from __future__ import annotations
import re
from pathlib import Path
from .task_loader import safe_path


def diagnostics(text):
    # Reuse existing domain classifier when installed; standalone fallback is conservative.
    try:
        from principia_core.utils.openfoam_diagnostics import classify_openfoam_log_text
        return [d.category for d in classify_openfoam_log_text(text) if d.blocking]
    except ImportError:
        return ["openfoam_fatal"] if re.search(r"FOAM FATAL|FOAM exiting|segmentation fault|SIGSEGV",text,re.I) else []


def final_time(case):
    values=[]
    for p in Path(case).iterdir():
        if p.is_dir():
            try:
                value=float(p.name)
                if __import__('math').isfinite(value):values.append((value,p))
            except ValueError:pass
    if not values:raise ValueError("missing_time_directory")
    return max(values,key=lambda v:v[0])


def validate_execution(case,contract,evidence,evidence_root):
    errors=[]
    commands=evidence.get("commands",[])
    solver=[r for r in commands if Path(r.get("argv",[""])[0]).name=="blastFoam"]
    if not solver:return ["no_solver_process_receipt"]
    run=solver[-1]
    if run.get("exit_code")!=0 or run.get("timed_out") is not False:errors.append("solver_process_failed")
    if not evidence.get("uid") or evidence.get("uid")==0:errors.append("nonroot_execution_unproven")
    if run.get("wall_seconds",float('inf'))>contract["resources"]["wall_seconds"]:errors.append("wall_limit_exceeded")
    log=safe_path(evidence_root,run["log"]).read_text(encoding='utf8',errors='replace')
    errors+=diagnostics(log)
    if re.search(r"\b(?:nan|[+-]?inf)\b",log,re.I):errors.append("nonfinite_solver_log")
    if re.search(r'probes? (?:were |was )?not found|not all probes|blastProbes::findElements|probe location.*(?:adjust|mov)',log,re.I):errors.append('unverified_probe_relocation')
    if not re.search(r"^End\s*$",log,re.M):errors.append("missing_solver_End")
    times=[float(t) for t in re.findall(r"^Time = ([0-9.eE+-]+)\s*$",log,re.M)]
    end=contract["minimum_physical_end_time_s"]
    if not times or times[-1]<end:errors.append("solver_log_time_incomplete")
    if any(b<=a for a,b in zip(times,times[1:])):errors.append('nonmonotone_solver_time')
    try:
        t,_=final_time(case)
        if t<end:errors.append("field_time_incomplete")
    except ValueError as error:errors.append(str(error))
    return errors
