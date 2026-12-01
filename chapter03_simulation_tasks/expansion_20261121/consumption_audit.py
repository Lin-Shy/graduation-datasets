"""Snapshot consumer evidence. Read frozen files, use an ephemeral receipt for grade replay."""
import hashlib
import json
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile

PACK=Path(__file__).resolve().parent
ROOT=PACK.parents[2]
RUN=ROOT/"graduation-experiment-results/chapter3_end_to_end_evaluation/dsh/expansion_public_increment_20261121"

def read(p):
    return json.loads(p.read_bytes())

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def rel(p):
    return p.relative_to(ROOT).as_posix()

def node(op,package):
    p=op/"verified.json"
    if not p.exists():
        return None
    v=read(p)
    collected=read(op/"collection_receipt.json")
    job=read(op/"job_receipt.json")["job_id"]
    status=json.loads((op/"status.jsonl").read_bytes().splitlines()[-1])
    assert job==v["job_id"]==collected["job_id"]==status["JobId"]
    assert status["JobState"]==v["scheduler"]=="COMPLETED" and status["ExitCode"]=="0:0"
    assert v["package_sha256"]==package and sha(op/"collected.tar")==v["archive_sha256"]==collected["archive_sha256"]
    with tarfile.open(op/"collected.tar") as tar:
        field=json.load(tar.extractfile("./field.json"))
        assert tar.extractfile("./logs/allocated_job_id.txt").read().decode().strip()==job
        assert tar.extractfile("./logs/pipeline.exit").read().strip()==b"0"
    assert hashlib.sha256(json.dumps(field,separators=(",",":"),allow_nan=False).encode()).hexdigest()==v["field_sha256"]
    return dict(verified_receipt=rel(p),job_id=job,completed=True,field_sha256=v["field_sha256"],package_sha256=package)

def attempt(path,operator,package):
    ledger=path/"provider_ledger"
    responses=sorted(p for p in ledger.glob("response-*.bin") if p.stat().st_size)
    seal=path/"sealed.json"
    zip_path=path/"submission.zip"
    a=dict(path=rel(path),run_intent=(path/"attempt_intent.json").exists(),responses=len(responses),
           ran=bool(responses),run_exit=read(path/"attempt_exit.json").get("exit_code") if (path/"attempt_exit.json").exists() else None,
           sealed=False,report_present=None,research_public_grade=None,research_blind_grade="not_documented",maintenance_replay=None)
    if responses:
        a["run_evidence"]=rel(responses[0])
    if not seal.exists():
        return a
    record=read(seal)
    a.update(ran=record["requests"]>0,cumulative_requests=record["requests"])
    assert sha(zip_path)==record["archive_sha256"]
    with ZipFile(zip_path) as z:
        hashes={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if not n.endswith("/")}
        assert hashes==record["files"]
        report=z.read("report.json") if "report.json" in hashes else None
    a.update(sealed=True,seal=rel(seal),submission=rel(zip_path),submission_sha256=record["archive_sha256"],
             report_present=report is not None,report_sha256=hashes.get("report.json"))
    score=path/"public_score.json"
    if score.exists():
        s=read(score)
        tid,arm=path.relative_to(RUN).parts[:2]
        assert (s["task"],s["arm"],s["public_sha256"],s["submission_sha256"])==(tid,arm,package,record["archive_sha256"])
        a["research_public_grade"]=dict(file=rel(score),sha256=sha(score),passed=s["passed"])
    if report is None:
        a["maintenance_replay"]="no_report"
        return a
    with tempfile.TemporaryDirectory() as tmp:
        delivery=Path(tmp)/"report.json"
        delivery.write_bytes(report)
        args=[sys.executable,"-B",str(PACK/"pack.py"),"grade",path.relative_to(RUN).parts[0],str(delivery)]
        if operator:
            receipt=Path(tmp)/"receipt.json"
            receipt.write_text(json.dumps(operator),encoding="utf8")
            args.extend(["--operator-receipt",str(receipt)])
        result=subprocess.run(args,capture_output=True)
        grade=json.loads(result.stdout)
        assert result.returncode==int(not grade["pass"]) and grade["id"]==args[4]
        a["maintenance_replay"]="pass" if grade["pass"] else "fail"
    return a

def main():
    partial=sys.argv[1:]==["--partial"]
    ready=read(PACK/"READY.json")
    intake=read(RUN/"intake.json")
    assert sha(PACK/"READY.json")==intake["ready_sha256"]
    assert all(sha(PACK/f)==h for f,h in ready["judge_sha256"].items())
    selectors=[RUN/"intake.json",RUN/"intake_families.json"]
    selections={t:rel(p) for p in selectors if p.exists() for t in read(p)["selected"]}
    remaining=RUN/"remaining_variants.json"
    variants=set()
    if remaining.exists():
        plan=read(remaining)
        assert plan["ready_sha256"]==intake["ready_sha256"]
        variants={t for batch in plan["batches"] for t in batch}
        assert len(variants)==18 and variants.isdisjoint(selections)
        selections.update({t:rel(remaining) for t in variants})
    tasks=[]
    for t in ready["tasks"]:
        tid=t["id"]
        pair=RUN/tid
        archive=PACK/t["archive"]
        assert sha(archive)==intake["packages"][tid]==t["sha256"]
        row=dict(id=tid,package_sha256=t["sha256"],intake=True,selection=selections.get(tid),arms=[])
        tasks.append(row)
        manifest=pair/"manifest.json"
        if not manifest.exists():
            continue
        assert read(manifest)["public_package_sha256"]==t["sha256"]
        row["manifest"]=rel(manifest)
        with ZipFile(archive) as z:
            data={name:z.read(name) for name in z.namelist()}
        for arm in ("professional","general"):
            path=pair/arm
            work=path/"workspace"
            dispatched=all((work/n).exists() and (work/n).read_bytes()==v for n,v in data.items())
            assert dispatched
            operator=node(path/"operator",t["sha256"])
            attempts=[attempt(path,operator,t["sha256"])]
            if (path/"continuation").is_dir():
                attempts.append(attempt(path/"continuation",operator,t["sha256"]))
            row["arms"].append(dict(arm=arm,dispatched=dispatched,workspace=rel(work),node=operator,attempts=attempts))
    index=read(RUN/"index.json")
    by_id={t["task"]:t for t in index["tasks"]}
    assert set(by_id)=={t["id"] for t in tasks} and index["ready_sha256"]==sha(PACK/"READY.json")
    closeouts=[read(RUN/name) for name in ("first_wave_closeout.json","family_wave_closeout.json")]
    resumed={tuple(pair) for wave in closeouts for pair in wave["resumed"]}
    assert not any(wave["errors"] for wave in closeouts)
    summary={}
    for t in tasks:
        original=by_id[t["id"]]
        assert original["public_sha256"]==t["package_sha256"]
        if not partial:
            assert original["selected"]==bool(t["arms"])==bool(t["selection"])
        for arm in t["arms"]:
            name=arm["arm"]
            attempts=arm["attempts"]
            segments=original["arms"][name].get("segments",[])
            if partial and (not segments or len(segments)!=len(attempts) or not all(a["research_public_grade"] for a in attempts)):
                arm["index_state"]="awaiting_seal_or_score"
                continue
            assert len(segments)==len(attempts) and 1<=len(attempts)<=2
            if t["id"] not in variants:
                assert len(attempts)==1+int((t["id"],name) in resumed)
            for a,s in zip(attempts,segments):
                g=a["research_public_grade"]
                assert a["sealed"] and a["ran"] and rel(RUN/s["score"])==g["file"]
                assert s["requests"]==a["cumulative_requests"] and s["passed"]==g["passed"]
                a["grade_agreement"]=g["passed"]==(a["maintenance_replay"]=="pass")
                assert rel(RUN/s["submission"])==a["submission"] and rel(RUN/s["seal"])==a["seal"]
                a["segment"]=s["segment"]
            arm["first_pass"]=segments[0]["passed"]
            arm["final_pass"]=segments[-1]["passed"]
            counts=summary.setdefault(name,dict(task_arms=0,first_pass=0,final_pass=0,continuations=0,requests=0,
                                                frozen_first_pass=0,frozen_final_pass=0,segment_disagreements=0))
            counts["task_arms"]+=1
            counts["first_pass"]+=arm["first_pass"]
            counts["final_pass"]+=arm["final_pass"]
            counts["continuations"]+=len(segments)-1
            counts["requests"]+=segments[-1]["requests"]
            counts["frozen_first_pass"]+=attempts[0]["maintenance_replay"]=="pass"
            counts["frozen_final_pass"]+=attempts[-1]["maintenance_replay"]=="pass"
            counts["segment_disagreements"]+=sum(not a["grade_agreement"] for a in attempts)
    arms=[a for t in tasks for a in t["arms"]]
    stages=dict(planned_pairs=len(selections),dispatched_arms=len(arms),started_arms=sum(a["attempts"][0]["run_intent"] for a in arms),
                first_seals=sum(a["attempts"][0]["sealed"] for a in arms),
                sealed_continuations=sum(len(a["attempts"])==2 and a["attempts"][1]["sealed"] for a in arms),
                replayed_reports=sum(s["maintenance_replay"] in ("pass","fail") for a in arms for s in a["attempts"]),
                empty_submissions=sum(s["maintenance_replay"]=="no_report" for a in arms for s in a["attempts"]))
    print(json.dumps(dict(as_of=datetime.now().astimezone().isoformat(),final=not partial,stages=stages,scope=rel(RUN),intake=rel(RUN/"intake.json"),
                          ready_sha256=sha(PACK/"READY.json"),research_index=rel(RUN/"index.json"),summary=summary,tasks=tasks),indent=2))

if __name__=="__main__":
    main()

