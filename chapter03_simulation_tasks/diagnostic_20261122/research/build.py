"""Freeze developer regressions using the existing dispatch and grading contract."""
import hashlib
import json
import shutil
from pathlib import Path
from zipfile import ZipFile,ZipInfo

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT.parent/"expansion_20261121"

def encode(obj):
    return (json.dumps(obj,sort_keys=True,indent=2)+"\n").encode()

def write(path,obj):
    with path.open("xb") as stream:
        stream.write(encode(obj))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    old={t["id"]:t for t in json.loads((OLD/"READY.json").read_bytes())["tasks"]}
    tasks=[]
    expected={}
    def add(tid,source,rows,settings,terms,n,decision):
        base=old[source]
        archive=ROOT/"packages"/(tid+".zip")
        with ZipFile(OLD/base["archive"]) as z:
            data={name:json.loads(z.read(name)) for name in z.namelist()}
        if tid==source:
            shutil.copyfile(OLD/base["archive"],archive)
        else:
            data["task.json"]["id"]=tid
            data["records.json"]=rows
            data["settings.json"]=settings
            with ZipFile(archive,"x") as z:
                for k,v in data.items():
                    z.writestr(ZipInfo(k,(2026,11,22,0,0,0)),encode(v))
        tasks.append(dict(id=tid,archive="packages/"+archive.name,sha256=sha(archive),family=base["family"],
                          stratum=base["stratum"],source=source,source_sha256=base["sha256"],split="development",
                          exposure="previously_dispatched_exact" if tid==source else "new_variant_exposed_family"))
        expected[tid]=dict(amount=n,terms=terms,decision=decision,evidence=["settings.json","records.json"])
    with ZipFile(OLD/old["C3X15"]["archive"]) as z:
        r=json.loads(z.read("records.json"))
        s=json.loads(z.read("settings.json"))
    add("C3X15","C3X15",None,None,[8,2,0,0],0,"release")
    add("C3D01","C3X15",[r[1],r[0],r[2],r[3]],s,[4,6,0,0],0,"release")
    units=[dict(direction=d,delta=v,unit=u,accepted=True) for d,v,u in
           [("IN",500,"mL"),("OUT",500,"mL"),("IN",2,"L")]]
    add("C3D02","C3X22",units,dict(initial_L=8,final_L=10,band=[0,0]),[0.5,-0.5,2],0,"release")
    events=[("J",1,"WRITE",1),("J",2,"WRITE",1),("J",2,"WRITE",2),("J",1,"DONE",3),("J",2,"WRITE",1),("K",3,"DONE",4)]
    rows=[dict(job=j,attempt=a,event=e,time_s=t) for j,a,e,t in events]
    add("C3D03","C3X19",rows,dict(job="J",band=[2,9]),[0,1,1,0,0,0],2,"hold")
    write(ROOT/"research/reference.json",expected)
    files=["pack.py","families.py","research/build.py","research/reference.json"]
    write(ROOT/"READY.json",dict(version="1.0.0",frozen=True,chapter=3,task_count=len(tasks),family_count=3,tasks=tasks,
          judge_sha256={k:sha(ROOT/k) for k in ["pack.py","families.py"]},sha256={k:sha(ROOT/k) for k in files}))
if __name__=="__main__":
    main()

