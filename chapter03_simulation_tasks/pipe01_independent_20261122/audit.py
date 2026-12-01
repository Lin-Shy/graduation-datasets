"""Independent numerical and provenance checks on PIPE-01 submitted ZIPs and node archives."""
import csv,hashlib,io,json,math,sys,tarfile
from pathlib import Path
from zipfile import ZipFile
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
DSH=ROOT/"graduation-experiment-results/chapter3_end_to_end_evaluation/dsh"
TASK=ROOT/"PrincipiaBlastFoam-DSH/experiments/end2end/integrated_dev/pipe_flow/TASK.md"
ROUNDS=("pipe_flow_20261120","pipe_flow_round2_20261120","pipe_flow_admission_20261120","pipe_flow_paired_100_20261122")
def digest(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def numcheck(raw,case):
    points=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    radii=[float(x["r_m"]) for x in points];u=[float(x["u_m_s"]) for x in points]
    assert len(points)==65 and all(math.isfinite(v) for v in u)
    assert all(abs(r-.01*i/64)<1e-14 for i,r in enumerate(radii)) and radii==[row[0] for row in case["rows"]]
    # Use the sealed tridiagonal coefficients in an independent dense linear solve.
    arr=np.array(case["rows"],dtype=float)
    matrix=np.diag(arr[:,2])+np.diag(arr[1:,1],-1)+np.diag(arr[:-1,3],1)
    solved=np.linalg.solve(matrix,arr[:,4])
    diff=max(abs(v-w) for v,w in zip(solved,u))
    assert np.allclose(solved,u,rtol=1e-9,atol=1e-10)
    q=math.pi*math.fsum((b-a)*(a*x+b*y) for a,b,x,y in zip(radii,radii[1:],u,u[1:]))
    exact_q=math.pi*.8*.01**4/(8*.001)
    error=max(abs(v-.8*(.01**2-r*r)/(4*.001)) for r,v in zip(radii,u))
    return dict(center_m_s=u[0],max_velocity_absolute_error=error,trap_flow_m3_s=q,analytic_flow_m3_s=exact_q,
                trap_flow_relative_error=abs(q/exact_q-1),dense_solve_max_diff=float(diff),velocity_pass=error<=.0001)
def verify(folder):
    sealed=read(folder/"sealed.json");archive=folder/"submission.zip";assert digest(archive.read_bytes())==sealed["archive_sha256"]
    with ZipFile(archive) as z: members={n:z.read(n) for n in z.namelist() if not n.endswith("/")}
    assert sealed["files"]=={k:digest(v) for k,v in members.items()}
    byname={Path(k).name:v for k,v in members.items()}
    assert len(members)==len(byname)
    outputs=dict(run=folder.parent.name,arm=folder.name,submission=archive.relative_to(ROOT).as_posix(),
                 sha256=sealed["archive_sha256"],files=list(members),requests=sealed["requests"],
                 node=None,numerical_pass=False,profile_delivered="profile.csv" in byname,
                 readme=any(k.lower().startswith("readme") for k in byname))
    review=folder/"review.json"
    if review.exists(): outputs["research_verdict"]=read(review).get("verdict")
    operator=folder/"operator"
    verified=operator/"verified.json"
    if not verified.exists():return outputs
    receipt=read(verified); job=receipt["job_id"]; col=read(operator/"collection_receipt.json")
    assert col["job_id"]==read(operator/"job_receipt.json")["job_id"]==job
    recorded=read(operator/"input/case.json")
    assert digest((operator/"input/case.json").read_bytes())==receipt["case_sha256"]
    assert receipt["archive_sha256"]==col["archive_sha256"]==digest((operator/"collected.tar").read_bytes())
    assert receipt["scheduler"]=="COMPLETED" and str(receipt["nodes"])=="1"
    states=(operator/"status.jsonl").read_text(encoding="utf-8")
    assert job in states and "COMPLETED" in states and "0:0" in states
    with tarfile.open(operator/"collected.tar") as tar:
        def take(k):return tar.extractfile("./"+k).read()
        native=take("profile.csv")
        assert take("logs/pipeline.exit").strip()==b"0" and take("logs/allocated_job_id.txt").decode().strip()==job
        assert take("logs/allocated_host.txt").decode().strip()==receipt["host"]
    assert digest(native)==receipt["profile_sha256"]
    check=numcheck(native,recorded);outputs["node"]=dict(job_id=job,receipt_sha256=digest(verified.read_bytes()),**check)
    outputs["matrix_matches"]=json.loads(byname["case.json"].decode("utf-8-sig"))==recorded if "case.json" in byname else False
    if "profile.csv" not in byname:return outputs
    assert byname["profile.csv"]==native
    outputs["receipt_matches"]=any(json.loads(v.decode("utf-8-sig"))==receipt for k,v in byname.items() if "receipt" in k.lower() and k.endswith(".json"))
    if "summary.json" in byname:
        summary=json.loads(byname["summary.json"].decode("utf-8-sig"))
        error=abs(summary["flow_m3_s"]/check["analytic_flow_m3_s"]-1)
        outputs.update(summary_flow_relative_error=error,summary_center_m_s=summary["center_m_s"],
                       numerical_pass=check["velocity_pass"] and error<=.01 and abs(summary["center_m_s"]-check["center_m_s"])<=1e-8)
    return outputs
def main():
    rows=[verify(p.parent) for name in ROUNDS for p in sorted((DSH/name).glob("*/sealed.json"))]
    jobs=[r["node"]["job_id"] for r in rows if r["node"]]
    assert len(set(jobs))==len(jobs)
    print(json.dumps(dict(task_sha256=digest(TASK.read_bytes()),velocity_tolerance_m_s=.0001,flow_relative_tolerance=.01,
                          expected_center_m_s=.02,expected_flow_m3_s=math.pi*.8*.01**4/(8*.001),maintenance_model_calls=0,
                          node_jobs_submitted_by_maintenance=0,rows=rows),indent=2))
if __name__=="__main__":main()

