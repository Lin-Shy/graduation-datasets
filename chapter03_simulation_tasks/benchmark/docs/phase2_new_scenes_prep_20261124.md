# 第 3／4 章 Phase 2 场景扩展准备与 Foundation OpenFOAM-9 + blastFoam 本地闭环报告（2026-11-24）

本文记录 2026-11-24 第 2 阶段围绕第 3、4 章共用仿真评测集与求解栈统一所完成的架构锁定、文献核查及本地 `blastFoam` 全链路实测结果。

## 1. 核心求解栈统一锁定声明

按照 2026-11-24 用户明确指示：**第 3、4 章核心求解栈统一锁定为 Foundation OpenFOAM-9 + `blastFoam`**（本地系统级 `/data/OpenFOAM/env.sh` 与 C 集群 `/XYFS01/sysu_pww_2/` 同属该体系）。

- 停止使用原本地 conda `OpenCFD OpenFOAM 2412 (h946d6a9_1)` 运行 `N06 (rhoCentralFoam)` 或新增任何 OpenCFD 2412 专属算例。
- 此前评估过的 OpenCFD 2412 私有副本（`workspace/runtime/openfoam` 等）已在系统级 `/data/OpenFOAM/` 与 `simulation_cli` 解耦验收通过后按多版本清理规则移除。

## 2. 既有 v2 视觉趋势增补入库汇总

历史 v1 冻结算例（[approved/README.md](../approved/README.md)，9 场景）及全部历史 APE/MAPE 数据保持原封不动；经用户按 [v2 视觉波形与扰动趋势一致性口径](human_review_guide.md#5-视觉波形与扰动趋势一致性审核口径v22026-11-24) 签字通过，[approved_v2_20261124/README.md](../approved_v2_20261124/README.md) 已正式增补 **6 个场景**（合并可用算例共 **15 个**）：

- **增补入选（6 个）**：`Xiao2019-SteelPosts-M1V3`（V2-01）、`Anthistle2016-QuarterCell-A2`（V2-02）、`A02`（S03 · ISL 代表工况）、`Beyer1986-Test4`（S08）、`ERDC-SL99-5-0p11kg`（S09）、`Fouchier2020-Channeling-RP80`（S13）。
- **暂留作开发／补充对比（2 个）**：`Denny2022-Corner400g`、`A04`（按预检建议保留于 `case_reviews/`）。
- **可视化审核页**：[visual_trend_review_20261124.html](../case_reviews/visual_trend_review_20261124.html)（51 项相对链接校验通过，0 断链）。

## 3. OA 文献全文获取进展与物理参考参数归档

基于 [new_explosion_scenes_survey_20261124.md](new_explosion_scenes_survey_20261124.md) 的 12 篇已核验 OA 文献候选，对 P1 优先条目开展了开放原文核查：

| 候选编号 | 文献身份与 DOI | 下载／归档状态 | 对后续 Foundation-9 / `blastFoam` 扩展的参考定位 |
|---|---|---|---|
| **N06** | Monaldi 等，*Mecánica Computacional* 2025（XLII, pp. 1059–1068），`10.70567/mc.v42.ocsid8335`（CC-BY 4.0） | **已下载并提取全文**（10 页 PDF 与 UTF-8 文本归档于文献库 `monaldi2025_rhocentralfoam_tanks.{pdf,txt}`） | **仅作后续 Foundation OpenFOAM-9 + `blastFoam` 高空起爆—地面马赫杆—圆柱储罐适配参考**，不用 OpenCFD 2412 `rhoCentralFoam` 复跑。 |
| **N01** | Zhao 等，*Fire* 2025，`10.3390/fire8030115`（CC-BY 4.0） | **直链返回 HTML 反爬/JS 校验页**，按合规范则立即停止并如实记录未获取全文 | 原文直接使用 OpenFOAM-9 + `blastFOAM`，待后续通过人工浏览器获取 PDF 后再抽取船舱两层机舱算例曲线。 |
| **N02** | Chen 等，*Sensors* 2023，`10.3390/s23104743`（CC-BY 4.0） | **直链返回 HTML 反爬/JS 校验页**，未绕过，未获取全文 | 可用现有 `blastFoam_tutorials/blastFoam/{twoChargeDetonation,delayedDetonation}` 作为准 2D 先导算例。 |
| **N03** | Kang 等，*Energies* 2022，`10.3390/en15207556`（CC-BY 4.0） | **直链返回 HTML 反爬/JS 校验页**，未绕过，未获取全文 | 对应反应流防爆墙情景（`blastXiFoam`），后续人工补录 PDF 后构建。 |

### N06 文献已提取核心几何与边界参数（Monaldi 等 2025，仅作 `blastFoam` 移植参考）

- **目标储罐**：圆筒型常压燃料储罐，高 `12 m`、直径 `15 m`；起爆中心至罐前壁水平距固定 `30 m`（`2D`），边界裕度收敛工况（Caso 3）右侧及后方留空 `0.75 D` / `0.75 H`（正文基准算例为 `11.25 m`）。
- **起爆高度与当量**：研究高度 `H = 0.0, 2.4, 4.8, 7.2, 9.6, 12.0 m`（Caso 1–6；Fig. 7 亦展示 `3.6 m`），等价 TNT 能量 `650 kg`（撞击前入射超压约 `70 kPa`）。
- **数值与边界设置**：对称面 `symmetryPlane`（前、左）；无反射出口 `waveTransmissive`（右、顶，`p_0` 与零速）；地面与罐壁 `slip` 速度＋`zeroGradient` 压力（无黏）；`maxCo = 0.5` 收敛；储罐表面监测点覆盖 11 个高度（`0–12 m`）× 19 个环向角（`0°–180°`），共 `209` 个测点。
- **关键物理趋势（视觉／结构特征基线）**：`209` 个测点中峰值超压与峰值正相冲量无一例出现在 `H = 0 m` 地面起爆，多集中于 `H = 9.6 m` 与 `H = 4.8 m`；在 `H ≥ 7.2 m` 时形成显著地面反射马赫杆（Mach stem），并与入射/罐壁反射波交互导致罐体下半部（`68%` 峰值位于 `h < 6 m`、`53%` 位于 `h < 3.6 m`）局部冲击放大。

## 4. Linux 本地 `blastFoam` 全链路轻量实测（`shockTube_tabulated`）

基于系统级 `/data/OpenFOAM/env.sh`（Foundation OpenFOAM-9 + `blastFoam`），在 Linux 本地通过 `simulation_cli` 与新增只读领域工具链完整完成闭环验证 `blastFoam_tutorials/blastFoam/shockTube_tabulated`（`500` 个六面体单元 `(500 1 1)`，查表状态方程 `tabulatedMG` / `eTabulated`，`endTime = 0.02 s`，在 `system/controlDict` 增加 `probes` 函数对象加载 `libsampling.so`，测点 `(60 0 0)`、`(70 0 0)`、`(80 0 0)`）：

1. **`blast_preflight_check`（`blockMesh` 前与后）**：均返回 `ok = true`、`errors = []`、`warnings = []`。
2. **`simulation_cli` 串行任务链（均为独立算例快照）**：
   - `blockMesh`：`completed`，`exit_code = 0`；
   - `checkMesh`：`completed`，`mesh_ok = true`；
   - `setFields`：`completed`，`exit_code = 0`；
   - `blastFoam`：`completed`，`exit_code = 0`，请求 `cpus = 2, memory_mib = 2048, short_test = true, timeout_seconds = 120`，实际墙钟耗时 `20.55 s`（推进至 `t = 0.02 s`，产出 `482` 步连续压力采样）。
3. **`pressure_probe_summary`（`ambient_pa = 100000.0`）实测结果**：`has_nonfinite = false`，3 个测点激波到达时间随下游距离严格单调递增、超压平台与教材验证参考（~`303.15 kPa`）一致：

| 测点编号与坐标 | 采样点数 | 激波到达时间 `t_arrival_s` (s) | 峰值压力 `p_max_pa` (Pa) | 峰值超压 `p_over_max_pa` (Pa) | 正相冲量 `i_pos_pa_s` (Pa·s) | 非有限值 |
|---|---|---|---|---|---|---|
| `probe_0` `(60, 0, 0)` | `482` | `0.00540909` | `303203.0` | `203203.0` | `2918.27` | 否 |
| `probe_1` `(70, 0, 0)` | `482` | `0.0110909` | `303160.0` | `203160.0` | `1759.40` | 否 |
| `probe_2` `(80, 0, 0)` | `482` | `0.0168182` | `303160.0` | `203160.0` | `599.97` | 否 |

Linux 原始 JSON 证据存档于 `/data/chapter3-agent-development/workspace/maintenance/phase2-acceptance-20261124/local_blastfoam_smoke.json`。该实测直接证明：统一至系统级 Foundation OpenFOAM-9 + `blastFoam` 后，Linux 本地不仅能做网格与字典检查，还能在现有资源配额限制（默认 `2 CPU / 2 GiB / 60 s`，上限 `4 CPU / 4 GiB / 180 s`）下直接承担 1D／准 2D `blastFoam` 算例实测、预检与探针趋势评估。
