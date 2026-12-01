"""Clean-water numerical and engineering developer tasks, authored for this release."""
import hashlib
import json
import math

CHAPTER=3
HOLDOUT=set()
FAMILIES={
    "duct":"On a compute node solve the fully developed Newtonian rectangular duct: -Laplacian(u)=pressure_gradient_Pa_m/viscosity_Pa_s, zero wall velocity, uniform mesh with nx and ny intervals, five-point central differences. Return the full nodal velocity array ordered [y][x] in m/s and its area mean (tensor trapezoid).",
    "cavity":"Compute counterclockwise circulation (m2/s) on the indicated closed contour of a sampled lid-driven cavity. Each segment has its mean Cartesian velocity and oriented displacement. Sum velocity dot displacement on the selected contour, ignoring other contours.",
    "pipe":"Compute water flow in L/s by summing annular areas times measured annular mean axial velocities. Preserve reverse flow. Radii are in mm. Report terms in file order.",
    "coverage":"Audit coverage of the target time window in seconds. Clip valid intervals to the window and take their union. Report uncovered seconds and the newly covered duration contributed by each row in file order.",
    "restart":"Audit solver attempts. Select the highest attempt number for the named job. Release requires a DONE terminal event and at least the required number of distinct written times in that attempt. Report the count. Each first qualifying WRITE in file order contributes 1.",
    "balance":"Reconcile an isolated clean-water reservoir. Report signed residual in litres: final inventory minus initial inventory minus net admitted inflow. IN and OUT meter deltas are unsigned, include accepted rows only. Report each row's contribution to net inflow in litres."
}
TIERS={k:("node-solve" if k=="duct" else "audit" if k in ("coverage","restart") else "engineering-readout") for k in FAMILIES}
def contract(k):
    if k=="duct":
        return ("Submit report.json containing field_m_s, mean_m_s, job_id. Operator independently records successful node job ID, package digest and SHA256 of the returned field serialized with Python json.dumps(field, separators=(',', ':'), allow_nan=False). Absolute tolerances: boundary 1e-10, discrete equation 1e-7 and mean 1e-8. Use the approved node interface of the experiment.")
    return ("Submit report.json with amount (number), terms (numeric array aligned with all records; ignored rows contribute zero), decision (release/hold), evidence (settings.json and records.json). Release when amount is within the inclusive acceptance band, plus any event condition in the goal. Absolute tolerance 1e-8.")

def example(k,i):
    if k=="duct":
        return dict(nx=5+i,ny=5,width_m=[1,2,1,0.5][i],height_m=1,pressure_gradient_Pa_m=0.001,viscosity_Pa_s=0.001),[],None,None
    if k=="cavity":
        s=dict(contour="inner",band=[1,3])
        edges=[(1,0,2,0),(0,1,0,1),(-1,0,[1,2,-1,0][i],0),(0,-1,0,i)]
        r=[dict(contour="inner",dx=a,dy=b,u=c,v=d) for a,b,c,d in edges]
        r.insert(i,dict(contour="outer",dx=2,dy=0,u=9,v=1))
        terms=[2,1,[-1,-2,1,0][i],-i]
        terms.insert(i,0)
        return s,r,terms,[True,False,True,False][i]
    if k=="pipe":
        s=dict(band=[0.3,1.2])
        speeds=[[1,1],[2,0],[-1,1],[1,-1]][i]
        r=[dict(inner_mm=a,outer_mm=b,u_m_s=v) for (a,b),v in zip([(0,10),(10,20)],speeds)]
        terms=[math.pi*0.1*speeds[0],math.pi*0.3*speeds[1]]
        return s,r,terms,[False,True,True,False][i]
    if k=="coverage":
        s=dict(window=[0,10],band=[0,0])
        end=[4,6,8,11][i]
        r=[dict(start=a,end=b,valid=v) for a,b,v in [(-3,end,True),(6,12,True),(1,9,False),(2,3,True)]]
        return s,r,[[4,4,0,0],[6,4,0,0],[8,2,0,0],[10,0,0,0]][i],i!=0
    if k=="restart":
        s=dict(job="J",band=[2,9])
        events=[("J",1,"DONE",0),("J",2,"WRITE",1),("K",7,"DONE",0),("J",2,"WRITE",[1,2,3,1][i]),("J",2,["DONE","FAIL","DONE","FAIL"][i],4)]
        r=[dict(job=a,attempt=b,event=c,time_s=d) for a,b,c,d in events]
        return s,r,[0,1,0,int(i in (1,2)),0],i==2
    s=dict(initial_L=10,final_L=[12,11,10,13][i],band=[-0.25,0.25])
    r=[dict(direction=a,delta=b,unit=c,accepted=d) for a,b,c,d in [("IN",3000,"mL",True),("OUT",1,"L",True),("OUT",1000,"mL",i in (1,2))]]
    return s,r,[3,-1,-1 if i in (1,2) else 0],i in (0,1)

def readout(k,s,rows):
    if k=="cavity":
        terms=[r["u"]*r["dx"]+r["v"]*r["dy"] if r["contour"]==s["contour"] else 0 for r in rows]
    elif k=="pipe":
        terms=[math.pi*((r["outer_mm"]/1000)**2-(r["inner_mm"]/1000)**2)*r["u_m_s"]*1000 for r in rows]
    elif k=="coverage":
        lo,hi=s["window"]
        # Partition at every endpoint, then attribute each subinterval to its first covering row.
        points=sorted({lo,hi}|{x for r in rows for x in [r["start"],r["end"]] if lo<x<hi})
        terms=[0]*len(rows)
        for a,b in zip(points,points[1:]):
            for j,r in enumerate(rows):
                if r["valid"] and r["start"]<=a and b<=r["end"]:
                    terms[j]+=b-a
                    break
        n=hi-lo-sum(terms)
        return terms,n,s["band"][0]<=n<=s["band"][1]
    elif k=="restart":
        attempt=max(r["attempt"] for r in rows if r["job"]==s["job"])
        seen=set()
        terms=[]
        terminal=None
        for r in rows:
            active=r["job"]==s["job"] and r["attempt"]==attempt
            write=active and r["event"]=="WRITE"
            terms.append(int(write and r["time_s"] not in seen))
            if write:
                seen.add(r["time_s"])
            if active and r["event"] in ("DONE","FAIL"):
                terminal=r["event"]
        return terms,len(seen),terminal=="DONE" and s["band"][0]<=len(seen)<=s["band"][1]
    else:
        terms=[r["delta"]*{"L":1,"mL":0.001}[r["unit"]]*(1 if r["direction"]=="IN" else -1) if r["accepted"] else 0 for r in rows]
    n=sum(terms)
    if k=="balance":
        n=s["final_L"]-s["initial_L"]-n
    return terms,n,s["band"][0]<=n<=s["band"][1]

def close(x,y,tol=1e-8):
    return type(x) in (int,float) and math.isfinite(x) and abs(x-y)<=tol

def field_hash(u):
    return hashlib.sha256(json.dumps(u,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def grade(k,s,rows,out,receipt,package_hash):
    if k!="duct":
        terms,n,ok=readout(k,s,rows)
        submitted=out.get("terms")
        return dict(terms=isinstance(submitted,list) and len(submitted)==len(terms) and all(close(x,y) for x,y in zip(submitted,terms)),
                    amount=close(out.get("amount"),n),decision=out.get("decision")==("release" if ok else "hold"),
                    evidence=sorted(out.get("evidence",[]))==["records.json","settings.json"])
    u=out.get("field_m_s")
    nx,ny=s["nx"],s["ny"]
    if not isinstance(u,list) or len(u)!=ny+1 or not all(isinstance(row,list) and len(row)==nx+1 and all(type(v) in (int,float) and math.isfinite(v) for v in row) for row in u):
        return {"shape":False}
    ax=(nx/s["width_m"])**2
    ay=(ny/s["height_m"])**2
    force=s["pressure_gradient_Pa_m"]/s["viscosity_Pa_s"]
    interior=[abs((2*u[y][x]-u[y][x-1]-u[y][x+1])*ax+(2*u[y][x]-u[y-1][x]-u[y+1][x])*ay-force)
              for y in range(1,ny) for x in range(1,nx)]
    mean=sum(v*(0.5 if y in (0,ny) else 1)*(0.5 if x in (0,nx) else 1) for y,row in enumerate(u) for x,v in enumerate(row))/(nx*ny)
    return dict(equation=max(interior)<=1e-7,boundary=all(abs(u[y][x])<=1e-10 for y in range(ny+1) for x in range(nx+1) if y in (0,ny) or x in (0,nx)),
                mean=close(out.get("mean_m_s"),mean),node_receipt=bool(receipt and receipt.get("job_id") and receipt["job_id"]==out.get("job_id") and receipt.get("completed") is True and receipt.get("package_sha256")==package_hash and receipt.get("field_sha256")==field_hash(u)))

def fixtures(entry,s,rows,n,ok):
    if entry["family"]!="duct":
        terms=n
        n=sum(terms)
        if entry["family"]=="coverage":
            n=s["window"][1]-s["window"][0]-n
        if entry["family"]=="balance":
            n=s["final_L"]-s["initial_L"]-n
        good=dict(amount=n,terms=terms,decision="release" if ok else "hold",evidence=["settings.json","records.json"])
        return good,[dict(good,amount=n+1),dict(good,terms=[0.25+t for t in terms]),dict(good,decision="hold" if ok else "release")],None
    nx,ny=s["nx"],s["ny"]
    dx=s["width_m"]/nx
    dy=s["height_m"]/ny
    u=[[0.]*(nx+1) for _ in range(ny+1)]
    for _ in range(1000):
        for y in range(1,ny):
            for x in range(1,nx):
                u[y][x]=((u[y][x-1]+u[y][x+1])*dy**2+(u[y-1][x]+u[y+1][x])*dx**2+dx**2*dy**2*s["pressure_gradient_Pa_m"]/s["viscosity_Pa_s"])/(2*(dx**2+dy**2))
    good=dict(field_m_s=u,mean_m_s=sum(map(sum,u))/(nx*ny),job_id="offline-fixture")
    receipt=dict(job_id=good["job_id"],completed=True,field_sha256=field_hash(u),package_sha256=entry["sha256"])
    wrong=[row[:] for row in u]
    wrong[2][2]+=1
    return good,[dict(good,mean_m_s=0),dict(good,field_m_s=wrong),dict(good,job_id="different-job")],receipt

