"""Keep original native bytes locally and lossless remote archives, within disk budget."""
from pathlib import Path
from datetime import datetime,timezone
import json,shlex,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[1];GROUP='20261025-basic-r5-v3'
OUT=ROOT/'references/review/round5/monitor';OUT.mkdir(parents=True,exist_ok=True)
def command(argv,log):
    with log.open('w',encoding='utf8') as f:
        r=subprocess.run(argv,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError(str(argv)+' -> '+str(r.returncode)+' see '+str(log))
def main():
    code="from pathlib import Path;import json; r=Path('/home/agent/principia/benchmark-build/continuation-"+GROUP+"');s=json.loads((r/'queue-state.json').read_text());s['ended_cases']=[p.name.removesuffix('-run.json') for p in r.glob('*-run.json') if json.loads(p.read_text()).get('completed_utc')];print(json.dumps(s))"
    synced=set();archived=set();start=time.monotonic();deadline=start+16000
    while time.monotonic()<deadline:
        p=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=15','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code])],capture_output=True,text=True)
        if p.returncode:
            (OUT/'ssh-last-error.txt').write_text(p.stderr,encoding='utf8');time.sleep(20);continue
        state=json.loads(p.stdout);(OUT/'latest-state.json').write_text(json.dumps(state,indent=2)+'\n',encoding='utf8')
        ended=set(state['ended_cases']);new=ended-synced
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        if new:
            command([sys.executable,'tools/sync_reference_runs.py','--group',GROUP],OUT/(stamp+'-sync.log'))
            # Export contains the newly ended cases, plus any that ended while
            # exporting. Only cases explicitly observed as ended are offloaded.
            command([sys.executable,'tools/offload_round5_new_cases.py','--group',GROUP,'--cases',*sorted(new)],OUT/(stamp+'-offload.log'))
            synced|=new;archived|=new
            command([sys.executable,'tools/round5_analyze_basic.py'],OUT/(stamp+'-analysis.log'))
            print(json.dumps({'utc':stamp,'newly_synced':sorted(new),'synced':len(synced),'pending':len(state['pending']),'free_before':state['free_disk_bytes']}),flush=True)
        if not state['pending'] and not state['active']:
            print('queue ended',flush=True);return
        if state['stop_new_jobs_reason']=='queue_wall_budget_exhausted' and not state['active']:
            print('queue budget ended; pending retained',flush=True);return
        time.sleep(20)
    raise RuntimeError('monitor_wall_budget_exhausted')
if __name__=='__main__':main()
