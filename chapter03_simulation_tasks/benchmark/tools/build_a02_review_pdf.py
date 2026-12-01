"""Render A02 review with five explicit missing prediction/APE entries."""
import json
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate
import build_a03_review_pdf as pdf

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'case_reviews/A02'
OUT=DATA/'output/pdf/A02_complete_review.pdf'
pdf.DATA=DATA/'evidence'


def footer(c,doc):
    c.setFont('MSYH',8);c.setFillColor(colors.HexColor('#637584'))
    c.drawString(38,23,'A02完整审核资料 | 2026-11-05 | 重点：逐点APE与五点MAPE')
    c.drawRightString(A4[0]-38,23,str(doc.page))


def main():
    d=json.loads((DATA/'evidence/comparison_and_findings.json').read_text(encoding='utf-8'))
    p,t,picture,page=pdf.text,pdf.table,pdf.picture,pdf.page
    page('A02审核：五点准确性结果尚缺')
    p('本题为IRSN的41.5g Hexomax半球爆源、0.27m距障碍物、直径0.4m/长1.6m刚性半圆柱。五个中央排测点的出版归一化峰值已核对；没有同工况完整仿真，五项APE及MAPE均不可评价。技术建议：保留参考资料，暂缓首版入选。')
    rows=[['角度/测点','参考Pmax/Patm','仿真同量','APE']]
    for r in d['rows']:
        rows.append([f"{r['angle_deg']}° / {r['paper_sensor_id']}",f"{r['reference_normalized_peak_overpressure']:.5f}",'缺失','不可评价'])
    t(rows,[115,150,120,130])
    p('五点MAPE：不可评价；固定拟比较点数5，现有物理预测数0。缺失不是0误差，也不是一次已开展Agent任务的失败成绩。所有角度完整保留。','small')
    picture('source-figure16.png',410)
    p('原文图16（PDF第9页/印刷295页）：只用IRSN0.27m的紫蓝色叉号，不能换用ISL0.53m的青色圆圈或其他距离；它们都是实验系列，不是当前blastFoam预测。','small')

    page('原文工况与测点身份')
    p('来源：Gavart等，2023，A two-scale approach to widen a predictive blast propagation model around a hemicylindrical obstacle；DOI 10.1007/s00193-023-01135-4。工况见PDF第2-5页§2.1、§2.3及图2-4，归一化定义见第7页，选定特征见第9页图16。')
    picture('source-figure4-full.png',400)
    t([['对象','核对结论'],['设施/尺度','IRSN；0.4m直径、1.6m长的刚性木质半圆柱；不混入双倍尺度ISL'],['爆源','41.5g Hexomax，手工金属模具成形半球；能量TNT当量系数1.2不等于EOS替换依据'],['起爆与支架','SA4201A，含140mg叠氮化铅及100mg PETN，从底部支架起爆；支架/源高度未独立定量'],['中央排','Kistler压电传感器K3/K4/K6/K7/K8；30/60/90/120/150度；不混入平行排Kulite'],['采样','曲面齐平压力；IRSN记录500kHz，125kHz滤波；全局采样坐标/求解窗口尚未冻结']],[85,430])
    p('文献说明IRSN工况重复三次。这里保留出版图中的聚合峰值，未重建三个原始试次，也不把图示实验离散性当成仿真误差。','small')

    page('相对几何与五点映射')
    picture('relative-sensor-map.png',510)
    p('局部坐标：圆柱轴沿+y，地面z=0，原点在轴线中点。上游脚点x=-0.20m；由27cm平面间距得到源投影x=-0.47m、y=0，源高度仍未知。这一投影约束不等于完整全局爆源坐标。')
    rows=[['测点/角度','相对位置(x,y,z) m','外法向(nx,ny,nz)']]
    for r in d['rows']:
        fmt=lambda v: '('+','.join(f'{x:.5f}' if abs(x)>1e-12 else '0' for x in v)+')'
        rows.append([f"{r['paper_sensor_id']} / {r['angle_deg']}°",fmt(r['relative_position_m']),fmt(r['relative_normal'])])
    t(rows,[95,215,205])
    t([['已有检查','范围'],['半圆柱STL闭合，1个连通体','曲面表示几何检查，不是流体网格或压力求解'],['五点位置=0.2×外法向，单位法向','解析局部映射成立；全局源坐标和采样实现尚待闭合']],[230,285])
    p('没有本题的物理压力曲线、完整求解、重复稳定性或热力学健康证据。其他case的结果不能替代。','small')

    page('归一化峰值与提取可信度')
    picture('source-pressure-definition.png',490)
    p('原文PDF第7页公式3之后明确：Pmax为峰值超压、Patm为环境压力。因此图16的q=Pmax/Patm是归一化超压，不是绝对压力比，不能再减1。建议直接比较无量纲q，不猜1bar或先把参考转Pa。')
    p('拟定数值特征：q_sim=max[p_abs(t)-p0]/p0，峰值窗口与数值环境p0须提前固定。直接比较q_ref与q_sim不需要先换算实验Pa值；数值初始环境与原工况的物理对应仍需说明，不能按误差回调基线或参数。','small')
    picture('digitization-overlay.png',360)
    p('五个PDF矢量标记中心及对数纵轴换算已复算，逐值与原CSV一致。旧视觉确认覆盖这五项提取，不是科学匹配或case合格批准。原图误差棒是实验数据的离散性，不能当作提取误差或预测误差。','small')
    p('既有半像素中心位置界对应约0.67%的乘法变化，仅是显示/定位界，不是总实验不确定度。五个参考均非零，最小0.98110；正式近零适用规则仍需独立依据，禁用epsilon、裁零或删去150度点。','small')

    page('本题判断与后续准确性交付')
    t([['维度','结论'],['参考峰值','五点图上特征可追溯；直接采用归一化超压作为候选比较量'],['准确性','五项APE、五点MAPE均不可评价；原因是全部物理预测缺失'],['条件缺口','Hexomax密度/EOS与初始能量、半球尺寸、支架高度/全局源坐标、初边界条件和求解窗口'],['现有资产','原论文、五点提取血缘、相对几何与法向、STL闭合检查'],['建议','暂缓首版入选，保留参考资产；缺完整参考时程本身不阻塞；不扩展求解器修复']],[85,430])
    p('后续补仿真时需先固定条件与五点映射，再同时交付：','h')
    p('1. 五个测点的原生压力、参考q、数值q、带符号差及逐点APE。<br/>2. 固定全部五点APE的等权MAPE，以及原定点数、实际预测数和缺失数。<br/>3. 峰值对比图、逐点APE图、MAPE汇总与完整求解/产物证据。<br/>4. 到达等指标只有在参考、时钟和提取判据匹配时另报，不与峰值MAPE混合。')
    p('APE_i=100×|q_sim_i-q_ref_i|/|q_ref_i|；MAPE=(APE_30+APE_60+APE_90+APE_120+APE_150)/5。拟定≤30%合格、≤15%较高精度。任何必需预测缺失均不能只用剩余点低均值判完整成功。')
    p('完整证据位于case_reviews/A02：sources/原文和提取记录；geometry/相对几何；evidence/原文页图、全部参考及缺失结果表；reproduction/原合同和旧检查；archive_manifest.json逐文件哈希。所有预测缺失如实保留，本轮没有新模型调用或求解。','small')
    for label,rel in [('原文完整PDF','sources/round3-gavart.pdf'),
                      ('五点参考、预测缺失与审核结论','evidence/comparison_and_findings.json'),
                      ('逐点对比CSV，保留全部精度','evidence/comparison_all_5.csv'),
                      ('提取校准与历史视觉确认','sources/digitization/visual_review_user_confirmation.json')]:
        p(f'<link href="{(DATA/rel).resolve().as_uri()}" color="#245D8D">{label}</link>','small')
    OUT.parent.mkdir(parents=True,exist_ok=True)
    SimpleDocTemplate(str(OUT),pagesize=A4,rightMargin=40,leftMargin=40,topMargin=35,bottomMargin=38,
        title='A02完整人工审核资料',author='研究辅助整理').build(pdf.story,onFirstPage=footer,onLaterPages=footer)
    print(OUT)


if __name__=='__main__':
    main()
