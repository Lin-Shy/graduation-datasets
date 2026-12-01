# V2-14 · Tyas 2011 6 m 有限刚性靶面边缘卸载（全三维高保真 HLLC+vanLeer 优选版）

状态：2026-11-26 全三维高保真超算复审正式批准入选；此前已批准的 20 个案例冻结文件原样保留；正式参考基准 `formal_gold: false`。

- 人工决定：[human_decision_v2_20261126_3d.json](../case_reviews/Tyas2011-FiniteTarget-6m/human_decision_v2_20261126_3d.json)（批复原文：`B5 · Tyas 2011（Tyas2011-FiniteTarget-6m）：已通过……请先检查超算上已提交的 HLLC + vanLeer 571 万全域等效精调作业 9361878（ch3-3d-b5-tyas-hllc）是否完工，若首峰对齐更优则优选归档。`）
- 获批作业：`9361878 (ch3-3d-b5-tyas-hllc, HLLC+vanLeer, phobos 88核, 01:49:06; 优于初审 Tadmor 作业 9359832)`
- 三维网格规模：`2,856,816 单元半对称（5,713,632 全域等效，RK2SSP + HLLC + vanLeer）`
- S01 正式图件：[high_fidelity_3d_review_20261126.png](../case_reviews/Tyas2011-FiniteTarget-6m/high_fidelity_3d_review_20261126.png)
- 原始探针与日志归档：[high_fidelity_3d_20261126/](../case_reviews/Tyas2011-FiniteTarget-6m/high_fidelity_3d_20261126/)
- 集中复审总览：[high_fidelity_3d_review_20261126.html](../case_reviews/high_fidelity_3d_review_20261126.html#Tyas2011-FiniteTarget-6m)
- 适用边界与附记：作业 9361878（HLLC+vanLeer，571 万全域等效）已完算，较 9359832 将 G1 反射首峰 APE 由 32.20% 降至 17.19%（32.76 vs 39.55 kPa）、累计比冲量 APE 由 12.76% 降至 2.52%（32.89 vs 32.08 kPa·ms），波前与边缘卸载截断形态高度重合，按负责人指令优选归档。
