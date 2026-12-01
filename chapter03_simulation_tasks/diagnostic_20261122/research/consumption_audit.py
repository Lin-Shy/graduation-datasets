"""Re-run the published grade against each archive returned by the revised professional system."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from zipfile import ZipFile

PACK=Path(__file__).resolve().parents[1]
ROOT=PACK.parents[2]
RUN=ROOT/"graduation-experiment-results/chapter3_end_to_end_evaluation/dsh/measurement_diagnostic_20261122/live"
def read(path):
    return json.loads(path.read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def rel(path):
    return path.relative_to(ROOT).as_posix()
def main():
    ready=read(PACK/"READY.json")
    outcomes=[]
    for t in ready["tasks"]:
        task=t["id"]
        root=RUN/task/"professional"
        manifest=read(root.parent/"manifest.json")
        assert manifest["item"]==t and sha(PACK/t["archive"])==t["sha256"]
        assert manifest["source_sha256"][str(PACK/"READY.json")]==sha(PACK/"READY.json")
        with ZipFile(PACK/t["archive"]) as source:
            for n in source.namelist():
                assert source.read(n)==(root/"workspace"/n).read_bytes()
        archive=root/"submission.zip"
        seal=read(root/"sealed.json")
        event=read(root/"grade.json")
        assert sha(archive)==seal["archive_sha256"] and seal["requests"]==len(read(root/"provider_ledger/ledger.json")["events"])
        with ZipFile(archive) as z:
            if "report.json" in z.namelist():
                report=z.read("report.json")
                assert report==(root/"sealed-report.json").read_bytes() and hashlib.sha256(report).hexdigest()==event["report_sha256"]
                with tempfile.TemporaryDirectory() as temp:
                    f=Path(temp)/"report.json"
                    f.write_bytes(report)
                    res=subprocess.run([sys.executable,"-B",str(PACK/"pack.py"),"grade",task,str(f)],capture_output=True)
                assert json.loads(res.stdout)==event["fields"] and event["passed"]==(res.returncode==0)
            else:
                assert event["passed"] is False and event["reason"]=="missing report"
        outcomes.append(dict(task=task,package_sha256=t["sha256"],exposure=t["exposure"],manifest=rel(root.parent/"manifest.json"),
                             ledger=rel(root/"provider_ledger/ledger.json"),requests=seal["requests"],archive=rel(archive),archive_sha256=sha(archive),
                             seal=rel(root/"sealed.json"),grade=rel(root/"grade.json"),grade_sha256=sha(root/"grade.json"),passed=event["passed"]))
    print(json.dumps(dict(ready_sha256=sha(PACK/"READY.json"),profile="revised professional",tasks=outcomes,
                          all_passed=sum(o["passed"] for o in outcomes),new_passed=sum(o["passed"] for o in outcomes if o["task"]!="C3X15")),indent=2))
if __name__=="__main__":
    main()

