"""Render the full A05 source and missing-result review using existing evidence."""
import json
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate
import build_a03_review_pdf as pdf

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'case_reviews/A05'
OUT = DATA / 'output/pdf/A05_complete_review.pdf'
pdf.DATA = DATA / 'evidence'


def footer(c, doc):
    c.setFont('MSYH', 8);c.setFillColor(colors.HexColor('#637584'))
    c.drawString(38,23,'A05完整审核资料 | 2026-11-05 | 无新增求解或修复')
    c.drawRightString(A4[0]-38,23,str(doc.page))


def main():
    d = json.loads((DATA/'evidence/comparison_and_findings.json').read_text(encoding='utf-8'))
    p, t, picture, page = pdf.text, pdf.table, pdf.picture, pdf.page
    page('A05完整审核：建议暂缓首版入选')
    p('场景为1:5缩尺城市十字路口、试次10/位置4、0.4kg Sprängdeg m/46。原文有25行参考，其中24行可信；25点几何采样接口检查通过。当前没有原任务匹配的完整物理仿真，不能计算MAPE或判断运行稳定。建议保留参考资产，暂缓作为首版合格case。')
    t([['项目','现有结果','审核含义'],['出版参考','24/25点可靠；BA3C原报告标为不可靠','可作峰值候选，不以缺完整时程阻塞'],['仿真压力/峰值','没有可认证的本工况完整仿真','峰值/到达MAPE均不可评价；不能填0'],['已有数值检查','25点patchProbes静态标签测试通过','仅证明接口对应，不是爆炸求解'],['源与材料','0.4kg混合炸药→0.344kg纯PETN为作者近似','完整blastFoam材料及初场映射未闭合']],[82,205,228])
    picture('published-peaks-24.png',390)
    p('参考峰值最小11kPa、最大431kPa，均非零。24点误差集合来自原报告可靠性，25点交付全集另行保留；不按误差删点。近零适用下限仍需独立依据后冻结。','small')

    page('原文工况与固定比较对象')
    p('来源：Johansson等，MSB450扩展报告，2012。PDF第14页（印刷第4页）图2.1、2.2；第17页图2.5、2.6；第19页图2.9；第20页§2.2。使用位置#4，不混入位置#1/#2/#3或1.6kg工况。')
    picture('source-geometry.png',360)
    t([['条件','原文与候选定义'],['几何','四个边长2.3m混凝土箱体；间距2.3m；1:5缩尺'],['爆源','位置#4；高度0.20m；0.4kg m/46（约86% PETN、14%矿物油），玻璃球容器'],['坐标','地面上位置#4为原点；x向右、y向上、z竖直；源(0,0,0.2)m'],['压力/采样','出版正峰值超压；墙/屋顶及地面压力；地面板厚未给出，不擅自补高度'],['目标窗口','原合同50ms完整求解；表B.2正/负冲量也统计至50ms']],[82,433])

    page('全部25个测点与参考值')
    p('坐标单位m，法向从固体指向流体。表中到达为出版时钟ta，不是已核实的独立起爆到达真值。全部数值峰值和APE均缺失；标签检查的预设压力不得填入预测列。','small')
    rows=[['测点','(x,y,z) m','法向','峰值kPa','源ta ms']]
    for r in d['rows']:
        fmt=lambda v: ','.join(f'{x:g}' for x in v)
        rows.append([r['sensor_id'],fmt(r['position_m']),fmt(r['normal']),
                     f"{r['reference_peak_kpa']:g}" if r['source_valid'] else '不可靠',
                     f"{r['source_arrival_clock_ms']:.2f}" if r['source_valid'] else '缺失'])
    t(rows,[60,190,95,80,90])
    p('三维STL四个连通体闭合，全部25点与原坐标在序列化误差预算内对应。该证据仅针对采样面和接口；无物理压力波、完整求解窗口、材料健康或重复稳定性证明。','small')

    page('原文表B.2与定义冲突')
    p('PDF第119页（印刷B.2）。固定右半部分“Skott10 / läge#4”的最右“Försök”实验列，不能把Autodyn列作为当前blastFoam预测，也不能混入左半部分Skott7。')
    picture('source-table-b2.png',490)
    p('本轮重新核对全部24行×4项=96个非缺失标量与原文文本及渲染表；BA3C四项均为“-”，按作者说明保留为不可靠/缺失，不填0。')
    t([['FF02来源','峰值kPa','ta ms','正冲量Pa·s'],['表B.2 / shot10','119','2.43','141（至50ms累计正相）'],['原表2 / 早期15行表','119','2.55','67（第一正相）']],[155,75,75,210])
    p('两个到达数值与冲量定义差异保留，不择取更接近预测者。建议首版只考虑出版峰值作为必需精度指标；到达及冲量须另核时钟和提取定义。','small')

    page('材料映射与本题结论')
    picture('source-material.png',450)
    p('原文PDF第33页（印刷23页）§3.1.2和表3.2：作者以0.86×0.4=0.344kg纯PETN近似混合炸药；初期采用JWL，后续转为理想气体并分阶段映射到三维。该作者近似不等于实验实际装药为0.344kg纯PETN。')
    t([['已给出','尚不能由此唯一确定'],['ρPETN=1770kg/m³；D=8300m/s；CJ能量密度1.01e10J/m³；CJ压力3.35e10Pa','完整JWL的A/B/R1/R2/omega、初始e0及blastFoam起爆映射'],['空气ρ=1.226kg/m³、γ=1.4、p0=101300Pa','分阶段转气体/remap与当前求解器的一致性'],['出版峰值、已有几何及静态采样测试','50ms物理求解、全部25点波形、完成与模型健康证据']],[260,255])
    p('整题建议：参考来源和测点映射可保留；当前不具备“条件完整、参考可信且能稳定运行”的首版资格，建议暂缓。原因是材料/初场与物理结果缺失，完整参考时程缺失本身不作为阻塞。本轮不启动新求解或求解器修复。')
    p('固定目录case_reviews/A05包含原文完整PDF、原文页图、96项转录核对、25点映射与缺失预测表、接口原生文件和来源哈希。负责人可在当前会话对整题提出意见；未预填人工批准。','small')
    OUT.parent.mkdir(parents=True,exist_ok=True)
    SimpleDocTemplate(str(OUT),pagesize=A4,rightMargin=40,leftMargin=40,topMargin=35,bottomMargin=38,
                      title='A05完整人工审核资料',author='研究辅助整理').build(pdf.story,onFirstPage=footer,onLaterPages=footer)
    print(OUT)


if __name__=='__main__':
    main()
