# 新增开源爆炸场景与轻量验证扩展调研清单（2026-11-24）

本文为第 3 章（DSH 领域仿真评估）与第 4 章（CFD-RSI 轻量自改进迭代）共用算例库的 Phase 1 扩展调研清单。配合 [视觉波形与扰动趋势一致性审核口径（v2）](human_review_guide.md#5-视觉波形与扰动趋势一致性审核口径v22026-11-24) 与 [2026-11-24 视觉趋势集中审核包](../case_reviews/visual_trend_review_20261124.html) 使用：历史已入库场景与冻结 APE／MAPE 数据全部保持不变，本清单仅补充已核验开放获取（Open Access）论文来源与本地轻量算例梯队，用于后续复现与分端调度规划。

## 1. 核验后的开放获取（OA）文献扩展候选（12 篇）

以下文献均于 2026-11-24 通过 Crossref / arXiv 核验其 DOI／arXiv 编号、期刊／预印本身份、开放许可（CC-BY 4.0 或 arXiv 公开全文）及原始摘要细节，尚未下载全文精读或完成 CFD 复现（仅作候选调研排序）。

| 编号 | 物理场景与新增覆盖 | 文献身份与许可 | 关键对照要素与视觉趋势重点 | 建议求解器与算力层级 | 优先级 |
|---|---|---|---|---|---|
| N01 | 船舱两层机舱内爆（LNG／石脑油） | Zhao 等，*Fire* 2025 · `10.3390/fire8030115`（CC-BY 4.0） | 原文直接使用 **OpenFOAM-9 + blastFOAM**；重点比对机械设备吸收与反射导致的直达波／反射波交汇多峰及通风道／集控室压力分布趋势 | `blastFoam` · C 集群 3D / MPI | P1 · 极高 |
| N02 | 多点起爆／延时起爆激波管 | Chen 等，*Sensors* 2023 · `10.3390/s23104743`（CC-BY 4.0） | 实测＋数值对比单点、多点同时、6 点延时（`<10 ms` 与 `>10 ms`）下管壁聚焦峰值与喷口衰减趋势 | `blastFoam`（对应 `twoChargeDetonation` / `delayedDetonation`）· Linux 准 2D 或 C 集群 | P1 · 极高 |
| N03 | 加氢站蒸气云爆炸与防爆墙减压 | Kang 等，*Energies* 2022 · `10.3390/en15207556`（CC-BY 4.0） | 原文基于 **OpenFOAM** 复现 SRI 空间爆炸试验并比较防爆墙前后超压削减趋势与波前到达顺序 | `blastXiFoam` / OpenFOAM · Linux 轻量 2D 或 C 集群 3D | P1 · 高 |
| N04 | 外部 C4 爆炸作用下的钢制隧道响应 | Hung 等，*Applied Sciences* 2020 · `10.3390/app10186166`（CC-BY 4.0） | 实测＋数值验证比例距离 `2.15–3.26 m/kg^(1/3)` 下隧道内测点超压时程上升陡度与反射衰减趋势 | `blastFoam` · C 集群 3D | P2 · 高 |
| N05 | 隧道内爆炸衬砌反射超压分布 | Li 等，*Buildings* 2026 · `10.3390/buildings16163243`（CC-BY 4.0） | 装药质量 $M$、偏心距 $X$、长高比、倾角 $\theta$ 与隧径 $D$ 引起的对称破缺与沿环向峰值分布趋势 | `blastFoam` · 2D 横截面轻量预演 / C 集群 3D | P2 · 中高 |
| N06 | 高处起爆冲击波对燃料储罐作用 | Monaldi 等，*Mecánica Computacional* 2025 · `10.70567/mc.v42.ocsid8335`（CC-BY 4.0） | 原文直接使用 OpenFOAM **`rhoCentralFoam`** 模拟不同炸高球爆，关注马赫杆形成、地面反射叠加及罐壁局部峰值随炸高变化趋势 | OpenCFD **`rhoCentralFoam`** · Linux 本地 2D 轴对称／窄 3D | P1 · 极高（本地可跑） |
| N07 | 环形拱顶密闭腔室汽油-空气爆炸 | Jiang 等，*Energies* 2023 · `10.3390/en16196944`（CC-BY 4.0） | $R=900\text{ mm}$ 环形拱腔实验，超压一阶导数呈现典型四阶段特征及火焰—压力波碰撞二次增压峰 | `blastXiFoam` / `XiFoam` · C 集群 | P2 · 中 |
| N08 | 井下隧道甲烷爆炸与避难硐室门前反射 | Zhang 等，*Applied Sciences* 2016 · `10.3390/app6050145`（CC-BY 4.0） | 巷道传播波与避难硐室正面 ~2× 反射超压（0.64 MPa 级）及各部位压力时程阶跃变化趋势 | `blastFoam` / `blastXiFoam` · C 集群 | P2 · 中 |
| N09 | 柱形与锥形聚能装药近场波参量 | Mejía 等，*Mathematics* 2022 · `10.3390/math10183261`（CC-BY 4.0） | 实验＋数值对比长径比 $L/D$ 与起爆朝向对轴向／径向超压方向性的影响，可与现有 A04／Denny 非球源形成机制对照 | `blastFoam` · 2D 轴对称（Linux 轻量）＋ 3D | P2 · 中高 |
| N10 | 尖锐浸没边界法（IBM）与 `blastFOAM` 耦合验证 | Pandey 等，arXiv 2026 · `arXiv:2602.15404v1`（arXiv） | 基于 **`blastFOAM` 库** 验证超声速楔形体、圆柱、翼型、球体与移动活塞激波反射（极适合高马赫数绕流与数值格式消融检验） | `blastFoam` · 2D 轻量本地 / 开发基准 | P2 · 中高 |
| N11 | 含能材料冲击起爆（SDT）OpenFOAM Euler 验证 | Dinh 等，*Aerospace* 2025 · `10.3390/aerospace12030214`（CC-BY 4.0） | OpenFOAM 多相欧拉＋JWL／Mie-Grüneisen 状态方程验证 Pop 曲线与殉爆临界隔板厚度 | 多相欧拉 / `blastFoam` · 1D/2D 轻量研究向 | P3 · 中（第 4 章对比参考） |
| N12 | 喷射火诱发液化石油气罐 BLEVE 与缓解 | Davidy，*ChemEngineering* 2018 · `10.3390/chemengineering3010001`（CC-BY 4.0） | 容器超压泄爆与热致 BLEVE 风险评估入口（补充物理爆炸与减缓情景参照） | 多物理场 / CFD 参考入口 · 需进一步核查测点曲线 | P3 · 储备调研 |

## 2. 本机可快速复用的轻量 1D／2D `blastFoam_tutorials` 阶梯（面向开发与第 4 章 CFD-RSI）

现有语料库 [blastFoam_tutorials](../../../raw-corpus/blastfoam/blastFoam_tutorials) 已内置以下高性价比 1D／2D 典型算例，无需大规模 3D 集群机时即可作为功能核验、格网收敛和第 4 章 RSI 状态转移试金石：

| 教程路径（相对 `blastFoam_tutorials`） | 维数与核心机制 | 推荐定位与算力边界 |
|---|---|---|
| `blastFoam/shockTube_tabulated` | 1D 激波管与查表状态方程／波系演化 | 最小秒级 smoke 与数值格式（`HLLC` / `Kurganov`）及 `probes` 配置验证 |
| `blastFoam/axisymmetricCharge` | 2D 轴对称触地装药爆炸、地面反射与比例距离衰减 | 验证 `setRefinedFields`、楔形边界及径向传感器衰减斜率 |
| `blastFoam/freeField` | 1D 自由场球对称基准与 Kingery–Bulmash 趋势对比 | 检查峰后负压相、`maxCo` 时间步稳定性及数值耗散 |
| `blastFoam/triplePointShockInteration` | 2D 三波点激波干涉（高分辨率间断捕捉） | 视觉检查二次反射／滑移面与 `fvSchemes` 通量限制器敏感性 |
| `blastFoam/twoChargeDetonation` / `delayedDetonation` | 双装药与延时双起爆波前会合／叠加 | 直接衔接 N02 多点延时起爆物理现象，成本远低于 3D 隧道 |
| `blastFoam/internalDetonation/internalDetonation_withObstacle` | 2D 内部受限舱室＋障碍绕射多次反射 | 对应舱室内部反射与绕射双机制的低成本 2D 开发替代算例 |
| `blastXiFoam/deflagrationToDetonationTransition` | 反应流爆燃转爆轰（DDT） | 面向 N03 / N07 气体爆炸扩展的前置验证算例 |

## 3. 分阶段补跑建议与算力边界说明

1. **零新增机时（立即可批复）**：先通过 [visual_trend_review_20261124.html](../case_reviews/visual_trend_review_20261124.html) 对已跑完的 8 个既有场景（尤其 `Xiao2019-SteelPosts-M1V3`、`Anthistle2016-QuarterCell-A2`、`ERDC-SL99-5-0p11kg`、`Fouchier2020-Channeling-RP80`、`A02`、`Beyer1986-Test4`）按 v2 视觉趋势口径进行审核签字。
2. **Linux 控制机本地可验证层（4 CPU / 4 GiB / 180 s 配额限制内）**：
   - 当前 Linux 运行时为 OpenCFD OpenFOAM 2412（含 `rhoCentralFoam`，暂不含 Foundation-9 体系的 `blastFoam`），因此 **N06 储罐高空 `rhoCentralFoam` 2D 轴对称算例** 及通用网格／诊断／后处理任务可直接在现环境测试。
   - 若需在 Linux 本地运行上述 `blastFoam_tutorials` 1D／2D 算例，需另建与 Foundation OpenFOAM-9 配套的隔离环境（详见第 3 章 Phase 1 升级评估报告）。
3. **C 集群 XYFS02 扩展层（恢复授权额度与 MPI 后）**：优先回收 `visual_trend_review_20261124.html` 排定的 8 个已数字化储备场景（P1 `Tyas2011-FiniteTarget-6m`、`Isaac2024-Prefractal-PFI3-SoD125`、`Farrimond2025-MicroBlast-Irregular`、`Gichon2024-ShockTube-Step-M17`），再从本清单 P1 文献中选取 **N01（`Fire` 2025 船舱机舱 `blastFOAM`）**、**N02（`Sensors` 2023 多点激波管）**、**N03（`Energies` 2022 加氢站防爆墙）** 与 **N04（`Applied Sciences` 2020 钢隧道外爆）** 进行 PDF 精读、曲线矢量化抽提与算例构建。
