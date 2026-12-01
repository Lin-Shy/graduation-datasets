"""Recalculate A01 from native traces; keep grid differences separate from accuracy."""
import csv
import hashlib
import json
import math
import shutil
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle, Circle
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'case_reviews/A01'
COARSE = ROOT / 'references/runs/20261022-conservative'
FINE = ROOT / 'references/runs/20261022-a01-recovery'
FONT = FontProperties(fname='C:/Windows/Fonts/msyh.ttc')


def load(p):
    return json.loads(p.read_text(encoding='utf-8'))


def save(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def native(p):
    return np.loadtxt(p, comments='#', ndmin=2)


def verify_csv(p, a):
    rows=list(csv.DictReader(p.open(encoding='utf-8-sig')))
    for i in range(3):
        r=[r for r in rows if r['sensor_id']==f'P{i+1}']
        assert len(r)==len(a)
        assert np.array_equal(np.array([float(x['time_s']) for x in r]),a[:,0])
        assert np.allclose(np.array([float(x['overpressure_pa']) for x in r]),a[:,i+1]-101298,rtol=1e-12,atol=1e-7)


def main():
    e=OUT/'evidence';e.mkdir(parents=True,exist_ok=True)
    t=load(ROOT/'tasks/A01/task.yaml')['agent_input']['target_conditions']
    comparison=load(ROOT/'references/review/round3-numerical/A01-coarse-fine.json')
    for r in comparison['files']:
        assert sha(ROOT/r['path'])==r['sha256']
    coarse=native(COARSE/'A01/postProcessing/probes/0/p')
    repeat=native(COARSE/'A01-repeat/postProcessing/probes/0/p')
    old=native(FINE/'A01-fine/restart_history/previous-probes-p')
    resumed=native(FINE/'A01-fine/postProcessing/probes/0.0009/p')
    fine=np.vstack([old[old[:,0]<=.0009],resumed[resumed[:,0]>.0009]])
    for a in [coarse,repeat,fine]:
        assert a[0,0]==0 and a[-1,0]==.0015
        assert (np.diff(a[:,0])>0).all() and np.isfinite(a).all()
        assert np.array_equal(a[0,1:],np.full(3,101298))
    assert np.array_equal(coarse,repeat)
    assert sha(COARSE/'A01-pressure.csv')==sha(COARSE/'A01-repeat-pressure.csv')
    verify_csv(COARSE/'A01-pressure.csv',coarse)
    verify_csv(FINE/'A01-fine-pressure.csv',fine)
    join=old[old[:,0]==.0009]
    assert len(join)==1 and np.array_equal(join[0],resumed[0])
    rows=[]
    for i in range(3):
        cp=coarse[:,i+1]-101298;fp=fine[:,i+1]-101298
        c=float(cp.max());f=float(fp.max());diag=100*abs(f-c)/abs(c)
        previous=comparison['sensors'][f'P{i+1}']
        assert c>0 and f>0
        assert math.isclose(c,previous['peak_reference_pa'],rel_tol=1e-12)
        assert math.isclose(f,previous['peak_comparison_pa'],rel_tol=1e-12)
        assert math.isclose(diag,previous['peak_ape_percent'],rel_tol=1e-12)
        rows.append({'sensor_id':f'P{i+1}','position_m':t['probes_m'][i],
          'coarse_peak_overpressure_pa':c,'fine_peak_overpressure_pa':f,
          'repeat_peak_overpressure_pa':float((repeat[:,i+1]-101298).max()),
          'independent_reference_peak_pa':None,'accuracy_ape_percent':None,
          'grid_relative_difference_percent_coarse_denominator':diag,
          'repeat_relative_difference_percent':0.,
          'coarse_peak_clock_s':float(coarse[cp.argmax(),0]),
          'fine_peak_clock_s':float(fine[fp.argmax(),0]),
          'diagnostic_arrival_difference_s':previous['arrival_difference_s'],
          'coarse_samples':len(coarse),'fine_merged_samples':len(fine)})
    audits={k:load(p) for k,p in [('coarse',COARSE/'A01-audit.json'),('repeat',COARSE/'A01-repeat-audit.json'),('fine',FINE/'A01-fine-audit.json')]}
    runs={k:load(p) for k,p in [('coarse',COARSE/'A01-run.json'),('repeat',COARSE/'A01-repeat-run.json'),('fine',FINE/'A01-fine-run.json')]}
    for k in audits:
        assert audits[k]['solver_completed'] and runs[k]['solver_completed']
    d={'task_id':'A01','date':'2026-11-05','status':'awaiting_whole_case_feedback',
       'technical_recommendation':'defer_no_qualified_independent_reference_and_large_grid_sensitivity',
       'reference_identity':'author-designed R0; generated numerical candidate, not validated Gold',
       'matching_experimental_publication':None,'independent_accuracy_reference_count':0,
       'accuracy_peak_mape_percent':None,'accuracy_band':None,
       'diagnostic_grid_mean_relative_difference_percent':float(np.mean([r['grid_relative_difference_percent_coarse_denominator'] for r in rows])),
       'diagnostic_grid_denominator':'coarse peak at same fixed sensor; retain historical direction; fine is not truth',
       'diagnostic_grid_threshold_applied':False,'repeat_mean_relative_difference_percent':0.,
       'original_sensor_count':3,'actual_prediction_count':3,'missing_prediction_count':0,
       'pressure_definition':'cellPoint sampled static absolute p minus fixed initial 101298 Pa',
       'window_s':[0,.0015],'time_zero':'numerical clock at initiation input; no experimental clock',
       'curve_shift_s':0,'curve_amplitude_fitted':False,
       'native_trace_checks':{'all3_native_csv_recomputed':True,'repeat_native_identical':True,
         'repeat_csv_bitwise_identical':True,'fine_checkpoint_s':.0009,
         'fine_join_duplicate_consistent':True,'fine_strictly_increasing_merged_times':True,
         'fine_merge_policy':'original<=0.0009; resumed>0.0009; no fitted clock shift'},
       'operator_solver_completion':{k:{'completed':v['solver_completed'],'end_s':v['observed_time_s'],'mesh_ok':v['mesh_ok'],'maximum_logged_Co':v['maximum_logged_courant'],
          'final_saved_T_min_K':v['fields']['T']['minimum'],'final_saved_T_max_K':v['fields']['T']['maximum']} for k,v in audits.items()},
       'solver_wall_s':{k:next(c['wall_seconds'] for c in r['commands'] if c['argv']==['blastFoam']) for k,r in runs.items()},
       'fine_recovery_budget_s':7200,'fine_timing_scope':'resumed solver only; excludes first interrupted attempt; not original 5400s task resource success',
       'task_agent_e2e_status':'not_run_no_agent_task_score','common_C4_model_risk_unresolved':True,
       'A01_direct_early_nonpositive_T_evidence':False,'full_RK_health_established':False,
       'initial_state':t['initial_state'],'geometry':{k:v for k,v in t['geometry'].items() if k!='axis_boundaries_m'},
       'source':t['source'],'rows':rows,'new_solver_runs':0,'solver_modifications':0,'model_calls':0}
    save(e/'comparison_and_findings.json',d)
    with (e/'comparison_all_3.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    np.savetxt(e/'fine_native_merged_absolute_pressure.csv',fine,delimiter=',',header='time_s,P1_absolute_Pa,P2_absolute_Pa,P3_absolute_Pa',comments='')

    fig,ax=plt.subplots(figsize=(8,3.4),layout='constrained')
    vals=[r['grid_relative_difference_percent_coarse_denominator'] for r in rows]
    ax.barh(['P1','P2','P3'],vals,color='#367A9C',height=.55)
    for i,v in enumerate(vals):ax.text(v+16,i,f'{v:.2f}%',va='center',fontsize=11)
    ax.invert_yaxis();ax.set_xlim(0,max(vals)*1.22)
    ax.set_xlabel('100 × |细网格峰值 - 粗网格峰值| / 粗网格峰值 (%)',fontproperties=FONT)
    ax.set_title('网格敏感性：均值 %.2f%%；不作为准确性MAPE'%d['diagnostic_grid_mean_relative_difference_percent'],fontproperties=FONT)
    ax.spines[['top','right']].set_visible(False);ax.grid(axis='x',alpha=.18);ax.set_axisbelow(True)
    fig.savefig(e/'grid-relative-differences.png',dpi=150);plt.close(fig)

    fig,axs=plt.subplots(3,1,figsize=(8,8),layout='constrained')
    for i,ax in enumerate(axs):
        ax.plot(coarse[:,0]*1000,(coarse[:,i+1]-101298)/1e6,color='#367A9C',lw=1,label='0.050 m')
        ax.plot(fine[:,0]*1000,(fine[:,i+1]-101298)/1e6,color='#C46C35',lw=1,label='0.025 m (recovered)')
        ax.axhline(0,color='#777777',lw=.6);ax.set_ylabel(f'P{i+1} (MPa)');ax.grid(alpha=.17);ax.set_xlim(0,1.5)
        ax.legend(loc='upper right',fontsize=9)
    axs[-1].set_xlabel('Numerical time (ms)')
    fig.suptitle('原生静压超压时程：无独立实验叠线；无拟合平移',fontproperties=FONT)
    fig.savefig(e/'native-pressure-curves.png',dpi=150);plt.close(fig)

    fig,ax=plt.subplots(figsize=(8,4.3),layout='constrained')
    ax.add_patch(Rectangle((-.6,-.5),2,1,fill=False,edgecolor='#687887',lw=1))
    for n,(lo,hi) in enumerate(t['geometry']['obstacles_m']):
        ax.add_patch(Rectangle(lo[:2],hi[0]-lo[0],hi[1]-lo[1],color='#CED8DF'))
        ax.text((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,f'{chr(65+n)}\nh={hi[2]:.2f}m',ha='center',va='center',fontsize=10)
    ax.add_patch(Circle((0,0),.075,facecolor='#D98A43',alpha=.75))
    ax.text(0,.13,'C4 / z=0.30m',ha='center',fontsize=10)
    for i,(x,y,z) in enumerate(t['probes_m']):
        ax.plot(x,y,'o',color='#367A9C');ax.text(x+.02,y-.045,f'P{i+1}',fontsize=11)
    ax.set_aspect('equal');ax.set_xlim(-.65,1.45);ax.set_ylim(-.55,.55);ax.set_xlabel('x (m)');ax.set_ylabel('y (m)')
    ax.set_title('作者自建场景俯视图：固定三点；全部z=0.30m',fontproperties=FONT)
    fig.savefig(e/'geometry-and-probes.png',dpi=150);plt.close(fig)

    manifest=[]
    def archive(src,rel,role):
        dst=OUT/rel;dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.exists() and sha(src)!=sha(dst):
            assert not load(OUT/'case_status.json')['complete_package_archived'];shutil.copyfile(src,dst)
        elif not dst.exists():shutil.copyfile(src,dst)
        manifest.append({'archive_path':rel,'original_path':src.resolve().as_posix(),'sha256':sha(src),'bytes':src.stat().st_size,'role':role})
    for rel in ['tasks/A01/task.yaml','references/contracts/A01.yaml','references/gold/A01/reference.yaml',
                'references/review/round3-numerical/A01-coarse-fine.json','references/review/round6/tasks/A01.json',
                'references/review/round6/temperature/A01.json','references/review/round6/temperature/A01-model.json',
                'references/review/round6/source-mass-energy/A01.json','references/review/round6/source-mass-energy/A01-native-source.json',
                'references/review/round6/C4-mechanism.json','references/review/round6/C4-thermal-controls.json',
                'references/review/round6/temperature-policy-controls.json',
                'tools/build_a01_complete_review.py','tools/build_a01_review_pdf.py','tools/build_a01_mobile_figures.py','tools/build_a03_review_pdf.py']:
        archive(ROOT/rel,'sources/'+rel,'original_design_or_review_record_no_published_experiment')
    for run,prefix in [(COARSE,'A01'),(COARSE,'A01-repeat'),(FINE,'A01-fine')]:
        for name in ['build.json','run.json','audit.json','pressure.csv']:
            archive(run/f'{prefix}-{name}',f'simulation/{prefix}/{prefix}-{name}','operator_simulation_receipt_or_export')
        case=run/prefix
        for folder in ['0','system','constant']:
            for src in sorted((case/folder).rglob('*')):
                if src.is_file() and 'polyMesh' not in src.parts:
                    archive(src,f'simulation/{prefix}/case/{src.relative_to(case).as_posix()}','native_initial_input')
        for src in sorted((run/f'{prefix}-logs').iterdir()):
            if src.is_file():archive(src,f'simulation/{prefix}/logs/{src.name}','native_solver_log')
    for rel in ['A01/postProcessing/probes/0/p','A01-repeat/postProcessing/probes/0/p','A01-repeat-comparison.json','A01-fine-run.json','A01-fine-audit.json']:
        archive(COARSE/rel,'simulation/coarse-history/'+rel,'native_trace_or_repeat_or_interrupted_attempt_record')
    for rel in ['A01-fine/restart_history/previous-probes-p','A01-fine/postProcessing/probes/0.0009/p','A01-fine-restart-origin.json','A01-fine-environment.json']:
        archive(FINE/rel,'simulation/recovery-history/'+rel,'native_recovery_provenance')
    save(OUT/'archive_manifest.json',{'task_id':'A01','archived_on':'2026-11-05','purpose':'Whole-case private review. Grid comparison is not independent accuracy.','files':manifest})
    print(json.dumps({'accuracy_MAPE':None,'grid_relative_difference_mean':d['diagnostic_grid_mean_relative_difference_percent'],'native_rows':[len(coarse),len(fine)],'repeat_identical':True,'new_runs':0}))


if __name__=='__main__':main()
