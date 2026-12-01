"""Standalone EAS plot; reads existing paired scores without regrading."""
from analyze import *

def main():
    stats=read(HERE/'statistics.json')['correlations']
    fig,axes=plt.subplots(1,3,figsize=(7.1,2.75))
    for ax,j in zip(axes,['gpt_sol','deepseek_flash','dual_mean']):
        pts=collections.Counter((r['human']['EAS_arith'],r[j]['EAS_arith']) for r in ROWS)
        x=np.linspace(0,100,201)
        ax.fill_between(x,np.maximum(0,x-5),np.minimum(100,x+5),color='#dddddd',alpha=.6)
        ax.plot(x,x,'--',color='#666666',lw=.8)
        ax.scatter([p[0] for p in pts],[p[1] for p in pts],s=[12+10*n for n in pts.values()],color=COLORS[j],alpha=.7,edgecolors='white',linewidths=.3)
        v=stats['human__'+j]['EAS_arith']
        ax.text(.04,.96,f"ρ={v['spearman']:.3f}\nMAE={v['mae']:.2f}\n偏差={v['bias']:+.2f}",transform=ax.transAxes,va='top',fontsize=7)
        ax.set(xlim=(-4,104),ylim=(-4,104),xlabel='人工 EAS',ylabel='裁判 EAS',title=NAMES[j]+'（n=60）',xticks=[0,25,50,75,100],yticks=[0,25,50,75,100])
        ax.set_aspect('equal');ax.grid(alpha=.15)
    save(fig,'fig06_eas_human_vs_judge')

if __name__=='__main__':main()
