"""Render A01 evidence; numerical sensitivity is never labeled experimental accuracy."""
import json
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate
import build_a03_review_pdf as pdf

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'case_reviews/A01'
OUT=DATA/'output/pdf/A01_complete_review.pdf'
pdf.DATA=DATA/'evidence'


def footer(c,doc):
    c.setFont('MSYH',8);c.setFillColor(colors.HexColor('#637584'))
    c.drawString(38,23,'A01完整审核资料 | 2026-11-05 | 准确性与网格敏感性分别判断')
    c.drawRightString(A4[0]-38,23,str(doc.page))


def main():
    d=json.loads((DATA/'evidence/comparison_and_findings.json').read_text(encoding='utf-8'))
    p,t,picture,page=pdf.text,pdf.table,pdf.picture,pdf.page
    page('A01审核：已有结果，准确性未建立')
    p('本题为作者自建的双箱体刚性障碍物爆炸。原始数值输入完整，已有三点完整压力、独立重复运行和加密网格恢复结果；没有匹配的独立实验或已验证数值参考。技术建议：暂缓首版入选，保留工程资产。')
    t([['测点','粗网格峰值MPa','细网格峰值MPa','准确性APE'],*[[r['sensor_id'],f"{r['coarse_peak_overpressure_pa']/1e6:.6f}",f"{r['fine_peak_overpressure_pa']/1e6:.6f}",'不可评价'] for r in d['rows']]],[65,150,150,150])
    p('准确性MAPE：不可评价。三点预测齐全，但独立可信参考数为0；不能将细网格或重复运行直接改名为真值。')
    picture('grid-relative-differences.png',505)
    p(f"上图固定全部P1/P2/P3，以粗网格峰值为分母：100×|细-粗|/|粗|，三点均值{d['diagnostic_grid_mean_relative_difference_percent']:.2f}%。这是沿用旧比较方向的网格相对差异，不是相对实验参考的APE/MAPE；不套用30%/15%准确性分档，也不倒换分母以减小误差。",'small')
    p('独立重复：三点峰值相对差异均0%，完整导出CSV逐字节相同。这说明相同输入可重复，不说明该模型或压力结果准确。','small')

    page('设计原件、几何与测点对应')
    p('来源身份：tasks/A01/task.yaml与原始build记录，明确标注“Benchmark author design, not a reconstruction of a published experiment”。没有对应原论文，因此本包提供设计原件和实际配置，不借用其他论文工况。')
    picture('geometry-and-probes.png',500)
    t([['对象','固定条件'],['流体域m','(-0.6,-0.5,0) 至 (1.4,0.5,0.8)'],['箱体A / B m','A：(0.3,-0.3,0)至(0.5,-0.05,0.5)；B：(0.7,0.05,0)至(0.95,0.35,0.65)'],['爆源','球形C4，中心(0,0,0.30)m，半径0.075m，ρ=1601kg/m³；目标质量2.829200534kg'],['边界','地面及箱体刚性无黏滑移；其余边界开放；p使用pressureWaveTransmissive'],['粗/细网格','0.050m/12210单元；0.025m/97680单元；同名义几何与守恒球源'],['三点m','P1=(0.2,0,0.3)；P2=(0.6,-0.2,0.3)；P3=(1.1,0.2,0.3)']],[95,420])
    p('三点均为流场内部cellPoint静压采样，不是箱体表面反射压力计。实际controlDict和原生探针头部坐标一致；不借用其他case的patchProbes配置。','small')

    page('完整窗口的原生压力结果')
    picture('native-pressure-curves.png',500)
    p('压力=原生绝对静压p减固定101298Pa；保留负超压，无裁零、平滑、幅值缩放或时间拟合。粗网格1521点/测点，细网格合并2214点/测点，均覆盖0-1.5ms。重复运行与粗网格完全重合，未另画重复曲线。','small')
    p('峰值直接取各原生采样在全窗口内的最大值，不从绘图重采样曲线求峰。没有独立实验叠线；细网格曲线只用于数值敏感性审阅。','small')

    page('原始模型配置与特征定义')
    t([['项目','原始输入/证据'],['C4反应物','Murnaghan；ρ0=1601kg/m³；Gamma=0.25；pRef=101298Pa；K0=0；Cv=815J/(kg·K)'],['C4产物','JWL；A=609.77e9Pa，B=12.95e9Pa，R1=4.50，R2=1.4，ω=0.25；Cv=1400J/(kg·K)'],['起爆','linear激活；E0=9e9J/m³；vDet=7850m/s；points ((0 0 0.3))'],['空气','idealGas；γ=1.4；Cv=718J/(kg·K)；ρ=1.225kg/m³；输入U=0'],['初始状态差异','p=101298Pa，输入T=300K；按空气EOS有效T=287.925643795K，差12.074356205K。输入温度不能冒充EOS修正后的有效状态'],['求解','blastFoam6.2.0/OpenFOAM9；RK2SSP/Kurganov；初步长1e-8s，maxDeltaT=1e-6s，maxCo=0.5'],['观测','0-0.0015s；每时间步输出p；fixedLocations true；interpolationScheme cellPoint']],[95,420])
    p('实际controlDict关键原文','h')
    p('endTime 0.0015;<br/>fields (p); probeLocations ((0.2 0.0 0.3) (0.6 -0.2 0.3) (1.1 0.2 0.3));<br/>fixedLocations true; interpolationScheme cellPoint;','small')
    p('固定比较量与时间','h')
    t([['特征','当前可报告范围'],['峰值超压','max[p(t)-101298Pa]，固定全窗口和全部三点；独立参考尚缺'],['峰值时刻ms（非到达）','粗P1/P2/P3：'+ '/'.join(f"{r['coarse_peak_clock_s']*1000:.6f}" for r in d['rows'])+'；细：'+ '/'.join(f"{r['fine_peak_clock_s']*1000:.6f}" for r in d['rows'])],['到达诊断','旧比较以首次向上跨越1kPa线性插值；P1极早跨越受数值扰动影响。没有独立实验时钟，不据此给到达准确性MAPE'],['非零与完整性','所有数值峰值为正，仅可计算网格相对差；将来可信参考仍须核非零/近零规则。任一点或产物缺失均独立记失败']],[100,415])

    page('运行完成、重启血缘与健康边界')
    t([['运行','实际结束/采样','求解墙钟s','范围'],['粗网格','1.5ms；三点各1521条',f"{d['solver_wall_s']['coarse']:.2f}",'checkMesh通过、退出0'],['同输入重复','1.5ms；三点各1521条',f"{d['solver_wall_s']['repeat']:.2f}",'原生数组及CSV完全相同'],['细网格恢复','1.5ms；合并各2214条',f"{d['solver_wall_s']['fine']:.2f}",'仅恢复段耗时；首次尝试另存']],[90,165,90,170])
    p('细网格首次尝试未完成（到1.14425558ms），后从0.9ms保存检查点恢复。合并用旧段t≤0.9ms、恢复段t>0.9ms；连接处压力与时刻一致，无重复时刻，合并结果与导出CSV逐项一致。保留首次失败和恢复输入/收据，不用空的首次fine CSV替代完整结果。')
    p('细网格恢复预算7200s，恢复求解耗时7000.58s，尚未计首次尝试；不能宣称它满足原任务5400s预算，也不能把操作员恢复视为Agent端到端成功。当前无Agent任务成绩。','small')
    t([['保存末态','粗网格','细网格'],['T最小K',f"{d['operator_solver_completion']['coarse']['final_saved_T_min_K']:.3f}",f"{d['operator_solver_completion']['fine']['final_saved_T_min_K']:.3f}"],['T最大K',f"{d['operator_solver_completion']['coarse']['final_saved_T_max_K']:.3f}",f"{d['operator_solver_completion']['fine']['final_saved_T_max_K']:.3f}"],['最大日志Co','0.302418','0.501931']],[180,167,168])
    p('细网格末态Tmax≈104194K（约10.4万K）是实际保存场诊断，缺少该温区的EOS/热容适用依据；不能因p、ρ、T有限且正就宣称物理健康。粗网格保存场约113-4874K，同样不是全过程/RK阶段验证。')
    p('既有公共Kurganov/Riemann激活输运及热力学重置风险未解除；本题没有直接证实早期非正温度的记录，不将其他题的0K现象归为A01已观测事实。本轮仅整理审核，不修复、不新增求解。','small')

    page('整题建议与可追溯资料')
    t([['审核项','结论'],['条件与测点','作者自建原件齐全；三点、初边界及计算窗口可复核'],['已有结果','粗网格和重复完成；细网格经操作员恢复完成；全部三点保留'],['准确性','独立可信参考数0；逐点准确性APE和三点MAPE均不可评价'],['数值敏感性','粗细峰值差60.80%/134.85%/1092.10%，均值429.25%（分母粗）；不作准确性分档'],['主要阻塞','参考资格未建立、较大网格差异、细网格高温适用性和公共模型风险未解除'],['技术建议','暂缓首版入选；保留任务、原生压力和重复性资产。未获人工意见前不改写为已批准或已淘汰'],['后续范围','另行建立独立参考或经验证的数值参考资格；若补仿真，固定三点逐项交付APE/MAPE及完成证据。本轮不扩展求解器修复']],[100,415])
    p('拟定30%/15%只用于可信匹配参考上的各指标MAPE。当前缺的是参考资格和已知技术问题，缺完整实验时程本身不作为阻塞。任务完成、准确性和模型健康分别记录。')
    for label,rel in [('原始题面与全部材料/条件','sources/tasks/A01/task.yaml'),('原始合同（未冻结新口径）','sources/references/contracts/A01.yaml'),('全部数值、缺失准确性与诊断定义','evidence/comparison_and_findings.json'),('三点逐项对比CSV','evidence/comparison_all_3.csv'),('旧粗细网格比较原件','sources/references/review/round3-numerical/A01-coarse-fine.json'),('末态场诊断和完整运行收据','simulation/A01-fine/A01-fine-audit.json'),('公共模型机制原记录','sources/references/review/round6/C4-mechanism.json'),('逐文件来源与SHA256','archive_manifest.json')]:
        p(f'<link href="{(DATA/rel).resolve().as_uri()}" color="#245D8D">{escape(label)}</link>','small')
    p('每题独立目录case_reviews/A01保存设计/配置原件、原生压力、运行/重启收据、日志、全部图表、完整PDF和复算配方。实际场文件仍由原运行收据逐文件哈希绑定；不复制为新的独立Gold。','small')
    OUT.parent.mkdir(parents=True,exist_ok=True)
    SimpleDocTemplate(str(OUT),pagesize=A4,rightMargin=40,leftMargin=40,topMargin=35,bottomMargin=38,
        title='A01完整人工审核资料',author='研究辅助整理').build(pdf.story,onFirstPage=footer,onLaterPages=footer)
    print(OUT)


if __name__=='__main__':main()
