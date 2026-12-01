"""Plot archived native health observations; never substitute them for accuracy."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np

b=Path(__file__).resolve().parents[1]
p=b/'supplementary_simulations/20261105'
d=json.loads((p/'A05_execution_findings.json').read_text(encoding='utf8'))
s=json.loads((p/'A05-paper-PETN-upwind-v4/specification.json').read_text(encoding='utf8'))
plt.rcParams.update({'font.family':'Microsoft YaHei','axes.unicode_minus':False,'font.size':12})
fig=plt.figure(figsize=(16,10),facecolor='#f5f7fa')
fig.text(.045,.955,'A05 补仿真｜健康检查停止',fontsize=23,weight='bold',color='#172b4d')
fig.text(.045,.915,'25点交付要求 / 固定24点实验峰值比较集 / 50 ms完整评价窗口',fontsize=13,color='#52647a')
fig.text(.045,.864,'完整测点：0 / 25',fontsize=18,weight='bold',color='#b23838')
fig.text(.36,.864,'逐点 APE：不可评价',fontsize=18,weight='bold',color='#b23838')
fig.text(.69,.864,'MAPE：不可评价',fontsize=18,weight='bold',color='#b23838')
rows=[r for r in s['reference_rows'] if r['source_valid']]
ax=fig.add_axes([.09,.15,.40,.64],facecolor='white')
y=np.arange(len(rows))
ax.barh(y,[r['reference_peak_kpa'] for r in rows],color='#527cbd',height=.65)
ax.set_yticks(y,[r['sensor_id'] for r in rows]);ax.invert_yaxis()
ax.set_xlabel('原文实验峰值超压 / kPa');ax.set_xlim(0,510)
ax.set_title('实验参考已具备；仿真峰值窗口未完成',fontsize=14,pad=14)
for i,r in enumerate(rows): ax.text(r['reference_peak_kpa']+5,i,f"{r['reference_peak_kpa']:g}",va='center',fontsize=9)
ax.spines[['top','right']].set_visible(False)
ax.grid(axis='x',alpha=.15);ax.set_axisbelow(True)
for i in y:ax.text(505,i,'APE —',va='center',ha='right',fontsize=9,color='#8b3737')
ax2=fig.add_axes([.59,.49,.36,.30],facecolor='white')
obs=[r for r in d['temperature_observations'] if r['time_s'] is not None]
ax2.plot([r['time_s']*1e6 for r in obs],[r['minimum_T_K'] for r in obs],'-o',color='#c84c4c',markersize=4)
ax2.axhline(0,color='#a83b3b',linestyle='--',linewidth=1)
ax2.set_xlabel('原生日志物理时间 / μs');ax2.set_ylabel('全域最低温度 / K')
ax2.set_title('停止依据：原生最低温度降到0 K',fontsize=14,pad=14)
ax2.set_ylim(-15,310);ax2.grid(alpha=.15)
ax2.spines[['top','right']].set_visible(False)
fig.text(.59,.405,'已完成',fontsize=15,weight='bold',color='#172b4d')
fig.text(.59,.38,'896,260单元网格通过checkMesh\n25点均写出初始原生压力\n日志、原始压力与输入哈希已归档',fontsize=13,linespacing=1.8,color='#364d65',va='top')
fig.text(.59,.235,'本次结论',fontsize=15,weight='bold',color='#172b4d')
fig.text(.59,.21,'完整求解未完成，暂缓入选状态不变\n当前PETN近似尚未获材料匹配认可\n未修复求解器；未缩小误差统计分母',fontsize=13,linespacing=1.8,color='#364d65',va='top')
fig.text(.045,.06,'BA3C：原文参考不可靠，排除精度均值；仍属于25点必需交付。短程初始压力不能充当完整峰值。',fontsize=11,color='#52647a')
fig.text(.045,.027,'来源：MSB450表B.2试次10；upwind-v4原生mpirun日志与smoke-run.json。此图是失败诊断，不是精度成绩。',fontsize=10,color='#52647a')
out=b/'case_reviews/A05/followup/supplement_status_20261105.png'
fig.savefig(out,dpi=150,facecolor=fig.get_facecolor())
plt.close(fig)
print(out)
