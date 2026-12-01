"""Audit a newly located numerical reference without substituting it for A04."""
import csv,datetime,hashlib,json,math,shutil
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

B=Path(__file__).resolve().parents[1];R=B/'case_reviews/Denny2022-Corner400g';S=R/'sources'
S.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
for src in [B/'sources/downloaded/denny2022-20414196221136157.pdf',B/'sources/downloaded/round3-gajewski.pdf',B/'references/experiments/gajewski-2020/published_table2.csv']:
 shutil.copyfile(src,S/src.name)
original=list(csv.DictReader((S/'published_table2.csv').open(encoding='utf-8-sig')))
raw=[x for x in original if x['day']=='2' and x['charge_mass_g']=='400']
names=['A','B1','B2','B3'];published_mean=[206.6,82.2,41.8,35.8];model=[175.,65.6,32.5,26.2]
locations=[[.35,.5,1.35],[.35,1.5,1.35],[.35,2,1.35],[.35,2.5,1.35]]
rows=[];raw_rows=[]
for name,mean,pred,xyz in zip(names,published_mean,model,locations):
 vals=[]
 for x in raw:
  key='peak_A_kPa' if name=='A' else 'peak_B_kPa'
  if (name=='A' or x['position_B']==name) and x[key].strip():
   value=float(x[key]);vals.append(value);raw_rows.append({'trial':x['trial'],'gauge':name,'peak_Pa':value*1000})
 actual=math.fsum(vals)/len(vals)
 assert abs(actual-mean)<=.050000001,(name,actual,mean)
 rows.append({'sensor_id':name,'coordinate_m':xyz,'published_experimental_mean_Pa':mean*1000,
   'experimental_repeat_count':len(vals),'recomputed_unrounded_mean_Pa':actual*1000,
   'published_model_peak_Pa':pred*1000,'published_model_APE_vs_published_mean_percent':100*abs(pred-mean)/mean})
assert [r['experimental_repeat_count'] for r in rows]==[8,2,3,2]
paper_mape=math.fsum(r['published_model_APE_vs_published_mean_percent'] for r in rows)/4
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
packet={'case_id':'Denny2022-Corner400g','created_at_UTC':now,
 'identity':{'doi':'10.1177/20414196221136157','online_year':2022,'issue_year':2024,'model':'Autodyn2020R2 spherical400gTNT, corner-only',
 'experimental_source_doi':'10.1007/s00193-020-00936-1','distinct_from_A04':'A04 fixes day1/200g/B1/trials1-3; this source uses400g/day2 and spherical numerical source, never overwrite A04'},
 'primary_evidence':{'table3':'PDF12/printed11','geometry':'PDF5/printed4/Figure1','EOS':'PDF8/printed7/Table2','runtime':'PDF9/printed8'},
 'rows':rows,'original_experimental_rows':raw_rows,
 'published_model_diagnostic_only':{'fixed_denominator':4,'MAPE_percent':paper_mape,'local_simulation_results':False,'never_count_as_new_blastFoam_results':True,
 'aggregation':'four published experimental means, equal weights; original repeats preserved with8/2/3/2 counts, no best repeat selected'},
 'comparison_proposal':{'required_sensors':names,'numerical_reference_peak_Pa':dict(zip(names,[x*1000 for x in model])),
 'primary_feature':'maximum_static_gauge_pressure','reference_values_nonzero':True,'reference_floor_Pa':1000,
 'near_zero_rule':'below floor not evaluated with MAPE; declare an absolute pressure scale before dispatch',
 'completion':'all four required native histories and healthy full window; missing points never reduce the mean denominator',
 'time_shift':'not allowed; arrival accuracy not proposed because remap-to-detonation clock offset is unresolved'},
 'published_conditions':{'source_mass_kg':.4,'source_shape':'sphere in numerical paper; brick in original experiment',
 'source_centre_m':[1.7,.5,1.35],'domain_m':[[0,0,0],[1.7,2.75,2]],
 'corner_void_in_domain_m':[[.7,1,0],[1.7,2.75,2]],'sensor_plane_z_m':1.35,
 'geometry_derivation':'Figure1 dimension chain; source-to-A1.35m, B offsets1.0/1.5/2.0m; source lies on x-maximum domain boundary, do not insert an unqualified full sphere there',
 'initial_air':{'p_Pa':101330,'rho_kg_m3':1.225,'gamma':1.4,'published_energy_string':'2.068e5 kJ/kg',
 'implied_p_if_literal_Pa':.4*1.225*2.068e8,'EOS_consistent_energy_J_kg':101330/(.4*1.225),
 'unit_conflict_retained':True},
 'JWL':{'A_Pa':373.77e9,'B_Pa':3.7471e9,'R1':4.15,'R2':.9,'omega':.35,
 'source_density_E0_D_Cv_in_this_table':None},
 'remapping':'1D spherical detonation propagated to0.5m before3D remap; do not silently replace with an initial 3D source at boundary',
 'three_dimensional_duration_s':.007,'output_interval_s':.00002,
 'reported_mesh_spacing_m':[.005,.005,.01],'reported_cells':37700000,'reported_RAM_GB':63,'reported_wall_h':660},
 'supporting_material_lead':{'doi':'10.1177/20414196241252937','table':1,'source_type':'independent primary research article',
 'TNT_density_kg_m3':1630,'E0_J_m3':6e9,'B_Pa':3.747e9,
 'status':'public publisher reader table checked; local normal HTML download timed out; this is an independently documented parameter family, not evidence of Denny exact hidden defaults'},
 'remaining_before_matched_dispatch':['Confirm exact source density/E0/caloric closure or explicitly declare independent model approximation.',
 'Resolve air energy unit conflict against stated pressure rather than copying literal kJ/kg.',
 'Use a documented1D-to3D remap with global clock, or predeclare full-domain geometry/model differences in a separate input revision.',
 'Check mesh/resource feasibility; published37.7M/63GB exceeds this8GB host. Coarser mesh cannot be called paper-converged.'],
 'local_simulation_started':False,'local_APE_MAPE':None,'model_match_approved':False,'Gold_approved':False}
save(R/'reference_packet.json',packet)
with (R/'published_model_comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
save(R/'case_status.json',{'case_id':packet['case_id'],'status':'reference_values_and_mapping_verified_model_initialization_pending',
 'newly_verified_numerical_references':4,'original_experimental_values_preserved':15,
 'local_simulation_started':False,'local_MAPE_percent':None,'human_case_qualified':False,'selected_for_benchmark':False,'original30_membership':False,'Gold_approved':False})
save(S/'download_receipt.json',{'downloaded_at_UTC':now,'url':'https://eprints.whiterose.ac.uk/id/eprint/195515/1/20414196221136157.pdf',
 'institutional_record':'https://eprints.whiterose.ac.uk/id/eprint/195515/','version':'published','license':'CC-BY-4.0','local_sha256':sha(S/'denny2022-20414196221136157.pdf'),
 'visual_pages_checked':[5,8,12,14],'supplement_URL':'https://journals.sagepub.com/doi/suppl/10.1177/20414196221136157/suppl_file/sj-pdf-1-prs-10.1177_20414196221136157.pdf'})
plt.rcParams.update({'font.family':'Microsoft YaHei','axes.unicode_minus':False,'font.size':10})
fig,axs=plt.subplots(1,3,figsize=(14,4.8),gridspec_kw={'width_ratios':[1,1.35,1.05]});fig.suptitle('转角场景新增参考核对  |  仅原论文数值，非本轮仿真',fontsize=16,fontweight='bold')
ax=axs[0];ax.add_patch(Rectangle((0,0),1.7,2.75,fill=False,ls='--',ec='#62748a'));ax.add_patch(Rectangle((.7,1),1,1.75,fc='#bdc8d7',ec='#62748a'))
ax.scatter([1.7],[.5],marker='*',s=130,c='#c9473e');ax.annotate('论文爆源/重映射点',(1.7,.5),(-.02,.15),arrowprops={'arrowstyle':'->'},fontsize=9)
for r in rows:
 x,y,_=r['coordinate_m'];ax.scatter([x],[y],c='#227c9d',s=35);ax.text(x+.05,y,r['sensor_id'],va='center')
ax.text(.87,2,'刚性障碍物',rotation=90,color='#3b4c61');ax.set_xlim(-.1,1.88);ax.set_ylim(-.1,2.9);ax.set_aspect('equal');ax.set_xlabel('x / m');ax.set_ylabel('y / m');ax.set_title('论文图1对应坐标；z=1.35 m')
x=range(4);ax=axs[1];ax.bar([i-.18 for i in x],published_mean,.36,label='论文中的实验均值',color='#a8b6c8');ax.bar([i+.18 for i in x],model,.36,label='原论文 Autodyn 结果',color='#267d9c');ax.set_xticks(list(x),names);ax.set_ylabel('峰值超压 / kPa');ax.set_title('两种参考身份分别保留');ax.legend(fontsize=9);ax.grid(axis='y',alpha=.2)
ax=axs[2];v=[r['published_model_APE_vs_published_mean_percent'] for r in rows];ax.bar(names,v,color='#e0a04e');ax.axhline(30,ls='--',c='#bc4a4a',lw=1);ax.set_ylim(0,35);ax.set_ylabel('APE / %');ax.set_title(f'原论文模型的四点 MAPE={paper_mape:.2f}%')
for i,y in enumerate(v):ax.text(i,y+.7,f'{y:.2f}%',ha='center',fontsize=9)
fig.text(.5,.01,'本地 blastFoam 还未运行；这些误差不计入本轮成绩，也不批准模型匹配或 Gold。',ha='center',color='#b2463d');fig.tight_layout(rect=[0,.04,1,.92]);fig.savefig(R/'reference_audit.png',dpi=160);plt.close(fig)
save(R/'supplement_manifest.json',{'files':[{'path':p.relative_to(R).as_posix(),'sha256':sha(p)} for p in sorted(R.rglob('*')) if p.is_file() and p.name!='supplement_manifest.json']})
print(json.dumps({'new_published_numerical_references':4,'original_experimental_values':15,'paper_model_MAPE_only':paper_mape,'local_simulation_MAPE':None}))
