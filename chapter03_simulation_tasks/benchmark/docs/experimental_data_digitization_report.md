# 实验图像数字化实际交付（2026-10-22）

本轮实际新增 **6 个提检索据包：5 条压力图像序列（4 条原生矢量路径、1 条局部栅格线），以及1份含5个归一化峰值的标量集**。其中3包对应当前候选条件（A02 IRSN0.27m、A04 day1/B1/trial2、A05 location4/FF02）。其余A05三面板属于不同location，仅保存来源审计用途。**人工独立复核0，正式可评分0**；不能将提取完成当成物理匹配通过。

机器统计与逐包哈希见 [experimental_data_digitization_report.json](experimental_data_digitization_report.json)。数值由实际CSV统计；没有生成实验替代波形，也没有读取参考基准/Agent结果来调整曲线。所有 `review.status=pending`，没有模拟人工点击或审批。

|任务/条件|原图定位|等级|实际新增曲线/测点|质量与用途|当前正式评分|
|---|---|---|---|---|---|
|A02 IRSN0.27m|Gavart2023 PDF9/印刷295，Fig16|R3|5个角度峰值（30/60/90/120/150°），1份标量集|原生紫蓝叉号中心，**对数**纵轴；moderate_confidence，人工待审|否；仅Pmax/Patm，无Patm时不转Pa|
|A03 Di200mm/series1|Kristoffersen2024/MendeleyV2|R1|本轮不新增描点|继续使用四次仪器原文件，不降级为R3|基线、time-zero及匹配待审|
|A04 day1/B1/trial2|Gajewski2020 PDF6/印刷390，Fig3右上|R2+R3|1条局部厚蓝压力线，137列|low_confidence；同色细冲量线、图例遮挡二次峰，禁止补全|否；峰/到达/冲量优先原表R2|
|A05 location4/FF02|Johansson2007 PDF8，Fig6右下|R2+R3|1条实验红矢量，3326原生点/1505显示列|原图路径moderate；列中点时序尖峰low_confidence；本地审核图不直接公开|否；R2优先峰与到达|
|A05其他location（不属于当前工况）|同Fig6左上/右上/左下|R3|3条实验红矢量|location1/2有早期尖峰与表差异，low；location3原生路径moderate；均不可套用于location4|否|
|A06 RP83/4-PartB|Fouchier机构会议PDF Fig10/12/13/14|尚未生成R3|0|web可读；本地403，失败HTML单独归档|否|
|A07|Brittle原文尚缺；Burrows2021为不同试验|无新增|0|不把69gPE4/可破坏木建筑试验冒称Brittle原测量|否|
|A08|ASI RECONASS一页案例报告；EC项目总结|无新增|0|已实际视检：结构损伤、AEM网格，无可标定流场压力图|否|
|A09|Xiao2021 DOI 10.1016/j.jobe.2021.103111预览|无新增|0|33压力计/5次试验由出版社摘要核实；全文及测点/曲线尚缺|否|
|B04/B07/B08|Beyer/Joachim表格、Fouchier公开研究|既有R2或文献定位|0|只支持对应独立同工况验证，不套到Basic修改变体|否|

## A02：对数纵轴的真实标量提取

实际从 [Gavart原文](https://link.springer.com/content/pdf/10.1007/s00193-023-01135-4.pdf) 的PDF矢量叉号提取，排除了ISL圆圈及其他距离的叉号。原PDF共3188638字节，SHA256 `32b79beef4caafc1a98bb44974e5b363d9daf47a8f00e439961a8d22d89a4fb9`。数据、原marker路径、4个对数刻度锚点、叠加图与重绘图在 [gavart_IRSN027_figure16](../references/experiments/round3-digitization/gavart_IRSN027_figure16/)。

|角度|Pmax/Patm（无量纲，图像提取）|
|---:|---:|
|30°|93.8607|
|60°|18.8807|
|90°|6.65534|
|120°|2.48614|
|150°|0.981099|

保留计算精度用于复现；这些小数位不代表仪器精度。纵轴标定使用0.1、1、10、100，拟合log10(value)，并由独立的两端点对数插值测试复算。半像素定位界限单独记录，既不冒称统计置信区间，也不覆盖作者重复试验误差条。

论文§2.3（PDF4/印刷290）确认源为手制半球Hexomax、IRSN41.5g、底部SA4201A起爆。50gTNT当量来自1.2能量等效比，不能据此替代Hexomax EOS。数字支架/源中心高度、密度/半径、Patm和传感器全局坐标仍未冻结。Fig14是IRSN1.6m与ISL3.2m，不作为当前0.27m波形。

复核图：

![Gavart Fig16真实标记叠加](../references/experiments/round3-digitization/gavart_IRSN027_figure16/digitization_overlay.png)

## A04：保留R2，局部R3不补全遮挡

本轮终于取得 [出版社真实全文](https://link.springer.com/content/pdf/10.1007/s00193-020-00936-1.pdf)，3174939字节，SHA256 `3d98a7ec06d4b15d05d388e0562a20f6d6e695d623d74ab8d80ecc59f80923b3`。PDF内Fig3原生栅格为1418×1638，优于685px网页图。提取 [day1/B1/test2](../references/experiments/round3-digitization/gajewski_day1_B1_trial2/) 的厚蓝压力线，薄蓝积分冲量线按厚度排除，重合/多簇列保留质量标记；图例区域明确遮罩，不追踪图例线。

实际交付137列、1.5–4.6607ms的**局部**可见轨迹。原生上沿峰50.1729kPa、表2试次2峰50.1kPa，差0.0729kPa；CSV列中心峰为45.9366kPa。上沿不是中心线峰，不能混报。完整NRMSE、完整冲量和二次峰评价均未解锁。原文§3明确零点为起爆，无平移；压力为incident overpressure，非壁面反射压力。R2的27试次转录保留，未让R3覆盖表格。

全文PDF3/印刷387确实写200g装药尺寸5mm×2.5mm×10mm，不是OCR错误：对应0.2kg所需密度1.6×10^6kg/m³。若单位为cm，以说明性密度1630kg/m³计算约0.20375kg，因此单位笔误是一种待审推断。**没有自动改成cm，也没有改任务源区**。原词及页图、计算在 [source_physical_audit.json](../references/experiments/round3-digitization/source_physical_audit.json)。

![Gajewski真实压力局部描点与坐标](../references/experiments/round3-digitization/gajewski_day1_B1_trial2/digitization_overlay.png)

## A05：精确矢量路径与有限时间分辨率分开

原论文是 [瑞典主管机构合法公开PDF](https://www.msb.se/siteassets/dokument/amnesomraden/krisberedskap-och-civilt-forsvar/befolkningsskydd/skyddsrum/vetenskapliga-artiklar/explosion-at-an-intersection-in-an-urban-environment.pdf)。实际图例：红色Experiment，黑色AUTODYN。路径提取精确筛选RGB(1,0,0)，排除红图例横线，保留原PDF drawing index与全部线段，不取黑色CFD。

|Fig6面板|原生路径峰kPa|显示CSV列中点峰kPa|R2表峰kPa|原生包质量|
|---|---:|---:|---:|---|
|location1/BA3L|71.5149|55.5848|63|low：早期尖峰与表不一致|
|location2/BA3L|298.7236|270.6858|271|low：早期尖峰与表不一致|
|location3/BB3L|53.9873|44.9182|54|moderate，独立人工待审|
|location4/FF02|119.1007|113.0358|119|moderate原路径；列中点尖峰low|

location4原生路径峰与表差0.0846%，**这不是显示CSV峰的误差**。PDF横坐标0.12pt量化形成重复time，FF02同x纵向范围最大约64.4kPa；列中点化会削弱窄峰。`native_path.csv`保留全部重复time原线段端点；`digitized_curve.csv`及`pressure_history_si.csv`只提供带同x上下界的显示/诊断序列。未把重复time静默转换成虚假的仪器采样频率。

FF02约0–50ms历史具有实际物理含义，但物理零点/触发对应、完整源EOS与几何匹配仍待审；没有寻优时间平移。论文表2冲量是50ms内**所有**正/负相的总和，不等于第一正相冲量。当前原生路径时间范围与显示中点积分仅作诊断，不能称完整已校准冲量。原文版权许可尚未独立确认，`source_panel.png`与overlay明确标为本地审计资产，公共发布应按provenance限制排除，必要时仅发布原定位和合法衍生数据。

完整图形复核位于 [FF02叠加图](../references/experiments/round3-digitization/johansson_location4_FF02/digitization_overlay.png) 与 [数字化重绘](../references/experiments/round3-digitization/johansson_location4_FF02/digitized_curve.png)。为保留版权边界，此处不嵌入原图派生面板。

## 尚未提取的来源及可操作的后续材料

A06机构会议版25页可通过web阅读，但当前机器HTTP403响应已保存为 `.denied.html`，绝不当PDF。精确定位为4-PartB T街口：Fig10冲量、Fig12峰、Fig13 RP83压力（C4/C6/C8/C10，200kHz滤波）、Fig14到达；C8距C6为450mm，C10距C6为800mm。Fig6/8是直街，Fig16是十字街，不混用。合法高分辨率本地原图取得后才能可重复描点，会议版也不自动当2017期刊版本。

A07原文未取得，官方说明和Burrows2021独立研究不混合。A08已有ASI一页报告实际复核为结构/AEM内容；EC [CORDIS原项目总结](https://cordis.europa.eu/project/id/312718/reporting) 主要是位移、应变、加速度与损伤监测，不能由此宣称有流场压力时序。A09 [出版社预览](https://www.sciencedirect.com/science/article/abs/pii/S2352710221009694) 确认五次试验、33压力计，合法全文仍缺，不绕过付费授权。

B04 Beyer表5、B07 Joachim表3–5保持R2；B07总压/侧压及完整窗口未匹配。B08直街实验与A06 T型分开。这些Basic变体的正式真值依然必须来自各自工况R0。

所有已有数据包均包含可直接打开的原面板/叠加/重绘、calibration锚点、pixel CSV、原始矢量或可重复分割脚本、质量JSON和哈希。研究者可用根工程的描点工作台导入相应原图，独立重复关键峰/到达，保留审核者身份和实际点击文件，再提交物理匹配、time/pressure依据和预先声明的不确定性上限。没有这些材料不冻结契约。

## 命令与实际检查

复现脚本位于 `references/experiments/round3-digitization/`：

```powershell
# 在benchmark目录，使用独立环境，不改变求解器环境
python -m venv .venv-digitization
.venv-digitization/Scripts/python -m pip install -r references/experiments/round3-digitization/requirements-digitization.txt
.venv-digitization/Scripts/python references/experiments/round3-digitization/extract_johansson.py
.venv-digitization/Scripts/python references/experiments/round3-digitization/extract_additional.py
python -m unittest discover -s tests -p test_round3_experimental_assets.py -v
python references/experiments/round3-digitization/build_inventory.py
```

本次实际解释器为`D:/anaconda3/python.exe`（Python3.11.5），PyMuPDF1.26.7、Pillow9.4.0、NumPy1.24.3、Matplotlib3.7.2；完整信息在 `references/experiments/round3-digitization/execution_environment.json`。实际提取调用设置 `$env:PYTHONPATH='D:/1/graduation-projects/.codex-runtime/pymupdf126'` 后运行上述两个脚本，默认Python没有fitz时请使用所列独立venv安装命令。图像和路径生成日志在相同目录。9项真实资产测试通过，覆盖PDF/哈希、对数校准独立复算、IRSN身份、原生/中点峰分离、重复time、局部数据禁完整评分、人工待审、血缘和原尺寸笔误保留。`asset-tests.result.json`记录真实进程returncode=0；首次PowerShell合并stderr出现NativeCommandError的shell日志也保留，不能误算成单测失败。

正式评测器使用真实四条Johansson资产的R3拒绝控制，证据见 [round3_r3_release_controls/report.json](validation/round3_r3_release_controls/report.json)。控制通过指正确拒绝未审数据，不能解释为实验验证通过。

<!-- ROUND4 UPDATE -->
## 第四轮视觉确认登记（2026-10-23）

A02 Gavart Figure16 IRSN0.27m、A04 Figure3右上day1/B1/trial2局部、A05 Figure6右下location4/FF02三组已登记visual_review_user_confirmed，且全部图/数据绑定与第三轮归档SHA256一致。原对话精确时间不可得，事件时间留空，只记录本次登记时刻；姓名/签名留空。

每组目录新增`visual_review_user_confirmation.json`，总索引`references/review/round4/visual-review-index.json`。不再要求这三组重复视觉核对；A05 location1–3仍未确认。原quality.review仍表示完整科学/测量质量审查pending，不能把它解释成撤销视觉确认。

原生119.1007kPa、表119kPa与重采样113.0358kPa仍分别保留；A02压力比不转Pa；A04局部不补全。新增正式可评分实验资产0，物理/测点/零点/提取限值未匹配。

<!-- ROUND5 UPDATE -->
## 第五轮适用性续查（2026-10-25）

三项原用户确认不变：A02 Figure16 IRSN0.27m标量、A04 Figure3右上day1/B1/trial2局部曲线、A05 Figure6右下location4/FF02。原CSV、图像、quality和历史提取/确认侧记不改，不扩展到A05其他location，不要求重复视觉审核。

实际工况缺口及原版本哈希见`references/review/round5/experimental-applicability.json`。A02补相对STL/五测点/超压定义，仍缺同工况Hexomax和Patm数值；A04尺寸矛盾未解。A05新官方报告的25测点R2表、24行可靠实验值、作者0.344kg纯PETN近似与50ms总冲量定义见`references/experiments/round5-johansson-msb450-shot10/`；它不替代旧描点，首正相冲量与总正冲量分别保留。完整模型/时钟等仍缺，正式新增可评分资产0。A04/A07候选不与原实验同工况评分。实际覆盖见`data_metric_coverage.json`及CSV。

