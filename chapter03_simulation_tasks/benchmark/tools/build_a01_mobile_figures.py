"""Readable narrow-screen versions of the static A01 scientific figures."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'case_reviews/A01/evidence'
plt.rcParams.update({'font.size':10})
d=json.loads((E/'comparison_and_findings.json').read_text())
fig,ax=plt.subplots(figsize=(3.4,2.8),layout='constrained')
v=[r['grid_relative_difference_percent_coarse_denominator'] for r in d['rows']]
ax.barh(['P1','P2','P3'],v,color='#367A9C',height=.55)
for i,x in enumerate(v):ax.text(x+25,i,f'{x:.2f}%',va='center')
ax.invert_yaxis();ax.set_xlim(0,1550);ax.set_xticks([0,500,1000,1500]);ax.set_xlabel('Grid relative difference (%)')
ax.spines[['top','right']].set_visible(False)
fig.savefig(E/'grid-relative-differences-mobile.png',dpi=150);plt.close(fig)

fig,ax=plt.subplots(figsize=(3.4,2.9),layout='constrained')
ax.add_patch(Rectangle((-.6,-.5),2,1,fill=False,edgecolor='#687887'))
for i,(lo,hi) in enumerate(d['geometry']['obstacles_m']):
    ax.add_patch(Rectangle(lo[:2],hi[0]-lo[0],hi[1]-lo[1],color='#CED8DF'))
    ax.text((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,chr(65+i),ha='center',va='center')
ax.add_patch(Circle((0,0),.075,color='#D98A43'))
ax.text(0,.16,'C4',ha='center')
for r in d['rows']:
    x,y,z=r['position_m'];ax.plot(x,y,'o',color='#367A9C');ax.text(x+.015,y-.11,r['sensor_id'])
ax.set_aspect('equal');ax.set_xlim(-.65,1.45);ax.set_ylim(-.55,.55)
ax.set_xticks([-.5,0,.5,1]);ax.set_yticks([-.5,0,.5]);ax.set_xlabel('x (m)');ax.set_ylabel('y (m)')
fig.savefig(E/'geometry-and-probes-mobile.png',dpi=150);plt.close(fig)

a=np.loadtxt(ROOT/'references/runs/20261022-conservative/A01/postProcessing/probes/0/p')
b=np.loadtxt(E/'fine_native_merged_absolute_pressure.csv',delimiter=',',skiprows=1)
fig,axs=plt.subplots(3,1,figsize=(3.4,8.4),layout='constrained')
for i,ax in enumerate(axs):
    ax.plot(a[:,0]*1000,(a[:,i+1]-101298)/1e6,lw=1,color='#367A9C',label='0.050 m')
    ax.plot(b[:,0]*1000,(b[:,i+1]-101298)/1e6,lw=1,color='#C46C35',label='0.025 m')
    ax.set_title(f'P{i+1}');ax.set_ylabel('Overpressure (MPa)');ax.set_xlim(0,1.5);ax.set_xticks([0,.5,1,1.5])
    ax.grid(alpha=.17)
    if i==0:ax.legend(loc='upper right',fontsize=9)
axs[-1].set_xlabel('Numerical time (ms)')
fig.savefig(E/'native-pressure-curves-mobile.png',dpi=150);plt.close(fig)
