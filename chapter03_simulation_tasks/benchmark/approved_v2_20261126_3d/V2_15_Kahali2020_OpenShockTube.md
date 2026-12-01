# V2-15 · Kahali 2020 敞口冲击管自由扩散与 51 mm 柱面迎波

- **场景编号**：`V2-15`（累计第 24 个批准入选第 3 章基准场景）
- **目录 ID**：`Kahali2020-OpenShockTube-Moderate`
- **获批作业**：C 集群 `phobos` 88 核并行作业 `9361881`（`ch3-3d-b8-kahali-r6`，氦气驱动 `L = 0.72 m, p4 = 435 kPa`）
- **三维网格**：`1,273,401` 单元半对称（`2,546,802` 全域等效），完整建模 `229 × 229 mm` 方形敞口激波管与下游 `x = 0.41 m` 真实 `51 mm` 传感圆柱面（`snappyHexMesh` 加密）
- **核心对齐结果（`O2` 柱面迎波四高度总压峰值，MAPE = `6.54%`）**：
  - `H1 (0 mm)`：`84.0` vs 实测 `86.33 kPa`（APE `2.70%`）
  - `H2 (76 mm)`：`79.6` vs 实测 `75.62 kPa`（APE `5.26%`）
  - `H3 (152 mm)`：`68.3` vs 实测 `58.23 kPa`（APE `17.29%`）
  - `H4 (228 mm)`：`54.2` vs 实测 `54.66 kPa`（APE `0.84%`）
- **审核证据**：[S01 对比图](../case_reviews/Kahali2020-OpenShockTube-Moderate/high_fidelity_3d_review_20261126.png) · [批复记录](../case_reviews/Kahali2020-OpenShockTube-Moderate/human_decision_v2_20261126_3d.json) · [集中复审页](../case_reviews/high_fidelity_3d_review_20261126.html#Kahali2020-OpenShockTube-Moderate)
