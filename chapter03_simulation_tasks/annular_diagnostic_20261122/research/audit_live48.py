"""Independent replay directly from the four sealed ZIPs (zero model calls)."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from zipfile import ZipFile

PACK=Path(__file__).resolve().parents[1]
ROOT=PACK.parents[2]
RUN=ROOT/"graduation-experiment-results/chapter3_end_to_end_evaluation/dsh/measurement_paired_control_20261122/annular_live_48"
def read(p):
    return json.loads(p.read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    release=read(PACK/"READY.json")
    assert all(sha(PACK/n)==h for n,h in release["sha256"].items())
    entries={t["id"]:t for t in release["tasks"]}
    index=read(RUN/"index.json")
    budget=read(RUN/"budget.json")
    assert index["budget_sha256"]==sha(RUN/"budget.json") and budget["total_max"]==48
    assert index["protocol_sha256"]==budget["prior_protocol_sha256"]==sha(RUN.parent/"protocol.json")
    order=[("C3X10","old"),("C3X10","revised"),("C3X12","revised"),("C3X12","old")]
    assert [(s["task"],s["revision"]) for s in budget["sessions"]]==order and all(s["max_requests"]==12 for s in budget["sessions"])
    assert [(r["task"],r["revision"]) for r in index["rows"]]==order
    rows=[]
    sessions=set()
    with tempfile.TemporaryDirectory() as tmp:
        for r in index["rows"]:
            task,rev=r["task"],r["revision"]
            item=entries[task]
            box=RUN/task/rev/"professional"
            archive=box/"submission.zip"
            seal=read(box/"sealed.json")
            ledger=box/"provider_ledger/ledger.json"
            count=len(read(ledger)["events"])
            assert count==seal["requests"]<=12 and sha(ledger)==seal["ledger_sha256"]
            assert sha(archive)==seal["archive_sha256"] and seal==r["seal"]
            m=read(box.parent/"manifest.json")
            assert m["item"]["package_sha256"]==sha(PACK/item["archive"])==item["sha256"]
            with ZipFile(PACK/item["archive"]) as z:
                assert all(z.read(n)==(box/"workspace"/n).read_bytes() for n in z.namelist())
            with ZipFile(archive) as z:
                rh=None
                if "report.json" in z.namelist():
                    report=Path(tmp)/"report.json"
                    report.write_bytes(z.read("report.json"))
                    rh=sha(report)
                    replay=subprocess.run([sys.executable,"-B",str(PACK/"pack.py"),"grade",task,str(report)],capture_output=True)
                    verdict=json.loads(replay.stdout)
                    assert verdict==r["official"] and replay.returncode==int(not verdict["pass"])
                else:
                    verdict=r["official"]
                    assert not verdict["pass"] and verdict["reason"]=="missing report"
            session=read(box/"native_outcome.json")["session_id"]
            assert session not in sessions
            sessions.add(session)
            rows.append(dict(task=task,revision=rev,session=session,requests=count,source_sha256=item["sha256"],
                             submission=archive.relative_to(ROOT).as_posix(),submission_sha256=sha(archive),report_sha256=rh,
                             official=verdict,ledger_sha256=sha(ledger),replay_agrees=True))
    total=sum(r["requests"] for r in rows)
    assert total==index["totals"]["requests"]<=48
    print(json.dumps(dict(denominator=4,index_sha256=sha(RUN/"index.json"),research_requests=total,maintenance_requests=0,rows=rows),indent=2))
if __name__=="__main__":
    main()

