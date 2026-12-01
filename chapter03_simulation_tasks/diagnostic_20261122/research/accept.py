"""Test targeted counterexamples through the release CLI in clean directories."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    ready=json.loads((ROOT/"READY.json").read_bytes())
    expected=json.loads((ROOT/"research/reference.json").read_bytes())
    mutations={"C3X15":{"terms":[4,6,0,0]},"C3D01":{"terms":[8,2,0,0]},
               "C3D02":{"terms":[500,-500,2]},"C3D03":{"decision":"release"}}
    for f,h in ready["sha256"].items():
        assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h
    outcomes={}
    with tempfile.TemporaryDirectory() as temp:
        for t in ready["tasks"]:
            tid=t["id"]
            dest=Path(temp)/tid
            cmd=[sys.executable,"-B",str(ROOT/"pack.py")]
            subprocess.run(cmd+["dispatch",tid,str(dest)],check=True)
            assert sorted(p.name for p in dest.iterdir())==["records.json","settings.json","task.json"]
            trials=[expected[tid],dict(expected[tid],**mutations[tid])]
            if tid=="C3D03":
                trials.append(dict(expected[tid],terms=[1,0,1,0,0,0]))
            outcomes[tid]=[]
            for i,obj in enumerate(trials):
                path=dest/"report.json"
                path.write_text(json.dumps(obj))
                r=subprocess.run(cmd+["grade",tid,str(path)],capture_output=True)
                score=json.loads(r.stdout)
                assert score["pass"]==(i==0) and r.returncode==int(i!=0)
                if i:
                    assert score["fields"]["amount"]
                outcomes[tid].append(score["fields"])
    print(json.dumps(outcomes,indent=2))
if __name__=="__main__":
    main()

