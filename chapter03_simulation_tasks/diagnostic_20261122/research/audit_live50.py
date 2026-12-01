"""Audit the archived paired coverage and restart reports against the hand-worked fixtures."""
import hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
from zipfile import ZipFile

PACK=Path(__file__).resolve().parents[1]
ROOT=PACK.parents[2]
RUN=ROOT/"graduation-experiment-results/chapter3_end_to_end_evaluation/dsh/measurement_paired_control_20261122/audit_live_50"
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def near(x,y):
    return type(x) in (int,float) and math.isclose(x,y,rel_tol=0,abs_tol=1e-8)
def main():
    ready=read(PACK/"READY.json")
    assert all(sha(PACK/k)==v for k,v in ready["sha256"].items())
    refs=read(PACK/"research/reference.json")
    idx=read(RUN/"index.json"); budget=read(RUN/"budget.json")
    assert budget["total_max"]==50 and budget["first_attempt_max"]==48 and budget["recovery_reserve"]==2
    assert sha(RUN/"budget.json")==idx["budget_sha256"] and sha(RUN.parent/"protocol.json")==idx["protocol_sha256"]
    order=[("C3X15","old"),("C3X15","revised"),("C3D03","revised"),("C3D03","old")]
    assert [(x["task"],x["revision"]) for x in idx["rows"]]==order
    rows=[]; sessions=set()
    with tempfile.TemporaryDirectory() as tmp:
        for r in idx["rows"]:
            task,arm=r["task"],r["revision"]
            box=RUN/task/arm/"professional"; manifest=read(box.parent/"manifest.json"); sealed=read(box/"sealed.json")
            archive=box/"submission.zip"
            assert sha(archive)==sealed["archive_sha256"] and sha(box/"provider_ledger/ledger.json")==sealed["ledger_sha256"]
            ledger=read(box/"provider_ledger/ledger.json")
            assert len(ledger["events"])==sealed["requests"]<=12
            assert manifest["item"]["ready_sha256"]==sha(PACK/"READY.json") and manifest["revision"]==arm
            source=PACK/"packages"/(task+".zip")
            assert sha(source)==manifest["item"]["package_sha256"]
            with ZipFile(source) as z:
                assert all(z.read(n)==(box/"workspace"/n).read_bytes() for n in z.namelist())
            ref=refs[task]; rh=None
            with ZipFile(archive) as z:
                if "report.json" in z.namelist():
                    report=Path(tmp)/"report.json";report.write_bytes(z.read("report.json"));rh=sha(report)
                    p=subprocess.run([sys.executable,"-B",str(PACK/"pack.py"),"grade",task,str(report)],capture_output=True)
                    grade=json.loads(p.stdout)
                    actual=read(report)
                    terms=actual.get("terms"); citations=actual.get("evidence")
                    fields=dict(amount=near(actual.get("amount"),ref["amount"]),
                                terms=isinstance(terms,list) and len(terms)==len(ref["terms"]) and all(near(x,y) for x,y in zip(terms,ref["terms"])),
                                decision=actual.get("decision")==ref["decision"],
                                evidence=isinstance(citations,list) and sorted(citations)==sorted(ref["evidence"]))
                    assert fields==grade["fields"]==r["independent_fields"] and grade==r["official"] and p.returncode==int(not grade["pass"])
                else:
                    grade=r["official"];assert not grade["pass"]
            session=read(box/"native_outcome.json")["session_id"];assert session not in sessions;sessions.add(session)
            rows.append(dict(task=task,revision=arm,source_sha256=sha(source),session=session,requests=sealed["requests"],
                             submission=archive.relative_to(ROOT).as_posix(),submission_sha256=sha(archive),report_sha256=rh,
                             grade=grade,independent_agreement=True))
    total=sum(x["requests"] for x in rows)
    assert total==idx["totals"]["requests"]
    print(json.dumps(dict(budget=50,first_attempts=4,requests=total,maintenance_requests=0,
                          index_sha256=sha(RUN/"index.json"),rows=rows),indent=2))
if __name__=="__main__":main()

