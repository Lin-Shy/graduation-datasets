# v2 全三维高保真复审增补入选案例（2026-11-26 3D 轮次）

更新时间：2026-11-26。本目录记录依据 [5 场景全三维高保真 blastFoam 复审包](../case_reviews/high_fidelity_3d_review_20261126.html) 获批增补入库的 **4 个全三维高保真场景**；此前 [v1 已入选（9 场景）](../approved/README.md)、[v2 2026-11-24 已入选（6 场景）](../approved_v2_20261124/README.md) 与 [v2 2026-11-26 已入选（5 场景）](../approved_v2_20261126/README.md) 全部冻结文件保持原封不动，**累计人工批准入选场景已由 20 个增至 24 个**。

## 本轮新增入选场景（4 个，累计 20 → 24）

| 场景编号 | 目录 ID | 物理场景 | 获批作业与核心对齐指标 | 批复记录 |
| :--- | :--- | :--- | :--- | :--- |
| [**V2-12**](V2_12_A04_Gajewski2020.md) | `A04` | Gajewski 2020 · 200 g TNT 砖形源双朝向拐角 | `9359424+9359853 / 9359422+9359852`（200 万全三维，0–8.05 ms，立放 A=111.92 kPa MAPE 12.19%，B1=37.41 kPa MAPE 25.96%） | [human_decision_v2_20261126_3d.json](../case_reviews/A04/human_decision_v2_20261126_3d.json) |
| [**V2-13**](V2_13_Denny2025_AccurateSiloes.md) | `Denny2025-AccurateSiloes` | Denny 2025 · 1:250 32 柱曲面钢构粮仓群 | `9360034`（422 万全三维，0–2.55 ms，B3 冲量 24.49 kPa·ms APE <3%，D3 峰 71.60 kPa APE 1.30%） | [human_decision_v2_20261126_3d.json](../case_reviews/Denny2025-AccurateSiloes/human_decision_v2_20261126_3d.json) |
| [**V2-14**](V2_14_Tyas2011_FiniteTarget_6m.md) | `Tyas2011-FiniteTarget-6m` | Tyas 2011 · 6 m 有限刚性靶面边缘卸载 | `9361878` 优选版（571 万全域等效，HLLC+vanLeer，0–16.05 ms，G1 峰 32.76 kPa APE 17.19%，冲量 32.89 kPa·ms APE 2.52%；优于初审 9359832） | [human_decision_v2_20261126_3d.json](../case_reviews/Tyas2011-FiniteTarget-6m/human_decision_v2_20261126_3d.json) |
| [**V2-15**](V2_15_Kahali2020_OpenShockTube.md) | `Kahali2020-OpenShockTube-Moderate` | Kahali 2020 · 敞口冲击管自由扩散与 51 mm 柱面迎波 | `9361881`（255 万全域等效，含 51 mm 传感圆柱，O2 H1–H4 四点总压峰值 MAPE 6.54%） | [human_decision_v2_20261126_3d.json](../case_reviews/Kahali2020-OpenShockTube-Moderate/human_decision_v2_20261126_3d.json) |

## 本轮未通过场景（1 个，待重算复审）

- **B10 · `Andrae2025-GUSA-P1-I-3`**：`r2`（`9359672`）因 `13–30 ms` 中间时间段过膨胀负压与闭口回波未对齐图 C.6 与冲量平台，**人工批复不通过**（[human_decision_v2_20261126_3d.json](../case_reviews/Andrae2025-GUSA-P1-I-3/human_decision_v2_20261126_3d.json)）；正按加长导波巷道与爆源修正方案迭代重算。

## 入口与哈希清单

- 集中复审总览：[high_fidelity_3d_review_20261126.html](../case_reviews/high_fidelity_3d_review_20261126.html)
- 原件与探针文件 SHA-256 清单：[manifest.json](manifest.json)
