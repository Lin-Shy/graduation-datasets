"""Exercise public dispatch, frozen grade and the offline professional DSH tool entry."""
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

PACK=Path(__file__).resolve().parents[1]
ROOT=PACK.parents[2]
HERE=ROOT/"PrincipiaBlastFoam-DSH/experiments/end2end/integrated_dev"
OLD=PACK.parent/"expansion_20261121"

def read(path):
    return json.loads(path.read_bytes())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def cli(*args,code=0):
    p=subprocess.run([sys.executable,"-B",*map(str,args)],capture_output=True)
    if p.returncode!=code:
        raise RuntimeError(p.stderr.decode(errors="replace")[-1600:])
    return p.stdout

def main():
    ready=read(PACK/"READY.json")
    fixtures=read(PACK/"research/fixtures.json")
    for path,digest in ready["sha256"].items():
        assert sha(PACK/path)==digest
    outcomes={}
    with tempfile.TemporaryDirectory() as tmp:
        for t in ready["tasks"]:
            tid=t["id"]
            assert sha(OLD/t["archive"])==sha(PACK/t["archive"])==t["sha256"]
            work=Path(tmp)/tid
            cli(PACK/"pack.py","dispatch",tid,work)
            assert sorted(p.name for p in work.iterdir())==["records.json","settings.json","task.json"]
            tests={}
            report=work/"report.json"
            for name,obj in fixtures[tid].items():
                report.write_text(json.dumps(obj))
                correct=name=="correct"
                verdict=json.loads(cli(PACK/"pack.py","grade",tid,report,code=int(not correct)))
                assert verdict["pass"]==correct
                tests[name]=verdict["fields"]
            rows=read(work/"records.json")
            # The caller computes area from public radii; the registered tool converts rates.
            values=[math.pi*(r["outer_mm"]-r["inner_mm"])*(r["outer_mm"]+r["inner_mm"])*1e-6*r["u_m_s"] for r in rows]
            params=work/"args.json"
            params.write_text(json.dumps({"input":json.dumps({"values":values,"from":"m3/s","to":"L/s"})}))
            raw=cli(HERE/"start.py","professional",work,"invoke","convert_volume_rates","--args-file",params)
            log=json.loads(raw.strip().splitlines()[-1])
            assert "convert_volume_rates" in log["tools"] and "measurement-review" in log["skills"]
            converted=json.loads(log["calls"][0]["result"]["content"][0]["text"])
            terms=converted["values"]
            amount=sum(terms)
            lo,hi=read(work/"settings.json")["band"]
            report.write_text(json.dumps(dict(terms=terms,amount=amount,decision="release" if lo<=amount<=hi else "hold",
                                              evidence=["settings.json","records.json"])))
            independent=json.loads(cli(PACK/"pack.py","grade",tid,report))
            assert converted["unit"]=="L/s" and converted["factor"]==1000 and independent["pass"]
            outcomes[tid]=dict(package_sha256=t["sha256"],fixtures=tests,native_call_input_m3_s=values,
                               native_reply=converted,reconstructed_report=read(report),native_report_grade=independent)
    print(json.dumps(dict(level="offline public dispatch + host-derived annular areas + registered tool + frozen grade",
                          model_requests=0,node_jobs=0,plugin_sha256=sha(HERE/"measurement-audit.mjs"),
                          profile_entry_sha256=sha(HERE/"start.py"),tasks=outcomes),indent=2))

if __name__=="__main__":
    main()

