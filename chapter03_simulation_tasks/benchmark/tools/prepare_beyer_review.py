"""Archive the full published reference set and predeclared height alternatives."""
import csv,hashlib,json,math,shutil
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
B=Path(__file__).resolve().parents[1];R=B/'case_reviews/Beyer1986-Test4';F=R/'followup/all_sideon_20261106'
P=B/'supplementary_simulations/20261105/Beyer1986-Test4-v2-all-sideon'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def main():
 F.mkdir(parents=True,exist_ok=True);(F/'sources').mkdir(exist_ok=True)
 dst=F/'input_package'
 if not dst.exists():shutil.copytree(P,dst,ignore=shutil.ignore_patterns('__pycache__'))
 else:assert sha(dst/'specification.json')==sha(P/'specification.json')
 files={'source-condition-page05.png':B/'sources/downloaded/beyer-page-05.png','measurement-page06.png':B/'sources/downloaded/beyer-page-06.png',
  'reference-table-page16.png':B/'sources/downloaded/beyer-table-16.png','wall-and-range-definition-page10.png':B.parents[2]/'.codex_tmp/beyer-definitions-10.png'}
 for name,source in files.items():shutil.copy2(source,F/'sources'/name)
 spec=json.loads((P/'specification.json').read_text(encoding='utf8'));rows=list(csv.DictReader((R/'sources/table5_test4_no_canopy.csv').open(encoding='utf8')))
 assert len(rows)==18 and sum(bool(r['peak_pa'])for r in rows)==17
 # Manual scan cross-check, including the OCR-prone S8-1=7.80psi.
 expected={'F1-1':'29.84','F1-2':'29.57','F2-1':'36.00','F2-2':'21.83','F3-1':'26.85','F3-2':'13.98','F4-1':'16.31','F4-2':'7.05','F6-1':'9.70','F6-2':'6.79','F8-1':'7.45','F8-2':'5.68','S2-1':'28.39','S2-2':'missing','S4-1':'24.40','S4-2':'24.59','S8-1':'7.80','S8-2':'5.57'}
 assert {r['gauge']:r['peak_printed_psi']for r in rows}==expected
 with (F/'sensor_mapping.csv').open('w',encoding='utf-8-sig',newline='')as f:
  writer=csv.DictWriter(f,fieldnames=['sensor_id','x_m','y_m','z_m','source_measurement','reference_status']);writer.writeheader()
  for sensor in spec['comparison']['sensors']:
   writer.writerow(dict(zip(['sensor_id','x_m','y_m','z_m','source_measurement','reference_status'],[sensor['sensor_id'],*sensor['position_m'],sensor['type'],'required_prediction_missing_reference'if sensor['sensor_id']=='S2-2'else 'height_alternative'if sensor['sensor_id'].startswith('S8-2')else 'published_sideon_peak'])))
 packet={'case_id':spec['case_id'],'simulation_result_available':False,'MAPE_percent':None,'Gold_approved':False,
  'primary_measurement_definition':'Table5 peak side-on overpressure for every reported row; elevated baffles do not justify relabeling the measurement as total/reflected pressure',
  'range_interpretation':{'source':['Sec3.3 PDF6/printed771','Fig1 PDF10/printed775','Fig4 PDF14/printed779'],
   'R':'distance behind rear wall along gauge line, not from charge and not always Cartesian x','wall_rear_x_m':0,
   'charge_position_m':spec['source']['centre_m'],'normal_line':'(R,0,h)','45degree_line':'(R/sqrt(2),0.4445+R/sqrt(2),h)',
   'remaining_assumption':'different-thickness rear plate faces taken coplanar; joint face alignment not fully resolved'},
  'height_conflict':{'sensor':'S8-2','table5_height_ft':2.25,'Sec3_3_and_Fig4_implied_height_ft':4.5,
   'policy':'predict both, report both17-point MAPEs, never select a height by lower error'},
  'fixed_groups':spec['comparison']['MAPE_groups'],'unique_nonzero_reference_count':17,'original_rows':18,
  'required_predictions':19,'overlapping_comparisons':43,'pooled_MAPE_defined':False,
  'original_ground_v1_role':'preliminary preparation/native validation only; superseded before physical integration after Table5 side-on definition was verified; no failed or unfavorable physical results discarded',
  'manual_table_cross_check':'assistant scan-to-CSV cross-check, not independent human approval',
  'input_specification_sha256':sha(P/'specification.json'),'scorer_sha256':sha(P/'score_reference_supplement.py'),
  'predeclared_approximations':spec['predeclared_approximations']}
 save(F/'reference_and_mapping_audit.json',packet)
 plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':10,'axes.unicode_minus':False})
 fig,(left,right)=plt.subplots(1,2,figsize=(15,9),gridspec_kw={'width_ratios':[1.1,1]})
 for name,lo,hi in spec['geometry']['above_ground_plate_boxes_m']:left.add_patch(Rectangle((lo[0],lo[1]),hi[0]-lo[0],hi[1]-lo[1],color='#43536b'))
 source=spec['source'];cx,cy,cz=source['centre_m'];left.add_patch(Circle((cx,cy),source['radius_m'],color='#c75d43'));left.annotate('8 lb 球形C4\n3.628739 kg',(cx,cy),xytext=(-2,1),arrowprops={'arrowstyle':'->'},color='#a74933')
 ground=[s for s in spec['comparison']['sensors']if s['position_m'][2]==0]
 for sensor in ground:
  x,y,z=sensor['position_m'];left.scatter(x,y,color='#267f9d',s=35,zorder=5)
  left.annotate(sensor['sensor_id'],(x,y),xytext=(0,8),textcoords='offset points',ha='center',fontsize=9)
 left.plot([cx,5.4864],[0,0],'--',color='#90a4b5',lw=.8);left.plot([cx,3.87947],[0,4.32397],'--',color='#90a4b5',lw=.8)
 left.axvline(0,color='#d09a3f',lw=1,ls=':');left.text(-.25,-4.9,'x=0：墙后表面；板区后表面对齐为显式假设',fontsize=9)
 left.set(xlim=(-2.3,6.3),ylim=(-5.2,5.2),xlabel='x / m',ylabel='y / m',title='测线从爆源发出；R从墙后表面开始\n俯视图标九个地面点，高处点与其共用x/y')
 left.set_aspect('equal');left.grid(alpha=.15)
 measured=[r for r in rows if r['peak_pa']];yy=list(range(17));values=[float(r['peak_pa'])/1000 for r in measured]
 right.barh(yy,values,color=['#267f9d'if float(r['height_m'])==0 else '#a3b1c2'for r in measured]);right.set_yticks(yy,[r['gauge']for r in measured]);right.invert_yaxis()
 for y,value in zip(yy,values):right.text(value+2,y,f'{value:.2f}',va='center',fontsize=9)
 right.set(xlabel='原文实验峰值超压 / kPa',title='17个非零实验参考全部保留\nS2-2缺值，预测仍必须交付',xlim=(0,max(values)*1.25));right.grid(axis='x',alpha=.15)
 fig.suptitle('Beyer Test4：完整参考与预先固定的比较口径\n仅实验参考；尚无本轮物理仿真APE/MAPE',fontsize=16,fontweight='bold')
 fig.text(.5,.025,'分组：地面9点；全部17点按表5高度；全部17点按图4高度。三组重叠，不汇总为43个独立实验样本。\nS8-2高度冲突：表5为0.6858m，正文/图4指向1.3716m。两种预测均保留，禁止按误差择高。',ha='center',fontsize=10)
 fig.tight_layout(rect=[0,.09,1,.91]);fig.savefig(F/'reference_and_mapping.png',dpi=150);plt.close(fig)
 save(F/'supplement_manifest.json',{'files':[{'path':p.relative_to(F).as_posix(),'sha256':sha(p)}for p in sorted(F.rglob('*'))if p.is_file()and p.name!='supplement_manifest.json']})
 print(json.dumps({'folder':str(F),'published_peaks':17,'required_predictions':19,'local_MAPE':None}))
if __name__=='__main__':main()
