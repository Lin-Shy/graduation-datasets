"""Internal numerical-diagnostic plots only; not Agent or thesis results."""
from pathlib import Path
import csv,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
out=ROOT/'references/review/round6';data=load(out/'C4-thermal-controls.json');fig,axes=plt.subplots(2,2,figsize=(12,8))
for i,ax in enumerate(axes.flat):
    if i==0:
        for r in data['runs']:
            if r['case'].endswith('early-native') or r['case'].endswith('early-noEnergyReset'):
                s=r['actual_saved_conserved_energy'];ax.plot([x['time_s']*1e9 for x in s],[x['domain_total_conserved_energy_J']/1e6 for x in s],marker='o',label='Native' if r['case'].endswith('early-native') else 'No reset: nonphysical control')
        ax.set(xlabel='Time (ns)',ylabel='Domain conserved total energy (MJ)',title='Early saved native fields')
    else:
        for mode,label in [('observe','Native (observed)'),('noEnergyReset','No reset: nonphysical control')]:
            p=ROOT/'references/runs/20261027-thermo-r6'/('B02-1-full-'+mode+'-pressure.csv')
            with p.open() as f:rows=[r for r in csv.DictReader(f) if r['sensor_id']=='P'+str(i)]
            ax.plot([float(r['time_s'])*1e3 for r in rows],[float(r['overpressure_pa'])/1e6 for r in rows],label=label)
        ax.set(xlabel='Time (ms)',ylabel='Gauge static pressure (MPa)',title='B02-1 P'+str(i)+' / original1.5ms window')
    ax.grid(alpha=.25);ax.legend(fontsize=7)
fig.suptitle('C4 mechanism diagnostics / original Gold retained / no alternative model accepted',fontsize=11)
fig.tight_layout();fig.savefig(out/'C4-native-diagnostics.png',dpi=150);plt.close(fig)
print('saved internal native diagnostic plot')
