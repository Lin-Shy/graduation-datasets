"""Render actual native pressure histories and hash-bound pending review packets."""
from pathlib import Path
import csv
import math
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from evaluator.task_loader import tasks,load,dump,sha256
from tools.update_construction_progress import KNOWN

for task in tasks():
    tid=task['id'];group=KNOWN.get(tid)
    if not group:continue
    root=ROOT/'references/runs'/group;audit=root/(tid+'-audit.json');path=root/(tid+'-pressure.csv')
    if not audit.exists() or not load(audit)['engineering_checks_passed']:continue
    with path.open(newline='',encoding='utf8') as handle:rows=list(csv.DictReader(handle))
    sensors=sorted({r['sensor_id'] for r in rows});columns=2;lines=math.ceil(len(sensors)/columns)
    fig,axes=plt.subplots(lines,columns,figsize=(11,3.15*lines),squeeze=False)
    dependencies=[audit,path,root/(tid+'-build.json'),root/(tid+'-run.json')]
    refined=None
    fine_roots=[root]
    if tid=='B01-1':fine_roots.append(ROOT/'references/runs/20261022-freefield-recovery')
    if tid=='A01':fine_roots.append(ROOT/'references/runs/20261022-a01-recovery')
    for fine_root in fine_roots:
        fine=fine_root/(tid+'-fine-pressure.csv');fine_audit=fine_root/(tid+'-fine-audit.json')
        if not fine.exists() or not fine_audit.exists() or not load(fine_audit)['engineering_checks_passed']:continue
        comparison=fine_root/(tid+'-fine-comparison.json')
        if comparison.exists():
            with fine.open(newline='',encoding='utf8') as f:refined=list(csv.DictReader(f))
            dependencies.extend([fine,fine_audit,comparison])
            for suffix in ('-build.json','-run.json','-restart-origin.json'):
                proof=fine_root/(tid+'-fine'+suffix)
                if proof.exists():dependencies.append(proof)
            break
    for ax,sid in zip(axes.flat,sensors):
        values=[r for r in rows if r['sensor_id']==sid]
        ax.plot([float(r['time_s'])*1000 for r in values],[float(r['overpressure_pa'])/1e6 for r in values],lw=.9,label='Candidate native samples')
        if refined:
            values=[r for r in refined if r['sensor_id']==sid]
            ax.plot([float(r['time_s'])*1000 for r in values],[float(r['overpressure_pa'])/1e6 for r in values],lw=.8,alpha=.8,label='Fine native samples')
        ax.set(title=sid,xlabel='Simulation time (ms)',ylabel='Overpressure (MPa)');ax.grid(alpha=.25);ax.legend(fontsize=8)
    for ax in list(axes.flat)[len(sensors):]:ax.set_visible(False)
    fig.suptitle(tid+' - numerical reference candidate; scientific review pending',fontsize=12)
    fig.tight_layout(rect=(0,0,1,.96));output=ROOT/'references/review'/tid;output.mkdir(parents=True,exist_ok=True)
    fig.savefig(output/'pressure_histories.pdf');fig.savefig(output/'pressure_histories.png',dpi=135);plt.close(fig)
    proofs=[]
    for suffix in ('-physics.json','-wedge-physics.json','-two-charge-physics.json','-repeat-comparison.json','-fine-comparison.json'):
        p=root/(tid+suffix)
        if p.exists():dependencies.append(p);proofs.append(p.relative_to(ROOT).as_posix())
    dump(output/'review.json',{'task_id':tid,'review_status':'pending','reviewer':None,'approved_at':None,
        'case_condition_id':load(root/(tid+'-build.json'))['condition_id'],
        'files':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in dependencies],
        'diagnostics':proofs,'plots':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in sorted(output.glob('pressure_histories.*'))],
        'required_review':['physical/source/geometry fidelity','source-volume and field bounds','actual mesh and observation mapping',
            'spatial/time/domain sensitivity','repeatability','frozen scoring thresholds with uncertainty basis','isolation and executable scoring controls'],
        'warning':'Plots are derived from actual solver outputs; no experiment overlay without calibration and condition matching. This packet is not approval.'})
    print('pending review packet:',tid)
