# v2 增补人工审核入选案例（2026-11-26 轮次）

更新时间：2026-11-26。本目录记录依据 [未入选场景集中审核包](../case_reviews/unapproved_scenes_review_20261126.html) 获批增补的 **5 个新场景**；此前 [v1 已入选（9 场景）](../approved/README.md) 与 [v2 2026-11-24 已入选（6 场景）](../approved_v2_20261124/README.md) 保持不变，**累计人工批准入选场景已达 20 个**。

## 本轮新增入选场景（5 个）

| 场景编号 | 目录 ID | 物理场景 | 审定依据与参考状态 | 批复记录 |
| :--- | :--- | :--- | :--- | :--- |
| **V2-07** | `Gichon2024-ShockTube-Step-M17` | 冲击管顶壁突扩台阶（M=1.7, 40→70 mm） | 本地 `blastFoam` 16 测点实算波后均压 MAPE = `5.11%` | [human_decision_v2_20261126.json](../case_reviews/Gichon2024-ShockTube-Step-M17/human_decision_v2_20261126.json) |
| **V2-08** | `Isaac2024-Prefractal-PFI3-SoD125` | pFI-3 准分形多尺度方柱群 | 5.24M 网格预检过，0–3 ms 短窗 `S4/S8` APE `18.05% / 7.23%` | [human_decision_v2_20261126.json](../case_reviews/Isaac2024-Prefractal-PFI3-SoD125/human_decision_v2_20261126.json) |
| **V2-09** | `Denny2022-Corner400g` | 400 g 转角绕射 | 两版网格 0–10 ms 全窗交付，绕角趋势清晰 | [human_decision_v2_20261126.json](../case_reviews/Denny2022-Corner400g/human_decision_v2_20261126.json) |
| **V2-10** | `Farrimond2025-MicroBlast-Irregular` | MicroBlast 非平行障碍阵列 | 247 万棱柱共形网格预检过 + G3/G5 三发矢量曲线完备 | [human_decision_v2_20261126.json](../case_reviews/Farrimond2025-MicroBlast-Irregular/human_decision_v2_20261126.json) |
| **V2-11** | `Barr2023-MaCE-PE10` | MaCE 极近场刚性靶板正反射 | 5 MHz 压杆 372 MPa 反射超压与冲量矢量曲线完备 | [human_decision_v2_20261126.json](../case_reviews/Barr2023-MaCE-PE10/human_decision_v2_20261126.json) |

## 本轮未通过场景（5 个，原因：仿真时程曲线与论文实测数据未能对齐）

| 场景 | 目录 ID | 审定结论 | 批复记录 |
| :--- | :--- | :--- | :--- |
| **B5** | `Tyas2011-FiniteTarget-6m` | 未通过（本地超时未达靶面窗，无对齐时程） | [human_decision_v2_20261126.json](../case_reviews/Tyas2011-FiniteTarget-6m/human_decision_v2_20261126.json) |
| **B8** | `Kahali2020-OpenShockTube-Moderate` | 未通过（仿真幅值与 O2/I0 论文实测未对齐） | [human_decision_v2_20261126.json](../case_reviews/Kahali2020-OpenShockTube-Moderate/human_decision_v2_20261126.json) |
| **B9** | `Denny2025-AccurateSiloes` | 未通过（2D 柱面幅值与 3D 论文实测包络失配） | [human_decision_v2_20261126.json](../case_reviews/Denny2025-AccurateSiloes/human_decision_v2_20261126.json) |
| **B10** | `Andrae2025-GUSA-P1-I-3` | 未通过（2D 平台波形未复现图 C.6 衰减与负压相） | [human_decision_v2_20261126.json](../case_reviews/Andrae2025-GUSA-P1-I-3/human_decision_v2_20261126.json) |
| **A4** | `A04`（Gajewski 2020） | 未通过（双朝向幅值与论文 12 试次实测未对齐） | [human_decision_v2_20261126.json](../case_reviews/A04/human_decision_v2_20261126.json) |
