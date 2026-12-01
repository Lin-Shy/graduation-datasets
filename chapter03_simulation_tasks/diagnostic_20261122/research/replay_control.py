"""Regrade the two original sealed reports against the byte-identical exposed control."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from zipfile import ZipFile
PACK=Path(__file__).resolve().parents[1]
ROOT=PACK.parents[2]
RUN=ROOT/"graduation-experiment-results/chapter3_end_to_end_evaluation/dsh/expansion_public_increment_20261121/C3X15"
def read(path):
    return json.loads(path.read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    control=next(t for t in read(PACK/"READY.json")["tasks"] if t["id"]=="C3X15")
    result={}
    with tempfile.TemporaryDirectory() as tmp:
        for arm in ("professional","general"):
            root=RUN/arm
            old=read(root/"public_score.json")
            assert old["public_sha256"]==control["source_sha256"]==control["sha256"]==sha(PACK/control["archive"])
            archive=root/"submission.zip"
            assert sha(archive)==old["submission_sha256"]==read(root/"sealed.json")["archive_sha256"]
            with ZipFile(archive) as z:
                report=Path(tmp)/"report.json"
                report.write_bytes(z.read("report.json"))
            run=subprocess.run([sys.executable,"-B",str(PACK/"pack.py"),"grade","C3X15",str(report)],capture_output=True)
            score=json.loads(run.stdout)
            assert score["pass"]==old["passed"] and run.returncode==int(not score["pass"])
            result[arm]=dict(package_sha256=control["sha256"],submission=archive.relative_to(ROOT).as_posix(),
                             submission_sha256=sha(archive),score=score)
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    main()

