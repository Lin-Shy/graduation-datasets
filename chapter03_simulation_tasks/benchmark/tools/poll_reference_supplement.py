"""Read an actual service/process handle and recent native evidence; never restart."""
import argparse,datetime,json,os,re,subprocess
from pathlib import Path

p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);p.add_argument('--unit',required=True);a=p.parse_args()
props=subprocess.run(['systemctl','show',a.unit,'-p','ActiveState','-p','SubState','-p','ExecMainStatus','-p','MainPID'],capture_output=True,text=True,check=True).stdout
service=dict(line.split('=',1) for line in props.splitlines() if '=' in line)
main_pid=int(service.get('MainPID','0'));main_exists=main_pid>0 and Path('/proc',str(main_pid)).exists()
runfile=a.package/'run.json';receipt=json.loads(runfile.read_text()) if runfile.exists() else None
logs=sorted(a.package.glob('*-mpirun.log'));latest={}
if logs:
    with logs[-1].open('rb') as f:
        f.seek(max(0,logs[-1].stat().st_size-65536));text=f.read().decode(errors='replace')
    times=re.findall(r'^Time = ([-+\deE.]+)',text,re.M);temperatures=re.findall(r'max\(T\):\s*([-+\deE.]+), min\(T\):\s*([-+\deE.]+)',text)
    latest={'log':str(logs[-1]),'latest_started_time_s':float(times[-1]) if times else None,
      'latest_T_min_K':float(temperatures[-1][1]) if temperatures else None,
      'latest_T_max_K':float(temperatures[-1][0]) if temperatures else None}
processes=[]
for entry in Path('/proc').iterdir():
    if not entry.name.isdigit():continue
    try:
        if entry.stat().st_uid!=os.getuid():continue
        cmd=(entry/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
        if 'blastFoam' in cmd and str((entry/'cwd').resolve()).startswith(str(a.package.resolve())):
            processes.append({'pid':int(entry.name),'command':cmd})
    except (FileNotFoundError,PermissionError,ProcessLookupError):continue
initial=a.package/'source_initialization.json'
result={'observed_at_UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'package':str(a.package),'unit':a.unit,
 'service':service,'service_main_process_exists':main_exists,'verified_live':service.get('ActiveState')=='active' and main_exists,
 'native_processes':processes,'latest_native':latest,
 'receipt':receipt,'source_initialization':json.loads(initial.read_text()) if initial.exists() else None}
print(json.dumps(result,indent=2))
