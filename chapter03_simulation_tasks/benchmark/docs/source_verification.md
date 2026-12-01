# 第三轮来源与提取核验

A02 Gavart 与 A04 Gajewski 本轮已取得具有真实PDF头和全文的合法出版社文件，旧挑战页和访问失败保留历史身份。
A05继续使用已有机构全文，四条实验红色矢量路径保持各自爆源位置身份，只有位置#4是当前候选工况；没有虚构其他测点时序。
A04出版表仍为R2；图上局部波形为R3。A02提取为IRSN特定尺度/源距下无量纲压力比，不将未核实Patm擅换为1bar，也不混用ISL。
A03原始作者数据继续保留R1。B04/B07/B08的实验资料不套作修改变体真值。
全部新增来源、原PDF/图和衍生物哈希已纳入sources/registry.yaml；具体失败、工况和数据适用边界见[数字化报告](experimental_data_digitization_report.md)。
取得全文或完成R3提取均不自动升级source_verified：源条件、几何、测点及模型仍须闭环核对。

<!-- ROUND3-SOURCE-END -->

# 来源核验与缺口

2026-10-22 续建核验更新（下方2026-10-21表格为历史记录）：

- 通过官方Git历史恢复了真正存在过的 `validation/blastWall` 与 `validation/expValidation`，提交 `e12c418f42d5bdbb8ed7d827f2c820a0a4448dcb`，35文件及许可逐文件哈希归档于 `parent_cases/historical/`。它们不在锁定6.2.0提交，不能当作当前教程。旧EOS字典需要迁移；README引用不等于原实验定义已经核实。
- B03母案例和两个变体均完成原目标5e-4 s真实求解，母案例约1755秒求解器墙钟时间。旧120秒试跑保留，没有缩短结束时间。官方README指出TNT活化参数为说明性值，不能宣称材料反应标定；实际两相活化和相界限诊断另存，B03-1微小负alpha未自动豁免。
- 从[DTIC公共馆藏镜像](https://archive.org/download/DTIC_ADA367244/DTIC_ADA367244.pdf)恢复Joachim等1999年SL-99-5原报告，100页、3481205字节。核对PDF10-14的腔室/通道、触发和测点；PDF43-45的三次0.11kgC4试验42行表已转录至 `references/experiments/joachim-1999/`。报告称比例15.52，打印直径5.64/.364的算术差异分别保留，不使用笼统15.0做数值缩放。AB7/AB9为总压，AB6/AB8为挡板小室侧压，当前数值点不能静默代换；5ms不覆盖原文长时冲量。修改源/通道的变体仍只用自身数值参考基准。
- 从[DTIC单篇公共馆藏镜像](https://archive.org/download/DTIC_ADP005331/DTIC_ADP005331.pdf)恢复Beyer1986原文，32扫描页、2279927字节，含ADP005331组件说明及pp767-797；ADA181274仍是会议卷。Test4固定为8lbC4/无棚，表5的17个有效测点及1个缺失行在 `references/experiments/beyer-1986/`。逐页核查纠正OCR的172ft误识112ft和7.80psi误识1.80psi；原扫描/OCR不改。该单墙试验不直接验证B10双墙，当前B04作者候选也非同工况。
- `docs/building_geometry_audit.json` 核实 L_Wall 为20三角面的闭合L形模型；两个building教程均是同一建筑内部爆炸，不能直接当作外部单体与建筑群。B05/B06另建三维单体/真实三建筑候选，明示作者设计。
- A03的六份Mendeley原文件不变。`trigger_and_baseline_audit.json` 逐重复保留触发通道、初值、尾段漂移与试次003异常依据。选定Di200mm/series1；论文中事后对齐不移植到评分。钢筒及外部传播域、两开口和三个壁面采样点已构建并真实运行；实验物理零点与基线校准仍缺，不能计算已校准实验误差。
- A04已从[出版社PDF](https://link.springer.com/content/pdf/10.1007/s00193-020-00936-1.pdf)表2转录27试次，定位PDF第4页/印刷p388；表4工况在p393。私有CSV与提取说明在 `references/experiments/gajewski-2020/`。固定day1/200g/B1试次1–3；源尺寸mm与质量矛盾、到达定义和积分窗口仍未解决。CSV是出版表转录，不是原始时序。
- A05已取得[瑞典主管机构保存的论文PDF](https://www.msb.se/siteassets/dokument/amnesomraden/krisberedskap-och-civilt-forsvar/befolkningsskydd/skyddsrum/vetenskapliga-artiklar/explosion-at-an-intersection-in-an-urban-environment.pdf)，本地354354字节PDF及全文已归档。依据图1–2恢复四个2.3m立方体、2.3m街宽及位置#4的25测点；公共STL与坐标变换在 `assets/A05/`。表2实验列15测点已转录。装药实验材料与数值PETN模型有差别，JWL完整参数缺失，不能把TNT当量代替EOS；全部转录仍待独立复核。
- A06已通过[作者机构25页会议论文](https://oaktrust.library.tamu.edu/bitstreams/756be5bb-a470-4115-8ea7-0a3ed40a5b90/download)核验 configuration4-PartB 专属T型场景。本地下载仍403；会议版不自动等同期刊版。固定候选RP83，保留PETN70/80mg冲突；测点相对距离不能直接当全局坐标。详见 `sources/downloaded/fouchier-conference-web-verification.json`。
- A02另找到作者机构学位论文线索，但本地请求返回机构维护页，未当成已下载PDF。A07 CORD DOI/API线索仍未得到Brittle原论文，学位身份不确定；A08的机构/合作方介绍不提供完整压力case；A09只核到出版摘要/机构身份，不冒称几何与33测点已获得。
- 补充取得[Burrows/Forth/Sheldon2021相关复现原文](https://www.iieta.org/node/14069)，16页及Figure1已归档于 `sources/downloaded/burrows-2021-*`。该文References8–10区分Brittle原研究与后续不同试验，不能把CORD8175026当作Brittle原始数据；DataCite查询也返回404。此相关试验存在建筑破坏，未被采用为A07新工况，未增加A07来源核实或参考基准计数；详细边界见 `references/experiments/burrows-2021/primary_source_verification.json`。

仍无实验比较任务正式ready。自建数值参考、论文表转录、原始实验压力、旧版官方输入及经科学验收参考基准各自标注，不能互相替代。

## 2026-10-21 历史核验记录

原始URL/DOI、访问时间、许可、大小、SHA256和失败执行记录在[registry.yaml](../sources/registry.yaml)。公开原文、数字化数据、原始记录、完整可运行case分别记录。HTTP200的Client Challenge和OpenReview验证页没有当作论文原文。

| 任务/依据 | 本次核对到的内容 | 未取得/未确认 |
|---|---|---|
| B01/B02/B03/B05/B06 | 官方blastFoam6.2.0 commit `4e6ee07a0c1fc4629ee7206804f4f1fe802ec64c`；freeField、twoChargeDetonation、building3D、building3DWorkshop的76个输入文件与上游Git blob逐份一致 | B01 freeField含地面壁面，需另派生自由场；B05 L_Wall几何语义待验；B06不能把Workshop名称当建筑群验证；仅B03试跑且未完成 |
| B04/B10，Beyer1986 | [NTRL原始条目](https://ntrl.ntis.gov/NTRL/dashboard/searchResults/titleDetail/ADP005331.xhtml)：单篇ADP005331，31页；AD-A181274是会议卷，pp.767–797 | 正文/定量数据与母案例未取得，自动下载403；不能仅引用会议卷号当独立报告已下载 |
| B07，Joachim1999 | [官方ERDC验证介绍](https://www.blastfoam.org/examples/erdc-internal-blast-test/)已归档；DTIC候选ADA367244取得失败 | 原报告与测点波形未核实；6.2.0无expValidation目录；internalDetonation不得自动当作ERDC复现 |
| A03 | [数据V2](https://data.mendeley.com/datasets/zv7y78twd9/2)，DOI `10.17632/zv7y78twd9.2`，CC BY4.0，作者Kristoffersen/Hauge；四个Di200mm/series1原始TXT、示意图、论文共6文件，约13.1MB；全部匹配发布者SHA256 | 超压基准、物理time-zero、法向/patch映射及材料模型尚未冻结，暂不计算真实实验误差 |
| A03论文 | [DOI](https://doi.org/10.1007/s00193-024-01161-w)，从数据集取得真实PDF，§2.1/图2定义几何与测点；0.5MHz；§2.2排除test3异常；§3.2.4限制冲量比较 | 已发现原文对齐方法不宜直接移植；处理只做Bar到Pa，不做最佳平移或漂移修正 |
| A02 | [Gavart2023原文](https://link.springer.com/article/10.1007/s00193-023-01135-4)打开；半圆柱、两实验尺度、压力传感器与图表已核对 | 本地HTTP取得挑战页；没有下载到原始波形，也未完成图表数字化 |
| A04 | [Gajewski/Sielicki2020原文](https://link.springer.com/article/10.1007/s00193-020-00936-1)打开；表2为峰值/到达时间/冲量，表4为试次条件，图3–5压力曲线；测量为incident而非wall reflected pressure | 表格单独下载不可用，本次未转录数值；原始传感器文件未取得。原文源区尺寸与质量疑有量纲冲突，需回看图/PDF，禁止照抄明显不一致数值 |
| A05 | [作者机构原始页面](https://research.chalmers.se/publication/203342)核实Johansson/Larsen/Laine、2007、四箱体、1:5和25压力测点 | 未取得完整论文/几何和原始传感器文件；不能称raw可用 |
| B08/A06 | Fouchier DOI `10.1016/j.jlp.2017.06.021` 的Crossref出版元数据与作者已归档 | 正确PII `S0950423017303200`全文被403，初次另一个PII查询失败保留为访问尝试；工况/测点/时序未验证 |
| A07 | [官方cityscape说明](https://www.blastfoam.org/examples/cityscape-modeling/)已归档；CORE候选PDF403 | Brittle题名、学位类型、出版单位仍不确定；不能按冲突二手引文断言硕士或博士，更不能声称精确复刻真实道路 |
| A08 | [官方RECONASS说明](https://www.blastfoam.org/examples/reconass-explosive-test.md/)与报告线索已归档 | 未找到完整可运行case、几何和原始测点压力；视频、结构监测或截图不当作压力CSV |
| A09 | Xiao DOI `10.1016/j.jobe.2021.103111` 的出版题名、作者、2021年信息已通过Crossref核实 | 原文、33测点细节、原始记录未取得；不能评价刚性流场模型不覆盖的结构损伤 |
| A01/A10/B09 | 明确self-designed / gold-numerical规划 | 无实验来源且不伪造；几何、目标工况与数值参考须独立验证 |

本次全部30任务仍blocked，来源论文已打开或有原始文件并不代表整道任务source_verified或ready。替代路径保持同ID/同物理覆盖：B01派生无地面自由场母案例；B04/B07恢复报告匹配的墙/ERDC案例；B06构建真实多建筑母案例。其余不足逐题列在outstanding_issues.md，未悄悄替换场景。

<!-- ROUND4 UPDATE -->
## 第四轮来源实际执行记录（2026-10-23）

见`sources/round4/`及`references/review/round4/source-integrity/verification.json`。A06会议PDF本地403、期刊OA元数据closed；A07 CORE/Cranfield403；A09出版社403、OA元数据closed。A08 CORDIS官方最终报告HTTP200，但未含可直接匹配的压力数组；pilot简报HTTP200两次返回相同1MiB无EOF并解析失败，Range返回200而无Content-Range，未拼造完整文件。没有新增可用于正式实验误差的条件。

<!-- ROUND6 UPDATE -->
## 2026-10-27 第六轮来源与测点核查

新增实际原生证据：A02半圆柱和A05四立方体surfaceCheck闭合；A05原25坐标、原表面法向对应的patchProbes表面身份全部通过，未使用任意epsilon偏移。它是规定压力标签的采样测试，不是实验压力或参考基准。

A02的Hexomax EOS/支架/全局源坐标/Patm、A04 TNT质量尺寸矛盾、A05材料初场与时钟、A06 RDX/PETN冲突、A07原Brittle数据、A08不完整原文和A09完整试验映射仍未解决。已有PDF未重复下载；来源缺项不填推测参数。完整30题来源记录见`references/review/round6/source-verification.json`。

