"""Visual source/model audit only; no fabricated local pressure or error results."""
import hashlib,json,shutil
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
B=Path(__file__).resolve().parents[1];P=B/'supplementary_simulations/20261105/Denny2022-Corner400g-v1-fullsource-products'
R=B/'case_reviews/Denny2022-Corner400g';F=R/'followup/fullsource_20261106'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def main():
 F.mkdir(parents=True,exist_ok=True);(F/'sources').mkdir(exist_ok=True)
 if not(F/'input_package').exists():shutil.copytree(P,F/'input_package',ignore=shutil.ignore_patterns('__pycache__'))
 else:assert sha(P/'specification.json')==sha(F/'input_package/specification.json')
 spec=json.loads((P/'specification.json').read_text(encoding='utf8'));ref=json.loads((R/'reference_packet.json').read_text(encoding='utf8'))
 shutil.copy2(B.parents[2]/'.codex_tmp/gajewski-building-02.png',F/'sources/gajewski-geometry-page02.png')
 for name in ['page-05.png','page-08.png','page-12.png']:
  shutil.copy2(R/'sources'/name,F/'sources'/('denny-'+name))
 shutil.copy2(P/'sources/TNT_supporting_primary_table.json',F/'sources/TNT_supporting_primary_table.json')
 audit={'case_id':spec['case_id'],'input_specification_sha256':sha(P/'specification.json'),'physical_results_available':False,
  'source_mass_kg':.4,'source_position_m':spec['source']['centre_m'],'computational_source_is_full_sphere':True,
  'experimental_geometry_source':'Gajewski/Sielicki2020 Sec2,PDF2/printed386,4x4x2.7m exterior,0.2m reinforced-concrete slabs',
  'model_differences':spec['predeclared_approximations'],'MAPE_groups':spec['comparison']['MAPE_groups'],
  'reference_priority':'four equal-weight experimental means; all15 fixed raw experimental peaks also reported; four published numerical peaks kept separate',
  'aggregation_notes':'raw15 group weights individual measurements equally, giving8/2/3/2 sensor repeat weights; means4 weights sensors equally. Groups are not pooled and no closest trial is selected.',
  'published_model_MAPE_percent':ref['published_model_diagnostic_only']['MAPE_percent'],
  'published_model_score_is_not_new_blastFoam_result':True,'local_MAPE_percent':None,'model_match_approved':False,'Gold_approved':False}
 save(F/'model_and_reference_audit.json',audit)
 plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':10,'axes.unicode_minus':False})
 fig=plt.figure(figsize=(15,8.5));gs=fig.add_gridspec(2,2,width_ratios=[1.15,1],height_ratios=[1.25,1]);left=fig.add_subplot(gs[:,0]);right=fig.add_subplot(gs[0,1]);notes=fig.add_subplot(gs[1,1]);notes.axis('off')
 left.add_patch(Rectangle((-2,-2),9,9.5,fill=False,edgecolor='#54718c',lw=1.5))
 left.add_patch(Rectangle((.7,1),4,4,facecolor='#65758a',alpha=.85));left.text(2.7,3,'刚性外形包络\n4m × 4m\n高度2.7m',ha='center',va='center',color='white',fontsize=12)
 left.add_patch(Rectangle((0,0),1.7,2.75,fill=False,edgecolor='#bf8e3a',lw=1.5,ls='--'))
 for r in ref['rows']:
  x,y,z=r['coordinate_m'];left.scatter(x,y,color='#267f9d',s=38,zorder=5);left.annotate(r['sensor_id'],(x,y),xytext=(-13,0),textcoords='offset points',ha='right',va='center')
 cx,cy,cz=spec['source']['centre_m'];left.add_patch(Circle((cx,cy),spec['source']['radius_m'],color='#c85c47',zorder=7));left.annotate('完整400g球源',(cx,cy),xytext=(1.8,-.8),arrowprops={'arrowstyle':'->'},color='#a64838')
 left.text(-1.85,-1.7,'蓝框：本次扩展域；虚线：原论文截断域',fontsize=9)
 left.set(xlim=(-2.2,7.2),ylim=(-2.2,7.7),xlabel='x / m',ylabel='y / m',title='z=1.35m俯视图；完整爆源位于流体域内')
 left.set_aspect('equal');left.grid(alpha=.15)
 inset=left.inset_axes([.59,.65,.35,.25]);inset.add_patch(Circle((cx,cy),spec['source']['radius_m'],color='#c85c47',alpha=.8));inset.axvline(cx,color='#bf8e3a',ls='--');inset.set(xlim=(cx-.09,cx+.09),ylim=(cy-.07,cy+.07),title='旧域边界穿过源心',xticks=[],yticks=[]);inset.set_aspect('equal')
 yy=list(range(4));experimental=[r['published_experimental_mean_Pa']/1000 for r in ref['rows']];numerical=[r['published_model_peak_Pa']/1000 for r in ref['rows']]
 right.barh([y-.17 for y in yy],experimental,height=.3,color='#267f9d',label='实验均值');right.barh([y+.17 for y in yy],numerical,height=.3,color='#a6b3c3',label='原论文数值')
 for i,row in enumerate(ref['rows']):
  raw=[r['peak_Pa']/1000 for r in ref['original_experimental_rows']if r['gauge']==row['sensor_id']]
  right.scatter(raw,[i-.42]*len(raw),marker='|',s=75,color='#172e42',zorder=5)
  right.text(experimental[i]+3,i-.17,f'{experimental[i]:.1f}',va='center',fontsize=9);right.text(numerical[i]+3,i+.17,f'{numerical[i]:.1f}',va='center',fontsize=9)
 right.set_yticks(yy,[r['sensor_id']for r in ref['rows']]);right.invert_yaxis();right.set(xlabel='峰值超压 / kPa',xlim=(0,365),title='固定四点；竖线为15条原始实验峰值');right.legend(frameon=False,loc='lower right');right.grid(axis='x',alpha=.15)
 text='三组MAPE分别报告：\n  实验均值4点：测点等权\n  原始实验15条：测量等权，保留试次编号\n  原论文数值4点：单独比较\n\n模型差异：球形源代替实验砖形源；\n瞬时JWL产物代替1D爆轰/重映射；\n密度/E0来自独立文献参数族，Cv为声明闭合；\n扩展外域与独立网格，尚无收敛结论。\n\n本次真实APE/MAPE：尚未取得。\n模型匹配、人工入选和Gold均未批准。'
 notes.text(.02,.98,text,va='top',fontsize=10.5,linespacing=1.65,color='#35485e')
 fig.suptitle('转角400g：独立全爆源版本的条件与参考审核\n资料图仅含原文参考；没有本次仿真精度成绩',fontsize=16,fontweight='bold')
 fig.text(.5,.025,'原论文模型对四个实验均值的MAPE为21.14%，属于文献复算，不能记作本次blastFoam结果。',ha='center',fontsize=10,color='#7a5143')
 fig.tight_layout(rect=[0,.06,1,.92]);fig.savefig(F/'fullsource_model_audit.png',dpi=150);plt.close(fig)
 save(F/'supplement_manifest.json',{'files':[{'path':p.relative_to(F).as_posix(),'sha256':sha(p)}for p in sorted(F.rglob('*'))if p.is_file()and p.name!='supplement_manifest.json'and'__pycache__'not in p.parts]})
 print(json.dumps({'folder':str(F),'comparison_groups':audit['MAPE_groups'],'local_MAPE':None}))
if __name__=='__main__':main()
