# 第 3 章首版场景清单

场景表中的可视化审核以最新版逐案总览为入口，主图和补充对照共用 S01 样式。按案例目录追溯原图、参考、测点和误差表。[最新版审核总览](../case_reviews/completed_case_approvals_20261111_r2.html) · [绘图规则](human_review_guide.md#3-审查时程叠图)

2026-11-12，S12 **9018597** 完整复现 **0–1.280 ms** 的 13 路压力，两项全域极值位于距源心 **5.333 mm** 的同一单元。同网格缩步 **9018644** 已完成，实际时间步减半后同一单元仍达 **35.03 Pa、21.31 K**，九项近场短窗峰值 APE 均上升。S03 **9018151** 回收至 **8.812 ms**，五个曲面首峰均低于实测，下游 PArr 首峰 **16.15 kPa**、参考 **22.79 kPa**，完整误差待回收。Xiao 源区加密 **9018484** 共同覆盖 **2.001 ms**，入射面中心的 10 kPa 波前比基线提前 **39.0 μs**，ps1 判据待回收。[S12 缩步终态](../case_reviews/VanDorsselaer2018-TNT1kg/native_c_20261107/co15-job-9018644/index.html) · [S03 六点曲线](../case_reviews/A02/followup/isl_tnt_reference_20261111/obstacle-propagation-prefix-9018151-20261112_073445/index.html) · [Xiao 五点叠图](../case_reviews/Xiao2019-SteelPosts-M1V3/early_extrema_20261109/source_core_20261112/prefix_20261112_074232/source_core_incident_prefix.png)

2026-11-12，S03 **9018151** 已共同覆盖 **6.602 ms**，P31–P33 首峰较同窗基线提高 **14.35%／11.22%／7.42%**，仍低于固定实测参考。Denny 同网格限幅 **9018354** 已共同覆盖 **2.754 ms**，A／B1 首峰由 **91.88／32.81 kPa** 提至 **121.44／44.49 kPa**，完整误差待原窗口。Anthistle 已在同网格、同两点上分开复算源卡和空气初态两步变化，50 kPa 时差条件性 MAPE 依次 **183.03%／210.70%／254.18%**。[S03 六点和上游对照](../case_reviews/A02/followup/isl_tnt_reference_20261111/obstacle-propagation-prefix-9018151-20261112_070303/index.html) · [Denny 四点](../case_reviews/Denny2022-Corner400g/followup/incident_control_20261112/prefix-9018354-20261112_070524/index.html) · [Anthistle 三版逐发读数](../case_reviews/Anthistle2016-QuarterCell-A2/README.md#源卡与空气初态的两步对照)

2026-11-12，S03 的同场景 ISL 备选 **9016687** 完整交付六点 0–12 ms，曲面峰值 MAPE **48.38%**，PArr 峰值 APE **31.18%**。趾点前传播对照 **9018151** 已获配计算节点，保留固定比较组。Xiao 的入射诊断 **9017744** 完整交付 0–4.2 ms，ps1 短窗实测峰值 APE **14.90%**，实测绝对到时待同钟核验。首版仍为 **13** 个独立场景，固定全组实测峰值名义达标 **7** 个，人工入选 **9** 个，正式 参考基准 **0** 个。[S03 六点终态](../case_reviews/A02/followup/isl_tnt_reference_20261111/obstacle-propagation-job-9016687/index.html) · [S03 趾点对照](../case_reviews/A02/followup/isl_tnt_reference_20261111/README.md#入射量级与趾点传播) · [Xiao 审核页](../case_reviews/Xiao2019-SteelPosts-M1V3/admission_card_20261111_r2.html)

2026-11-11，S03 入射传播对照 **9014049** 经 C 集群调度器登记。保留基线源区网格、三处原固定点和 0–12 ms 窗，只细化 0.2–4.4 m 径向传播带。另归档同一发 TNT 试次 2142 在 1.600 m 的实测图读，供近距波形复核。[原文、固定口径与回收入口](../case_reviews/A02/followup/isl_tnt_reference_20261111/README.md#径向传播分辨率与-1600-m-实测)

2026-11-11，S03 **9013007** 完整交付三处 0–12 ms 压力，2.400 m 六发实测峰值／冲量 MAPE **35.36%／14.16%**。S13 **9006589** 完整交付固定三点 0–5 ms，三点首峰实测 MAPE **49.77%**，原六点 MAPE 留空。[S03 终态叠图及逐项 APE](../case_reviews/A02/followup/isl_tnt_reference_20261111/source-grid-job-9013007/index.html) · [S13 终态叠图及逐项 APE](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/job-9006589/index.html)

2026-11-11，S09 后壁径向诊断 **9013278** 已提交。原六点、0.110 kg 工况和 18 项固定实测保留，新增的径向与近壁探针用于核对 AB-1 峰值空间范围。S08 补入九点冲量／峰值图。S2-1／F2-1 的实测峰值比 **0.789**，实测总冲量比 **1.276**，仿真分别为 **1.235／1.291**（最大净累计冲量）。[S09 固定短窗](../case_reviews/ERDC-SL99-5-0p11kg/followup/backwall_spatial_20261111/README.md) · [S08 九点对照](../case_reviews/Beyer1986-Test4/followup/ground_impulse_20261109/README.md#峰值与冲量的测点关系)

2026-11-11，S08 墙顶流向单项对照 **9012125** 完整交付 **0–3.5 ms**。固定三点 MAPE **28.38% → 27.90%**，F2-1 APE **43.86% → 42.43%**，峰值排序仍未复现，未达到 60 ms 续算条件。原九点全窗基线 MAPE **37.79%**。[短窗叠图及逐项 APE](../case_reviews/Beyer1986-Test4/followup/c_crest_streamwise_20261111/README.md) · [九点与三个实测试次](../case_reviews/Beyer1986-Test4/followup/directional_reference_20261111/README.md)

2026-11-11，S03 的 ISL 3.20 m 备选已通过六点取压面预检 **9011155**。自由场对照 **9011830** 已完整交付，2.400 m 六发峰值 MAPE **34.45%**，3.200 m 入射强度低于图读区间。源区约 4 mm 对照 **9013007** 已提交，复核首峰、冲量、等效脉宽和早段物理健康。有障碍作业 **9012522** 已提交，固定 P31–P35 和 PArr 两组峰值，比较窗 0–12 ms。CE9 主工况待匹配 Hexomax。[自由场对比与误差](../case_reviews/A02/followup/isl_tnt_reference_20261111/freefield-job-9011830/index.html) · [源区分辨率对照](../case_reviews/A02/followup/isl_tnt_reference_20261111/README.md#自由场源区分辨率复核) · [有障碍输入与固定参考](../case_reviews/A02/followup/isl_tnt_reference_20261111/README.md#有障碍六点压力仿真)

2026-11-11，Xiao 柱缝局部细化 **9011734** 因 2,945 个凹单元退出。共形替代作业 **9012588** 已提交，固定 7.2 ms 波前，复核六个板面和原生源质量及能量。S13 **9006589** 已共同回收到 **2.402 ms**，S3／S8 实测 APE 为 **40.73%／52.11%**，S9 待回收，整组 MAPE 留空。[Xiao 封包与调度](../case_reviews/Xiao2019-SteelPosts-M1V3/early_extrema_20261109/README.md#屏障柱缝横向短窗) · [S13 最新时程和 APE](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/prefix_20261111_185400_9006589/index.html)

2026-11-11，Xiao **9008599** 与 Anthistle **9006210** 均由 C 集群执行记录确认正常完成。Xiao 完整交付固定 **7.2 ms** 短窗，时差改善低于预定门槛。Anthistle 完整交付两点 **0–5 ms**，六项实测首峰 MAPE **11.12%**，S402 固定 4 ms 冲量条件性 MAPE **16.88%**，50 kPa 两点相对波前时差 MAPE **254.18%**。[Xiao 终态逐项 APE](../case_reviews/Xiao2019-SteelPosts-M1V3/early_extrema_20261109/job-9008599/screen_wavefront.csv) · [Anthistle 终态审核](../case_reviews/Anthistle2016-QuarterCell-A2/job-9006210/index.html)

2026-11-11 17:17，Xiao 轴向加密 **9008599** 回收至 **6.449 ms**。10 kPa 下两侧 ps1→ps2 相对时差 APE 从 **6.21%／6.00%** 降至 **6.06%／5.84%**，误差缩小量 **0.0045／0.0051 ms**，低于事前 **0.03 ms**。封包回读确认七缝各 **4–5** 个横向单元。中央净缝与源区的 y 投影重叠，下一项对照需将横向加密限制在屏障附近。[原时轴和相对波前](../case_reviews/Xiao2019-SteelPosts-M1V3/early_extrema_20261109/prefix_20261111_171710/screen_wavefront.png) · [七缝网格与源区](../case_reviews/Xiao2019-SteelPosts-M1V3/early_extrema_20261109/screen_gap_resolution_review_20261111.png)

2026-11-11，S03 的 ISL 3.20 m 备选从图 3-38 两个面板复算迎爆脚点入射超压。TNT 与 C4 的图读交集为 **54.86–62.32 kPa**，333 g Hexomax 为 **61.58–61.87 kPa**。CE9 主工况仍待同密度材料参数。Anthistle 通过 `yhbatch` 提交 **9010372**，用 9006210 原输入定位约 0.713 ms 的低温低压单元。该回放已在同一初始装药单元复现两项极值，距名义源心 2.83 mm。单项时间步对照 **9011642** 在 **cnode2413** 进入原生积分，固定 2.2 ms。[S03 原图与逐角区间](../case_reviews/A02/followup/isl_tnt_reference_20261111/README.md#障碍迎爆脚点的入射超压) · [Anthistle 调度与定位](../case_reviews/Anthistle2016-QuarterCell-A2/README.md)

2026-11-11 16:49，S08 **9009577** 完整交付 **19 条 0–3.5 ms** 原生压力。区域标准气压对照的固定三点实测 MAPE **28.38% → 34.53%**，F2-1 APE **43.86% → 48.41%**。未满足事前续算判据。[短窗叠图与全部 APE](../case_reviews/Beyer1986-Test4/job-9009577/index.html)

2026-11-11 16:45，Xiao 上游加密 **9006175** 正常完成，11 条压力共同覆盖 **0–20 ms**。两套感压侧实测峰值 MAPE **16.75%／15.50% → 19.89%／18.28%**。以各自 ps1 波前为基准的三点相对时差 MAPE **4.15%／4.09% → 6.54%／6.46%**。屏障近区短窗 **9008599** 继续按事前固定的 ps1→ps2 波前判据推进。[新旧审核材料与逐点误差](../case_reviews/Xiao2019-SteelPosts-M1V3/README.md)

2026-11-11 16:44，S13 **9006589** 回收至 **1.343 ms**。阵列前缘 150 → 165 mm 后，S3 实测首峰 APE **46.95% → 40.73%**，仍超 30%。S8、S9 首脉冲待回收，三点 MAPE 留空。[两版仿真叠图](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/prefix_20261111_164401_9006589/front_clearance_prefix_review_20261111.png) · [逐项证据](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/prefix_20261111_164401_9006589/index.html)

2026-11-11 16:36，Anthistle **9006210** 两点共同回收 **0–4.026 ms**。S402 固定 **4 ms** 冲量实测 APE **20.68%／13.28%／16.67%**，条件性 MAPE **16.88%**，六项首峰 MAPE **11.12%**。两点波前时差仍偏大，完整 5 ms 交付与物理健康待核。[统一样式冲量图](../case_reviews/Anthistle2016-QuarterCell-A2/author_card_prefix_20261111_163651/impulse_4ms/impulse_at_4ms_review_20261111.png) · [逐发 APE](../case_reviews/Anthistle2016-QuarterCell-A2/author_card_prefix_20261111_163651/impulse_4ms/pointwise.csv)

2026-11-11，S08 区域空气初态对照 **9009577** 经 C 集群调度获配 **cnode2365**，同网格、同装药、同 19 点，固定 **0–3.5 ms** 短窗。S03 从 Gavart 图 3-43 补齐 IRSN 0.27 m 布置的 K2 同距实测时程，图示有障碍的波前相对自由场晚约 **0.325 ms**，仍用作诊断。[S08 输入与启动执行记录](../case_reviews/Beyer1986-Test4/followup/socorro_air_20261111/README.md) · [S03 图读、原图与两条实测曲线](../case_reviews/A02/followup/ce9_source_validation_20261109/README.md#k2-同距自由场与遮蔽时程)

2026-11-11，S03 **9009157** 正常结束并回收。零时刻在 9006518 原生网格复算 **170** 个占据单元和 **41.500 g** 几何质量。CE9 五点物理压力待同批次材料。先期同类 ISL 装药的 **97 mm** 名义外径和两组各六发的自由场实测已归档。Anthistle 逐发原时轴对照把早到差距定位到 S101，A1 同位置独立实测已补入诊断。[S03 审核卡](../case_reviews/A02/admission_card_20261111_r2.html) · [Anthistle 审核卡](../case_reviews/Anthistle2016-QuarterCell-A2/admission_card_20261111_r2.html)

2026-11-11，Xiao 屏障轴向短窗 **9008599** 获配 **cnode2434**。保持 9006175 爆源和全部测点，将 x=4.75–5.26 m 的轴向网格二分，固定核对 **0–7.2 ms** 的 ps1→ps2 波前差距。S03 ISL 同距自由场与下游实测峰值 **34.06／22.79 kPa**，下游相对波前晚 **0.602 ms**。PStylo 的图与表到时口径待核。[Xiao 短窗对照](../case_reviews/Xiao2019-SteelPosts-M1V3/early_extrema_20261109/README.md#屏障近区轴向短窗) · [S03 同距实测](../case_reviews/A02/followup/isl_tnt_reference_20261111/README.md#遮蔽与自由场独立对照)

2026-11-11，Anthistle A2 **9006210** 已覆盖两点固定首峰窗，六项实测峰值 MAPE **11.12%**，六项 APE 均 ≤30%。50 kPa 波前时差的诊断 MAPE 从基线 **210.70%** 升至 **254.18%**。完整 5 ms 交付、物理健康及共同时零待核。[实测叠图和逐发 APE](../case_reviews/Anthistle2016-QuarterCell-A2/author_card_prefix_20261111_151428/index.html) · [两档波前时差](../case_reviews/Anthistle2016-QuarterCell-A2/author_card_prefix_20261111_151428/front_timing_diagnostic.png)

2026-11-11，Xiao **9006175** 已回收至 **11.119 ms**，固定四点首次评测均已覆盖。原时轴差距缩小，以 ps1 为基准的三点时差 MAPE 从 **4.15%／4.09%** 升至 **6.54%／6.46%**。偏差增量集中在跨屏障的 ps1→ps2。实际感压侧、共同时零和全窗峰值待核。[两种时轴](../case_reviews/Xiao2019-SteelPosts-M1V3/early_extrema_20261109/prefix_20261111_151516/arrival_prefix.png) · [三段时差及逐项 APE](../case_reviews/Xiao2019-SteelPosts-M1V3/early_extrema_20261109/prefix_20261111_151516/adjacent_segments_10kpa.csv)

2026-11-11，S03 同工况作者 Model S 与 K6–K8 三点实测的传递系数图读 MAPE **5.57%**。这组解析对照覆盖背侧三点。CE9 同批次材料参数、独立 CFD 和固定五点完整 APE 仍待补。[原图、图读和复算](../case_reviews/A02/followup/ce9_source_validation_20261109/README.md)

2026-11-11，S03 增补同一物理场景的 ISL 备选参考。Gavart 图 3-38(a) 提供 3.20 m 布置的五个曲面角峰值，实际源为 **336 g TNT 加 52.5 g C4**。图 3-23 与 3-24 支持 P31–P35 主测线，图 3-38 取压和汇总细节及装药实物几何待核。当前代表工况为 CE9。[ISL 原文、测点坐标与五角实测](../case_reviews/A02/followup/isl_tnt_reference_20261111/README.md)

2026-11-11，S09 保持其余 15 项实际 APE 时，仅改变 AB-1 的理论 18 项 MAPE 下界为 **29.44%–29.94%**。实际三版后壁峰值仍为 **7.907–8.216 MPa**，后壁响应和源项须独立核实。[假设区间及实际值对照](../case_reviews/ERDC-SL99-5-0p11kg/followup/pressure_pickoff_audit_20261108/README.md#只改变后壁峰值时的全组误差下界)

2026-11-11，S11 按图 6.14 实测时程分段。4.5 mm 版 S5 超额冲量的 **82.0%** 在首峰后，S3 的 **84.0%** 在首峰前。原图 6.15 冲量实测 MAPE **57.87%**，继续单列。[三点分段叠图和逐点差值](../case_reviews/Fouchier2020-StraightStreet-RP80/positive_impulse_review_20261110/README.md#首峰前后的冲量差)

2026-11-11，S03 补核厂家原页和 CE9 三发台面控制点。厂家目录通用 Hexomax 的密度栏约 1,500 kg/m³，IRSN 装药资料采用 1,580 kg/m³。按 K10 三发图读名义值计算，单一预测的最低 MAPE 为 **15.60%**，三发 APE 都 ≤30% 的预测区间为 **32.345–35.078 bar**。仍待同批次材料参数及独立物理预测。[S03 审核卡](../case_reviews/A02/admission_card_20261111_r2.html) · [台面实测误差灵敏度](../case_reviews/A02/followup/ce9_trial_controls_20261108/README.md)

2026-11-11，S04 B3 局部加密 **9006821** 完整交付 **0–2.060 ms** 短窗。B3 三发实测 MAPE 从 **34.12%** 降至 **29.01%**，第二发 APE **33.26%**，未满足原定续算条件。B1、B2 实测峰值 MAPE 仍为 **19.74%、19.73%**。基线 B2、B3 在 5 ms 的累积正相冲量分别达 **49.31、40.17 Pa·s**。若同一波形续算至首次穿零，12 项实测冲量 MAPE 下界为 **225.28%**。原窗内正式全组冲量 MAPE 留空。[B3 局部对照](../case_reviews/Gabriel2023-Corner100pct/shadow_y_grid_20261109/distal_b3_20261111/README.md) · [冲量下界与可视化](../case_reviews/Gabriel2023-Corner100pct/positive_phase_impulse_20261109/shadow_y_5mm_full/README.md)

2026-11-11，S03 扩展域作业 **9006518** 正常结束，6,673,168 单元严格检查通过，五个曲面点与 K10／K11 两个台面控制点均已核验。物理求解仍缺同密度 Hexomax 材料模型。S13 阵列前缘 150 → 165 mm 几何对照 **9006589** 已在计算节点开始积分，保留 S3、S8、S9 和固定 0–5 ms。Xiao **9006175** 和 Anthistle **9006210** 继续物理积分。[S03 七点预检](../case_reviews/A02/followup/ce9_mesh_preflight_20261108/job-9006518/index.html) · [S13 几何对照](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/README.md)

2026-11-11 人工复核确认 S06 墙顶加密终态和 S07 固定全窗通过。S03 未通过，需补同工况仿真。Xiao 现有时程到时未通过，作业 9006175 重算上游传播段。Anthistle 的空气初态对照作业为 9006210。两项均通过 C 集群调度。[最新版审核总览](../case_reviews/completed_case_approvals_20261111_r2.html)

Xiao 9006175 已回收 11 条原生压力至 3.471 ms。ps1 的 10 kPa 波前在各自原始时轴上的差距由 0.555 缩小至 0.373 ms。已回收时段给出 ps1 全窗峰值 APE 下界 14.90%，下游三点与四点完整误差仍待终态。[首次评测叠图](../case_reviews/Xiao2019-SteelPosts-M1V3/early_extrema_20261109/prefix_20261111_135823/ps1_front_prefix.png)

2026-11-11，C 集群回收 S07 续算 **8991098** 和 S06 墙顶加密 **8991717** 两项终态。S07 四点共同覆盖 **0–12.010 ms**，固定组峰值实测 MAPE **26.90%**、作者数值 **8.67%**。S06 墙顶加密四点覆盖 **0–5.010 ms**，峰值实测 MAPE **26.62%**、作者数值 **9.57%**。Xiao 补入原始时轴及上游波前基准的到达诊断。S03 五点参考和共形网格齐备，缺同批次材料模型和物理预测。[S07 完整审核](../case_reviews/A07/admission_card_20261111_r2.html) · [S06 完整审核](../case_reviews/Fouchier2020-Tjunction-RP80/admission_card_20261111_r2.html) · [Xiao 到达复核](../case_reviews/Xiao2019-SteelPosts-M1V3/admission_card_20261111_r2.html) · [S03 材料与测点](../case_reviews/A02/README.md)

2026-11-10，负责人批准 **S04 有限刚性拐角、S06 三组对照 T 形街口、S07 有端墙的复杂街区**入选首版。S07 批复依据为现有四点 0–3 ms 审核材料，固定全窗交付与 MAPE 待核。本轮其余未入选案例资料不足，暂不处理。[S04 批复](../case_reviews/Gabriel2023-Corner100pct/human_decision_20261110.json) · [S06 批复](../case_reviews/Fouchier2020-Tjunction-RP80/human_decision_20261110.json) · [S07 批复](../case_reviews/A07/human_decision_20261110.json)

11 月 10 日 20:04，S06 墙顶加密 **8991717** 已回收到 **0.852 ms**。固定 S4 首峰实测 APE **27.45% → 26.85%**，加密版图读灵敏度 **23.81%–29.67%**。S6、S8、S9 首次评测仍在途，四点 MAPE 留空。S07 **8991098** 的 **4 ms** 检查点通过 64 分区时钟和 448 个字段文件核验，四条压力续算继续。[S06 波形、原图与逐点 APE](../case_reviews/Fouchier2020-Tjunction-RP80/junction_transfer_review_20261110/prefix-8991717-20261110_200408-wl7fec9x/index.html) · [S07 检查点执行记录](../case_reviews/A07/followup/ec1_g1_path_grid_20261110/continuation_20261110/checkpoint_4ms_20261110/verification.json)

11 月 10 日，负责人审阅按各自首峰对齐的时程后批准 S11 入选。实测首峰 MAPE 20.11%，首个正压冲量 MAPE 57.87% 仍记未达标。绝对到达和整段时程误差留空。[人工决定](../case_reviews/Fouchier2020-StraightStreet-RP80/human_decision_20261110.json)

## 面向至少 20 个人工入选的备选

当前 S01–S13 继续单列。以下按实验参考、设置匹配、交付完整性及物理健康排序。新增场景须先审代表工况和可评分范围。

| 优先级 | 来源与新增物理覆盖 | 已有实测对照或交付 | 审核前缺口 |
| --- | --- | --- | --- |
| 1 | [Xiao M1／V3 八柱透空屏障](../case_reviews/Xiao2019-SteelPosts-M1V3/admission_card_20261111_r2.html)。同一横断面柱缝透射、绕柱和越顶波会合 | 基线 11 条 0–20 ms 完整，固定四点两套感压侧峰值 MAPE 16.75%／15.50%。上游加密后下游相对时差 MAPE 由 4.15%／4.09% 增至 6.54%／6.46% | 9006175 全窗与轴向短窗均已回收。共形横向作业 9012588 已提交，实际感压侧和早段低压影响待核 |
| 2 | [Anthistle A2 单端开口舱室](../case_reviews/Anthistle2016-QuarterCell-A2/admission_card_20261111_r2.html)。角部起爆、舱内柱／挡板多次反射及全截面泄放 | 主版两点 0–5 ms 完整，S402 的 4 ms 累积冲量条件性 MAPE 23.76%。空气初态对照 9006210 覆盖两个固定峰值窗，实测峰值 MAPE 11.12% | 空气初态版两点 0–5 ms 交付完整，波前时差仍偏大。核对时钟、等效源和早段物理健康 |
| 后备 | [Farrimond MicroBlast 非平行障碍阵列](../case_reviews/Farrimond2025-MicroBlast-Irregular/README.md)。非平行阵列散射，混合反射与地面入射测点 | G3／G5 各三发实测，有限台面和采样面已预检 | 装药初始化、边界与触发待核；尚无物理预测 |
| 后备 | [Barr MaCE 极近场靶板反射](../case_reviews/Barr2023-MaCE-PE10/README.md)。球源正对靶面，极近场强反射 | 中心压杆实测超压峰值 372 MPa，有刊载时程 | 起爆、材料、同面积取样及独立预测待补 |
| 后备 | [Isaac pFI-3 多尺度柱群](../case_reviews/Isaac2024-Prefractal-PFI3-SoD125/README.md)、[Denny 曲面粮仓](../case_reviews/Denny2025-AccurateSiloes/README.md)、[Andrae GUSA 冲击管](../case_reviews/Andrae2025-GUSA-P1-I-3/README.md) | 均有独立装置实测资料，pFI-3 有短窗 | pFI-3 五点成绩未齐且 S10 幅值 APE 90.13%；粮仓和 GUSA 需继续绑定参考和模型条件 |
| 后备 | [Tyas 6 m 有限靶面边缘卸载](../case_reviews/Tyas2011-FiniteTarget-6m/reference_review_20261110.html)。正面首次评测反射后，自由边卸载波沿迎爆面传播 | 固定迎爆面中心 G1，优先核对图 7 累计比冲量最大值，矢量图读 32.08 kPa·ms。图 6 的反射超压峰值单列 | 已核靶体纵深、钢面、地面、支承钢板及 G1。XYFS02 作业 **8995056** 已提交。待原生网格、源质量、测点和 0–16 ms 交付。[工况绑定与调度执行记录](../case_reviews/Tyas2011-FiniteTarget-6m/README.md) |

另归档 [Gichon 冲击管突扩台阶](../case_reviews/Gichon2024-ShockTube-Step-M17/reference_review.html)。固定 M=1.7、40→70 mm 顶壁突扩，八站上下壁共 16 条实测。已预定 16 项波后窗均压及 14 项同侧传播时差诊断。原图近端下壁早期削顶，远端压力越阈波速低于同工况纹影测速。绝对时零、入射状态和差异来源待核。独立仿真和 APE／MAPE 待补。

S01–S13 加九个已归档储备共 22 个待筛场景。现有 9 个人工入选，距离至少 20 个还需 11 份明确批复。储备数据、固定组实测达标、人工入选和正式 参考基准 分列。

[实测储备批审页](../case_reviews/reserve_evidence_review_20261111_r2.html)归档新增灵敏度。Xiao 固定四点的全部八种候选侧别组合条件性 MAPE 为 **15.42%–16.83%**，各 **4/4** 点 APE ≤30%，正式匹配仍待实物侧别。Anthistle 主版固定三发实测 4 ms 冲量，仿真积分终点 3.50–4.50 ms 的诊断 MAPE 为 **13.77%–27.31%**，最大单发 APE **31.45%**。原终点、首峰分母及触发缺口继续记录。

11 月 10 日，负责人批准 **S10 入选首版**。固定三点的实测峰值超压 MAPE **3.40%**，首正相冲量 **21.11%**，两项通过。绝对到达时间暂不计分。冲量图读灵敏度与 0.475 m 单点跨线区间保留。[人工决定](../case_reviews/Fouchier2020-Ground-RP80/human_decision_20261110.json)

11 月 10 日，Andrae 2025 学位论文已归档。A09 会议稿展示组测点高度核为 **1.5 m**，同试次药量、爆距和水平坐标待补。另列独立实测储备 **GUSA P1-I-3**，固定模块箱迎波面 F07／F09／F11／F15／F17／F19，实测反射首峰 **31.60–44.28 kPa**，图读六点均值 **36.70 kPa**，原表 **36.8 kPa**。同次源条件及完整试验段几何待核，APE／MAPE 留空。[A09 来源核查](../case_reviews/A09/followup/andrae2025_thesis_crosscheck_20261110.md) · [GUSA 原文、六点布置及实测](../case_reviews/Andrae2025-GUSA-P1-I-3/README.md)

11 月 10 日，S06 分段对比确认 S6→S8 峰值比实测 **0.310**、横街加密版 **0.261**，而 S8→S9 的 **0.488** 位于实测读图区间。单项墙顶加密 **8991717** 已通过 `yhbatch` 获配 XYFS02 的 **cnode1838**，原生网格和源区校验通过，32 MPI 已开始积分，四个实际采样面中心与 8981257 一致，0–5 ms 窗待交付。[分段图、条件门槛及调度执行记录](../case_reviews/Fouchier2020-Tjunction-RP80/junction_transfer_review_20261110/README.md)

11 月 10 日，S13 2 mm 完整三点的冲量复核确认，阵列内 S3、S8 的实测 APE 分别 **12.82%／43.99%**，两点条件性 MAPE **28.40%**。出口 S9 的散点与时程积分分别为 **0.04392／0.37257 Pa·s**，三点冲量 MAPE 留空。固定三点峰值 MAPE 保持 **53.17%**。[原图、仿真波形及逐项 APE](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/impulse_source_crosscheck_20261110/README.md)

11 月 10 日，S11 两版完整三点正相冲量对图 6.15 实测条件性 MAPE **57.75% → 57.87%**，各 **0／3** 点达标。下游 S3 的峰值 APE **31.46% → 17.36%**，冲量却近似不变 **1.081 → 1.083 Pa·s**。原三点固定峰值 MAPE **20.11%**，峰值与冲量分开审核。[原文、三点原生积分和两幅图交叉复算](../case_reviews/Fouchier2020-StraightStreet-RP80/positive_impulse_review_20261110/README.md)

11 月 10 日，S07 **8991098** 四点已回收至共同 **3.000 ms**，每点 **26,451** 个原生样本，峰值与 2.5 ms 快照一致。G1 加密后半高宽 **175 → 160 μs**，实测图点 **122–159 μs**。G11 加密后半高宽约 **254 μs**，实测图点 **125–152 μs**，幅值 APE 仍为 **34.70%**。固定全窗在途。[四点首峰形状、原文及逐项误差](../case_reviews/A07/followup/ec1_g1_path_grid_20261110/continuation_20261110/pulse_shape_20261110/README.md)

11 月 10 日，S07 在途 **8991098** 回收至共同 **2.500 ms**，四点各 22,550 个原生样本，接缝不变。G21 已可见实测峰后回落，前缀幅值 APE **17.47%**。固定 8／12 ms 窗仍待交付。[四点原生波形与实验标记](../case_reviews/A07/followup/ec1_g1_path_grid_20261110/continuation_20261110/prefix_2p5ms_20261110/README.md)

11 月 10 日，S04 完整作业 **8980940** 的 A、B1 首正相冲量实测 MAPE **17.88%／17.97%**，六项均达标。B2、B3 在 5 ms 仍未穿零，固定 12 项全组留空。同实测时长的诊断积分为 **11.74%**，12 项均在 30% 内，后续压力回落偏差单列。[原表、四点积分和逐项 APE](../case_reviews/Gabriel2023-Corner100pct/positive_phase_impulse_20261109/shadow_y_5mm_full/README.md)

11 月 10 日，S04 A 点按论文 Viper 时程的 **100 μs** 提取间隔对三发原始实验时程复算 200 个相位。固定窗齐全的两发仅 **40／200、54／200** 个相位保留至少七成实测峰。两版独立仿真原生固定窗仍缺 A 首峰，完整峰值 MAPE 留空。[实验原始波形、取样复算和来源](../case_reviews/Gabriel2023-Corner100pct/a_output_cadence_20261110/README.md)

11 月 10 日，pFI-3 的原五点短窗按同一规则复核。S4、S8 相对已冻结实测均值的幅值 APE 为 **18.05%／7.23%**，其中 S4 已用论文展示曲线交叉核查。S10 原短窗 APE **90.13%**，S1、S7 未取得可比较的窗内峰。完整 MAPE 待补，源项与物理健康仍待核。[五点时程、原图与逐点 APE](../case_reviews/Isaac2024-Prefractal-PFI3-SoD125/fixed_five_prefix_20261110/README.md)

11 月 10 日，S05 的下游 148.39／74.19 mm 两版均完成 25 点 0–50 ms。累计正、负冲量幅值对 24 项实测的 MAPE 分别为 **13.58% → 13.35%**、**11.09% → 10.91%**。加密版分别有 **24／24、23／24** 项 APE ≤30%，可按冲量复审。峰值全组 **29.969%**，原表取整范围仍跨过 30%。[原文、全组冲量与固定下游点逐项对照](../case_reviews/A05/followup/c_core60_20261109/ff12_propagation_20261109/impulse_review_20261110/README.md)

11 月 10 日，单端开口舱室储备 Anthistle A2 的挡板 S402 固定 4 ms 累积冲量与三发实测对比。PE4 候选版 MAPE **23.76%**，作者等效源卡对照版 **2.27%**，两版各 **3／3** 项 APE ≤30%。两版首峰均早于原窗，原六项首峰成绩留空。储备结果与首版场景统计分列。[原文、累积冲量曲线及逐发 APE](../case_reviews/Anthistle2016-QuarterCell-A2/impulse_4ms_20261110/README.md)

11 月 10 日，S07 启动诊断 **8991063** 在 `cnode5627` 正常结束，调度器 `srun --mpi=pmix` 通过 64/64 个进程初始化和同步。物理续算 **8991098** 经 `yhbatch` 获配 `cnode2426`，64 个分区和四点接缝均通过，已从 2 ms 恢复积分。四点全窗 APE／MAPE 待交付。[诊断执行记录与续算](../case_reviews/A07/followup/ec1_g1_path_grid_20261110/continuation_20261110/README.md)

11 月 10 日，准确粮仓储备按原图时标对照图 25 的十二个实测面板。原图 21 的 D2 最接近图 25 的 Y2，原图 22 的 D3 最接近图 25 的 C1。通道身份待核，保留原标签和两套读数，优先复核每发都测的 B2、B3。[实测图逐点对照](../case_reviews/Denny2025-AccurateSiloes/published_shadow_trace_identity.png)

11 月 10 日，S07 恢复作业 **8990820** 在 `cnode4661` 再次通过 64 份检查点核验，MPI 初始化仍失败。两次归档均无新增物理积分。已另提交 **8991063**，由 `cnode5627` 对照 64 进程启动和同步，物理积分为零。[两次失败归档与诊断范围](../case_reviews/A07/followup/ec1_g1_path_grid_20261110/continuation_20261110/README.md)

11 月 10 日，S10 完整作业 8953576 的三个首正相均在固定 0–3 ms 内闭合。正相冲量对图 6.7 实测条件性 MAPE **21.11%**，三点名义达标，对论文 OpenFOAM **13.66%**。原固定峰值实测 MAPE **3.40%**，与图 6.1 三次试验中心的补充对照 **4.94%**。[原文、原生积分区域与逐点误差](../case_reviews/Fouchier2020-Ground-RP80/positive_impulse_review_20261110/README.md)

11 月 10 日，S05 原报告 §2.1.2.2 确认试验混凝土箱体一侧有关闭钢门，门面存在不平整。四个名义对称壁点的同发实测峰值相差 **128 kPa**，加密终态同组预测峰值相差 **0.124 Pa**。原 24 项及固定六项 MAPE 分别 **29.969%／20.40%**，壁面条件与精度分开审查。[原报告、原生波形与逐项误差](../case_reviews/A05/followup/c_core60_20261109/ff12_propagation_20261109/wall_door_review_20261110/README.md)

11 月 10 日，S04 两版完整交付的逐发复算确认，B1、B2 实测首峰 APE ≤30% 合计 **6/8 → 8/8**，八项平均 APE **26.69% → 19.74%**。B3 仍为 0/3，预测距三发全部达标所需下界差 2.63 kPa。S07 作业 **8990562** 在 64 份检查点核验后遇 PMIx 启动故障，已回收失败档。缩短任务临时路径后的同工况恢复作业 **8990820** 已提交，原四点全窗成绩待回收。[S04 逐发门槛图](../case_reviews/Gabriel2023-Corner100pct/shadow_y_grid_20261109/repeat_limits_20261110/README.md) · [S07 续算与故障证据](../case_reviews/A07/followup/ec1_g1_path_grid_20261110/continuation_20261110/README.md)

11 月 10 日 16:35，S07 **8990562** 经 `yhbatch` 获配 XYFS02 的 `deimos/cnode4626`。从 2 ms 检查点续算，保持四个固定测点、网格、时间步控制和 8／8／8／12 ms 比较窗。原短窗 G1、G3 实测条件性 APE **28.58%／26.83%**，G11 **34.70%**，G21 的 **17.47%** 因实验峰在短窗内未见回落，保留为幅值诊断。完整四点 MAPE 待回收。[原始仿真和实测叠图、逐项误差、续算](../case_reviews/A07/followup/ec1_g1_path_grid_20261110/continuation_20261110/README.md)

11 月 10 日 16:16，S13 **8982949** 正常交付三个固定点 **0–5 ms**，每点 **49,133** 个原生样本，阶段与终态首峰和 APE 一致。2 mm 近地版对实测 **53.17%**、论文 OpenFOAM **40.64%**，基线分别为 **53.08%／40.59%**。两版均为 **0／3** 项实测 APE ≤30%，原六点全组 MAPE 留空。[终态三点及逐项 APE](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/job-8982949/index.html) · [定向对照结论与健康缺口](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/ground_grid_20261110/README.md)

11 月 10 日归档 MaCE 极近场刚性靶板实测储备。固定 113 g 球形 PE10、95 mm 及中心 4 mm 压杆。经色散修正的实测峰值 **372 MPa**，两幅刊载矢量曲线复算 **371.63 MPa**。经验 K–B 的 APE **52.42%** 单列。独立仿真待核起爆与材料闭合，与首版 13 个场景分列。[原文、装置和可视化](../case_reviews/Barr2023-MaCE-PE10/README.md)

11 月 10 日 14:30，S13 **8982949** 的近地 2 mm 版覆盖 S3、S8、S9 固定首峰窗，实测阶段 MAPE **53.17%**，基线 **53.08%**，各 **0／3** 项 APE ≤30%。两段越阈间隔条件性 MAPE **4.72% → 4.75%**。2 mm 的 0–5 ms 交付仍在途，原六点 MAPE 留空。[波形、逐点 APE、原生时间步和固定分母](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/ground_grid_20261110/README.md)

11 月 10 日 13:15，S07 **8985923** 正常交付四点 **0–2.010 ms** 短窗。固定 G1 峰值 **140.264 → 147.629 kPa**，实测条件性 APE **32.15% → 28.58%**，论文 OctVCE **5.86% → 0.92%**。四点全组 MAPE 留空，低压低温和等效气源仍待核验。[终态逐点原生证据及三图参考](../case_reviews/A07/followup/ec1_g1_path_grid_20261110/README.md)

11 月 10 日，S07 归档 Shaker 出版原文，复算图 2 同四点实测与 10／6.35／2.50 mm Viper 的首峰。G1 APE **32.96%／27.69%／22.53%**，G21 随加密偏高。项目的 G1 路径后段 **10→5 mm** 单次网格预检 **8985803** 正常结束，3,753,175 单元严格检查通过，四个原生面心与基线逐项一致。物理短窗 **8985923** 已在 XYFS02 获配 **cnode5266**，G1 实测 APE 待回收。[论文四点和逐项 APE](../case_reviews/A07/followup/viper_ec1_source_20261108/README.md) · [定向对照](../case_reviews/A07/followup/ec1_g1_path_grid_20261110/README.md)

11 月 10 日，S13 补充核对两段固定的相邻首峰越阈时差。4 mm 版条件性 MAPE **4.72%**，论文同一记录的跨面板时标待确认。对同半径 S10 自由场用同一越阈规则，S13 4 mm／2 mm 提前 **20.73／23.16 μs**，实验约 **70 μs**。与原幅值、交付和入选分开记录。[相邻时差、同半径对照和台面照片](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/propagation_review_20261110/README.md)

11 月 10 日 10:34，S13 **8982949** 的共同原生前缀到 **1.955 ms**。固定 S3、S8 的实测 APE 为 **46.95%／57.78%**，两点仍高于 30%。S9 待回收，新三点实测 MAPE 留空，下限已为 **34.91%**。该轮近地竖向加密尚未改变待审结论。[三点波形和逐项 APE](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/prefix_20261110_103427_8982949/index.html)

11 月 10 日 10:12，S06 **8981257** 正常交付四点 **0–5 ms**，每点 **47,746** 个样本。横街加密后实测全组 MAPE **27.28%**、论文数值 **10.40%**，实测仍为 **2／4** 点 APE ≤30%。S13 **8982949** 的原生前缀共同到 **1.827 ms**，S3 实测 APE **47.23% → 46.95%**，其余两点待出。[S06 完整审核包](../case_reviews/Fouchier2020-Tjunction-RP80/transverse_x_grid_20261110/job-8981257-20261110_101837-qt8bil92/index.html) · [S13 三点阶段证据](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/prefix_20261110_101854_8982949/index.html)

11 月 10 日 09:39，S04 **8980940** 完整交付四点 **0–5 ms**，每点 **216,551** 个原生样本，两处接缝通过复核。固定 B1／B2 各四发实测首峰 MAPE **19.74%／19.73%**，遮蔽侧 11 项 **23.66%**，四点到达 14 项 **12.08%**。A 点仍无匹配首峰，14 项全组首峰 MAPE 留空。[四点全程、逐项 APE 和终态核验](../case_reviews/Gabriel2023-Corner100pct/job-8980940-continuation/index_review_20261112.html)

Xiao 实测储备已补图 5-16 与四点原生波形叠图。ps1 入射首峰 APE **2.75%**。ps2 中央开口首峰在两候选侧的实测 APE 为 **24.77%／19.56%**，同发相对 ps1 的峰间时差 APE 为 **10.24%／9.93%**。实际受压侧及绝对时间零点待核，作为储备单列。[实验原图、四点峰值和时差](../case_reviews/Xiao2019-SteelPosts-M1V3/first_front_review_20261110/README.md)

11 月 10 日 07:56，S06 横街加密 **8981257** 回收到 **3.428 ms**，四个固定首峰可比。S9 实测 APE **36.45% → 34.48%**，仍高于 30%。四点实测 MAPE **27.78% → 27.28%**，作者 OpenFOAM **11.09% → 10.40%**。新值为全分母首峰阶段结果，完整 0–5 ms 压力交付仍在途。原基线和人工审核范围保留。[四点原生波形和新旧 APE](../case_reviews/Fouchier2020-Tjunction-RP80/transverse_x_grid_20261110/prefix-8981257-20261110_075608-n09kj42h/index.html)

11 月 10 日 07:01，MicroBlast 非平行障碍阵列有限台面预检 **8983205** 在 XYFS02 正常完成。原生严格检查通过 **2,466,716** 个棱柱，两个固定采样面偏移 **3.135／1.015 mm**，10 g 半球几何占据折算 **9.990 g**。原底层质量失败、两点六项实测和照片范围均保留。零时刻预检与后续物理仿真分列，当前 APE／MAPE 留空。[独立审核包](../case_reviews/Farrimond2025-MicroBlast-Irregular/README.md) · [原生终态](../case_reviews/Farrimond2025-MicroBlast-Irregular/job-8983205/mesh-preflight.json)

11 月 10 日 06:47，S06 横街加密 **8981257** 四点回收到 **2.685 ms**。S8 固定首峰 **3.0883 kPa**，实测 APE **30.145% → 30.129%**，仍略高于名义 30% 门槛。S4／S6 固定上游两点 MAPE **22.26%**，S9 首峰和四点新 MAPE 待回收。[三处固定首峰的波形与两版 APE](../case_reviews/Fouchier2020-Tjunction-RP80/transverse_x_grid_20261110/prefix-8981257-20261110_064748-61to9y0k/index.html)

11 月 10 日新增实测储备 **Denny 2025 准确粮仓**。预选一个 1∶250 曲面钢构工况，固定 12 个台面测点，B2、B3 因每发均测列为控制点。已归档实验与论文 Viper 不同的源项，核出 D2 两图实测红线峰值差 **142.46 kPa**、C2 图表位置差约 **153 mm**。实测分母、几何和源项待核，独立仿真与 APE／MAPE 待补。储备与首版 13 个场景分列。[原文、测点与实测图读](../case_reviews/Denny2025-AccurateSiloes/README.md)

准分形障碍 pFI-3／SoD125 列入实测储备。已绑定五个已发表实测均值与试验坐标，作者 Apollo 的三档结果单列。S7、S8 的模型位置与实测相差 **60.83／90.00 mm**，作者数值误差以三个坐标对应点报告。C 集群 **8981543** 正常完成原生网格及五个固定采样面预检，最大面心偏移 **3.54 mm**。物理短窗 **8981611** 已获配 C 集群节点，域内 62.5 g 等效装药，记录五点并优先核算 S10 的 0–3 ms 峰值。[五点原文、短窗条件及叠图](../case_reviews/Isaac2024-Prefractal-PFI3-SoD125/README.md)

11 月 10 日 02:47，S04 的 x 向短窗 **8981431** 正常完成，四条压力完整覆盖 **0–1 ms**。B1 四发实测首峰 MAPE **19.74% → 17.88%**，仍为 **4／4** 项 APE ≤30%。A 的固定 **0–0.490 ms** 窗缺合格首峰，完整组 MAPE 留空。完整 5 mm 续算 **8980940** 继续运行。[终态逐项误差](../case_reviews/Gabriel2023-Corner100pct/job-8981431/incident_comparison.json) · [原文和新旧原生叠图](../case_reviews/Gabriel2023-Corner100pct/incident_x_grid_20261110/README.md)

11 月 10 日 03:34，S06 横街加密的上游控制点 S4 达到固定取峰条件，实测 APE **27.45%**，与基线一致，S9 待首峰。储备场景 pFI 的 S10 原生最大值已高于名义 30% 允许上限，重采样和五点中值核验也仍超限。04:42，S07 等效气源作业 8981762 完整交付四点 **0–2 ms** 短窗，G1 峰值 **140.264 kPa**，实测条件性 APE **32.15%**、论文 OctVCE **5.86%**。早段全域最低绝压 **0.600 kPa**、最低温度 **75.25 K**，完整四点 MAPE 留空。[S06 波形与 APE](../case_reviews/Fouchier2020-Tjunction-RP80/transverse_x_grid_20261110/prefix-8981257-20261110_033435-hdwnx1dr/index.html) · [S07 短窗终态](../case_reviews/A07/followup/ec1_ideal_balloon_short_20261110/job-8981762-physical-murzubz9/short_review.json) · [pFI 原生与重采样峰值](../case_reviews/Isaac2024-Prefractal-PFI3-SoD125/prefix-8981611-20261110_033036/s10_sampling_sensitivity.png)

S08 的固定三点已并列 **9 版**，含 6 个完整版本和 3 个短窗。流向对齐完整版可单审 **S2-1（12.08%）** 或 **F1-1（29.20%）** 的实测峰值 APE，同版 F2-1 **43.86%**、地面全组 MAPE **37.79%** 保留。[九版峰值 APE 热图与原表](../case_reviews/Beyer1986-Test4/followup/fixed_point_stability_20261110/index.html)

11 月 10 日的[七案批量可视化](../case_reviews/admission_batch_20261110.html)为当前人工批复入口。S11 的 4.5 mm 版已完整交付，固定三点实测首峰 MAPE **20.11%**，3／3 项名义 APE ≤30%。S04 5 mm 完整窗与 S06 横街加密均通过 `yhbatch` 在 XYFS02 继续运行。S13 三点实测首峰 MAPE **53.08%**，按原文 200 kHz 带宽核查后仍约 **53.08%**，本轮保留为诊断。[S13 原文、波形及逐点灵敏度](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/measurement_bandwidth_20261110/README.md)

S13 单次近地竖向对照 **8982949** 已获配 C 集群 XYFS02 的 **cnode2429**。仅改离台面 **20–100 mm** 的竖向间距 **4 → 2 mm**，沿用 S3、S8、S9、时间步控制、爆源和名义几何，计划 **4,841,340** 单元。原六点组继续单列，三点新 APE 待回收。[原文、网格图和固定合格区间](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/ground_grid_20261110/README.md)

S06 另提交事前固定的两个上游控制点。已交付基线 S4／S6 实测 APE **27.45%／17.07%**，两点 MAPE **22.26%**，图读灵敏度 **19.07%–25.21%**。05:37 的横街加密版已覆盖两个固定首峰，实测 APE 和两点 MAPE 同精度显示一致。原四点基线 MAPE **27.78%**，横街加密的 S8／S9 仍在途。[两点波形与原文](../case_reviews/Fouchier2020-Tjunction-RP80/upstream_controls_review_20261110/README.md) · [加密版原生回读](../case_reviews/Fouchier2020-Tjunction-RP80/transverse_x_grid_20261110/prefix-8981257-20261110_053741-1cwvf0m0/summary.json)

11 月 10 日 05:24，pFI-3 储备 **8981611** 正常交付五点 **0–3 ms** 短窗。S10 对实测均值的条件性 APE **90.13%**，重采样检查仍超 30%。全组 MAPE 留空，暂缓入选。[终态三条时程叠图](../case_reviews/Isaac2024-Prefractal-PFI3-SoD125/job-8981611-physical-fwcnmsw7/s10_published_trace_overlay.png) · [短窗交付和固定 APE](../case_reviews/Isaac2024-Prefractal-PFI3-SoD125/job-8981611-physical-fwcnmsw7/short_review.json)

2026-11-07。默认一个独立物理场景只保留一个代表工况。装药量、测距、重复试次、网格与步长的变化归入同一场景。换论文、换数值方法或同一装置做等比例缩放也不增加首版覆盖。若拟保留第二工况，先写清它增加的物理机制或端到端交付能力，再单独审核。按实测来源可信度、工况与测点匹配、交付完整性及物理健康定代表工况，既有误差全部留存。

| 进度口径 | 数量 | 计入范围 |
| --- | ---: | --- |
| 独立场景数 | **13** | 12 个有可追溯的实测资料、1 个仅有论文数值。11 个已有代表工况的完整压力时程 |
| 实测误差达标数 | **7** | 固定全组峰值 MAPE 名义 ≤30% 的有 S01、S02、S05、S06、S07、S10、S11。S07 保留等效源限制。S04 的到达时间达标单列，其固定峰值组未闭合 |
| 人工入选数 | **9** | S01、S02、S04、S05、S06、S07、S10、S11、S12 |
| 正式 参考基准 数 | **0** | 见[人工审核索引](../case_reviews/index.json)及[构建状态](../README.md) |

计数覆盖下表 S01–S13。时程完成、可比较特征、误差达标、人工入选及正式 参考基准 分开记录。所有误差按既定测点、参考组和窗口报告，实测与论文数值分开。没有完整的必需预测时不缩分母，零或近零参考须在开算前约定替代尺度。

实测储备 **MicroBlast 非平行障碍阵列** 固定一个半球 PE10 工况，G3 反射压力和 G5 地面入射压力各有三条实测峰值，公开图窗为 1–4 ms。XYFS02 作业 **8982755** 的 **1,800,048** 个共形棱柱通过严格网格检查，两处采样面心偏移 **3.13／1.81 mm**。压力物理积分为零，APE／MAPE 待补。装置照片给出台面前缘图读 **−159.4 mm**，横向边界、装药映射和时间零点继续核对。同论文自由场图 2 单列为诊断，固定参考沿用不规则阵列图 4。储备与首版 13 个场景分列。[原文、装置和两点六条实测曲线](../case_reviews/Farrimond2025-MicroBlast-Irregular/README.md) · [台面边缘图](../case_reviews/Farrimond2025-MicroBlast-Irregular/table_edge_readback.png) · [零时刻预检执行记录](../case_reviews/Farrimond2025-MicroBlast-Irregular/job-8982755/mesh-preflight.json)

[本轮五份批量审核](../case_reviews/admission_batch_20261109.html)集中提交 S10、S11、S06、S05 的固定全组峰值审核，以及 S04 的固定局部峰值与到达时间复审。

[测点与指标的集中批复表](../case_reviews/admission_batch_20261109.html#scoped-review)并列 S04、S05、S08、S09 和 Xiao 储备的可审范围，保留各自固定全组。Xiao 新增同发上游归一化诊断，屏障后三点实测条件性 MAPE 为 **23.52%／21.90%**，上游 ps1 独立峰值 APE **2.75%**。感压侧与早段低绝压仍单独记录，储备未计入首版 13 个场景。[原表、三点对比图与原生复算](../case_reviews/Xiao2019-SteelPosts-M1V3/transmission_review_20261110/README.md)

11 月 10 日 01:22，S11 下游 4.5 mm 加密作业 **8976290** 正常结束。固定三点完整覆盖 0–5 ms，实测 MAPE **20.11%**（**3／3** 名义 APE ≤30%），作者 OpenFOAM 数值 MAPE **14.92%**。S3 实测 APE **31.46% → 17.36%**，S5 图读范围跨 30%，早段低绝压 **0.691 kPa** 仍保留。[终态三点波形、原文与逐项 APE](../case_reviews/Fouchier2020-StraightStreet-RP80/distal_y_grid_20261109/job-8976290-20261110_012357-a_7qfs5d/index.html)

11 月 10 日，S06 横街单次定向加密 **7.61 → 3.80 mm**，四点固定比较保持。目标 S9 基线实测 APE **36.45%**，名义 30% 门槛对应峰值下限 **1.6114 kPa**。首作业 **8981223** 因串行预检选到另一等距面，在求解前终止。重提 **8981257** 通过 `yhbatch` 获配 C 集群 XYFS02 的 **cnode4547**，继续核对原采样面，APE 待回收。[原文、网格范围、失败记录与固定判据](../case_reviews/Fouchier2020-Tjunction-RP80/transverse_x_grid_20261110/README.md)

01:40，S06 **8981257** 已通过原生预检并启动 32 MPI 求解。四个名义坐标不变，S9 串行和 MPI 均落在原右侧对应单元，面心较基线相差 **1.731 nm**。四点首段共同时钟 **1.094 μs**，APE 待固定首峰。[四点原生执行记录](../case_reviews/Fouchier2020-Tjunction-RP80/transverse_x_grid_20261110/prefix-8981257-20261110_014022-0ct57l6b/summary.json)

[四个暂缓场景的逐点 APE](../case_reviews/pointwise_review_20261109.png)集中对照 S04、S05、S08、S09 的历史结果。固定重点组和全组分开报告。S04 的 2 ms 接缝独立核验已归档。[S04 原生接缝证据](../case_reviews/Gabriel2023-Corner100pct/source_partition_20261108/continuation_readiness_20261108/job-8960760/independent-replay-audit.json)

S04 的 3 ms 检查点已写出，64 个分区各 10 项所需字段齐全，统一时间元数据一致。该检查点尚未单独回放。[3 ms 校验反馈](../case_reviews/Gabriel2023-Corner100pct/source_partition_20261108/continuation_readiness_20261108/checkpoint_3ms_20261109/verification.json)

S04 原作业 8958868 因壁钟预算中止，四点压力回收至 **4.540 ms**。续算 **8963453** 从 **4.000 ms** 接续并正常结束，四点各交付 **223,131** 个 0–5 ms 原生样本。固定遮蔽侧峰值 MAPE **30.69%**，B1／B2 各四发的峰值 MAPE **26.32%／27.06%**，实测到达时间 MAPE **13.79%**。A 点固定首峰仍缺，14 项实测峰值全组 MAPE 留空。[完整时程与逐项误差](../case_reviews/Gabriel2023-Corner100pct/source_partition_20261108/job-8963453-continuation/index.html) · [4 ms 续算接缝](../case_reviews/Gabriel2023-Corner100pct/source_partition_20261108/continuation_readiness_20261108/startup-8963453/verification.json)

S04 补评正相冲量。作者工作簿对表 A1 的 12 个实测冲量复算 MAPE **0.54%**。完整作业 **8963453** 的固定 A、B1 测点实测冲量 MAPE **17.86%／17.62%**，6 项可比且均 ≤30%。B2／B3 在 5 ms 内未穿零，12 项全组冲量 MAPE 留空。[原文、逐点 APE 与积分图](../case_reviews/Gabriel2023-Corner100pct/positive_phase_impulse_20261109/README.md)

S04 遮蔽侧 y 向单次 **7 → 5 mm** 对照 **8973953** 在 C 集群 **cnode4781** 正常结束，四点 **0–2.060 ms** 压力完整。固定遮蔽侧 11 项实测峰值 MAPE **30.69% → 23.66%**，**8／11** 项 APE ≤30%。B1／B2 实测 MAPE 为 **19.74%／19.73%**，B3 为 **34.12%**。A 点固定首峰仍未匹配，14 项全组 MAPE 留空。完整 **0–5 ms** 结果继续按源区修正 7 mm 版独立审核。[终态原表、波形和逐项 APE](../case_reviews/Gabriel2023-Corner100pct/job-8973953/index.html) · [加密条带与调度执行记录](../case_reviews/Gabriel2023-Corner100pct/shadow_y_grid_20261109/README.md)

S04 5 mm 短窗的固定 14 项实测到达时间 MAPE **12.08%**，**12／14** 项 APE ≤30%，论文 Viper 四项 MAPE **5.10%**。同版本续算 **8975795** 已在 XYFS02 的 **cnode5366** 启动，复用 **2 ms** 原生检查点。四点接缝后各五步逐项一致，每点 **1,604** 个重叠步的最大压力差 **0.6954 Pa**。完整 5 ms 交付待回收。[到达时间图、逐项 APE 和续算证据](../case_reviews/Gabriel2023-Corner100pct/shadow_y_grid_20261109/continuation/README.md)

11 月 9 日 21:32，S04 **3.000 ms** 原生检查点已核验，覆盖 **64 × 10** 项分区字段及四点交接压力，独立重启待验证。作业继续运行至至少 **3.053695 ms**。按近期速率外推，目标尚需约 **6 小时**，内部预算约余 **3.3 小时**。[检查点原生执行记录](../case_reviews/Gabriel2023-Corner100pct/shadow_y_grid_20261109/continuation/checkpoint-3ms-8975795-20261109_213150/verification.json) · [壁钟投影](../case_reviews/Gabriel2023-Corner100pct/shadow_y_grid_20261109/continuation/wallclock-8975795-20261109_213224/forecast.json)

11 月 10 日，S04 **8975795** 因原生壁钟预算结束，四条压力归档共同到 **3.910974 ms**，完整交付未通过。新作业 **8980940** 经 `yhbatch` 在 XYFS02 获配 **cnode5626**，从 **3 ms** 同网格接续，启动接缝已核验。04:50 验证新写出的 **4 ms** 场，64 个分区各 10 项字段、统一时钟及四点交接样本齐备。目标仍为 **5.010 ms**。[终态归档与接续计划](../case_reviews/Gabriel2023-Corner100pct/shadow_y_grid_20261109/continuation/README.md) · [4 ms 原生核验](../case_reviews/Gabriel2023-Corner100pct/shadow_y_grid_20261109/continuation/checkpoint-4ms-8980940-20261110_045058/verification.json)

S04 两版同截于 **2.060 ms**，按原正相规则，5 mm 版 A／B1 冲量实测 MAPE **17.88%／17.97%**，六项可比且全部 APE ≤30%。B2、B3 尚未穿零，保留固定 12 项分母，全组冲量 MAPE 留空。[共同短窗冲量图与逐项误差](../case_reviews/Gabriel2023-Corner100pct/positive_phase_impulse_20261109/README.md)

S11 低压定位作业 **8975967** 已在 C 集群 XYFS02 的 **cnode1803** 正常结束。原三点各 **1,991** 条样本逐值一致。全域最低绝压 **0.691 kPa** 位于距源心 **4.56 mm** 的 **1 mm** 单元。全程 **171** 个 ≤1 kPa 步的最低值位置都在初始 **20 mm** 源区内，后续影响待验证。已有实测三点首峰 MAPE **24.81%** 单列。[空间定位图与原生核验](../case_reviews/Fouchier2020-StraightStreet-RP80/early_extrema_20261109/README.md)

S11 下游单次定向加密 **8976290** 通过 `yhbatch` 在 XYFS02 获配 **cnode1806**。距源 **0.758–1.244 m** 的沿街网格 **9 → 4.5 mm**，其他方向、源项、数值控制和三个固定采样面保持。完整 **0–5 ms** 待回收。基线 S3 峰值 **4.430 kPa**，名义 30% APE 下限 **4.524 kPa**。[加密区图与事前判据](../case_reviews/Fouchier2020-StraightStreet-RP80/distal_y_grid_20261109/README.md)

S11 加密版已回收 **0–0.132 ms**。原 **0.050–0.112 ms** 的低压窗两版最低绝压分别为 **691.082／691.135 Pa**，均为 **171** 步 ≤1 kPa，窗内实际中位步长同为 **0.070714 μs**。首峰仍待覆盖。[同窗健康图与原生执行记录](../case_reviews/Fouchier2020-StraightStreet-RP80/distal_y_grid_20261109/README.md)

S11 加密版三点时程回收到 **0.794 ms**，上游控制点 S5 固定首峰 **14.962 kPa**，实测／论文 APE **27.53%／18.63%**，与原版一致。S2、S3 尚待首峰，实测和论文全组 MAPE 仍留空。[首峰波形和逐点 APE](../case_reviews/Fouchier2020-StraightStreet-RP80/distal_y_grid_20261109/prefix-8976290-20261109_205755-fro8pcir/index.html)

S11 加密版回收到 **1.942 ms**。S2 固定首峰 **10.399 kPa**，与基线相差 **0.224 Pa**，实测／论文 APE **15.45%／18.50%**。S5、S2 两个控制点均达名义 30% 实测门槛。S5 读图范围跨过 30%，S3 仍待覆盖，两组全组 MAPE 留空。[两点原生波形和逐项 APE](../case_reviews/Fouchier2020-StraightStreet-RP80/distal_y_grid_20261109/prefix-8976290-20261109_221857-cn5whx10/index.html)

23:58，S11 加密版回收到 **3.543 ms**，三个固定首次评测窗均已覆盖。目标 S3 实测 APE **31.46% → 17.36%**，图读灵敏度 **11.79%–22.27%**。实测暂算 MAPE **20.11%**，**3／3** 项名义达标，论文数值暂算 **14.92%**。S5 读图范围跨过 30%，原低绝压独立保留，完整 **0–5 ms** 交付待核。[三点原生波形、固定窗口与 APE 图](../case_reviews/Fouchier2020-StraightStreet-RP80/distal_y_grid_20261109/prefix-8976290-20261109_235859-1fmpiykl/index.html)

S05 单次下游定向加密 **8963364** 已完整交付 **25 条 0–50 ms** 压力。保持 60 mm 核心网格，仅将下游传播方向网格由 **148.39 mm** 降至 **74.19 mm**。固定 24 项实测峰值 MAPE **31.19% → 29.969%**，实测 APE ≤30% 从 **10／24 → 12／24**，固定六点 **20.40%**，论文 AUTODYN **33.46% → 32.06%**。FF12 仍为 **56.33%**。提交人工复审。[下游加密终态](../case_reviews/A05/followup/c_core60_20261109/ff12_propagation_20261109/result/index.html) · [60 mm 基线](../case_reviews/A05/followup/c_core60_20261109/result/index.html)

S05 原表 B.2 的实测峰值以整数 kPa 列出。假设独立四舍五入至 1 kPa，全组 MAPE 为 **28.52%–31.33%**，固定六点为 **20.11%–20.70%**，按原表已达标的 12 点均保持。现行评分按刊载值 **29.969%**。[原表及 24 点灵敏度](../case_reviews/A05/followup/c_core60_20261109/ff12_propagation_20261109/reference_precision_20261109/README.md)

S08 的横向网格对照 8962903 将中央两条带横向间距由 79.59 mm 改为 39.80 mm。07:19 正常结束并回收 **19 条 0–60 ms** 时程，逐字节延续 13.409 ms 快照。三组实测峰值 MAPE **37.80%／36.62%／37.33%**，原 30% 达标点身份保持。重点三点 MAPE **27.10% → 28.12%**，实测与仿真的同距正向、斜向峰值排序仍相反。九点原生取面确认 F1-1 换面 38.34 mm、F2-1 面中心保持、S2-1 偏移减至 1.94 mm。[S08 终态与逐点 APE](../case_reviews/Beyer1986-Test4/job-8962903/index.html) · [九点原生取面](../case_reviews/Beyer1986-Test4/followup/c_lateral_grid_20261109/README.md#九个地面点的原生取面)

S08 单次 F2-1 流向对齐 **8968724** 正常结束，19 条 **0–60 ms** 压力逐条延续 **25.227 ms** 快照，三个固定全组峰值均保持。取面流向偏移 **19.05 → 0 mm**，F2-1 峰值 **140.42 → 139.35 kPa**、实测 APE **43.43% → 43.86%**。固定三点 MAPE **28.12% → 28.38%**，两版均 **2／3** 项达标。对齐版三个固定全组 MAPE **37.79%／36.58%／37.29%**，达标点身份保持。[完整波形与全组逐点 APE](../case_reviews/Beyer1986-Test4/job-8968724/index.html)

S08 同网格时间步短窗 **8973410** 在 C 集群 **cnode5490** 正常结束。**maxCo 0.15 → 0.10** 使 F2-1 固定峰附近平均实际步长下降 **33.53%**，该点 APE **43.86% → 43.93%**，固定三点 MAPE **28.38% → 28.50%**，两版均 **2／3** 项达标。19 条压力覆盖 **0–3.5 ms** 短窗，原 60 ms 评分独立。[短窗完整结果](../case_reviews/Beyer1986-Test4/job-8973410/index.html)

S08 作业 **8975249** 在 C 集群 XYFS02 检验装药相交 x／z 条带 **20 → 10 mm**。原生 **2,335,446** 单元通过网格检查，装药覆盖单元 **448 → 1,792**，质量和超额内能一致。19 条压力完整交付 **0–3.5 ms**。F2-1 实测 APE **43.86% → 43.63%**，固定三点 MAPE **28.38% → 28.52%**，两版均 **2／3** 项 APE ≤30%。未通过追加 60 ms 的事前准确度条件。另以完整基线复核表 5 地面总冲量，九点条件性 MAPE **46.55%／44.30%**，两种定义均 **1／9** 项 APE ≤30%，原文积分定义待核。[短窗终态和全部逐点 APE](../case_reviews/Beyer1986-Test4/job-8975249/index.html) · [实验冲量图](../case_reviews/Beyer1986-Test4/followup/ground_impulse_20261109/README.md)

S08 墙顶竖向对照 **8979167** 在 **cnode4449** 正常结束，19 条压力完整覆盖 **0–3.5 ms**。竖向仅改 **0.42–0.6858 m** 和 **0.6858–1.5 m**，原生 **2,462,304** 单元通过网格检查，装药 448 单元、质量和能量均保持。F2-1 实测 APE **43.86% → 44.88%**，固定三点 MAPE **28.38% → 29.84%**，均 **2／3** 项达标。原生最低绝压 **1.152 → 0.374 kPa**，位置未定位。该版在短窗收尾。[原图、波形与逐项 APE](../case_reviews/Beyer1986-Test4/followup/c_crest_normal_20261109/README.md)

Xiao 八柱透空屏障作为独立实验储备，作业 8961953 已正常完成并回收 **11 条 0–20 ms** 压力。两侧各 **4／4** 个固定点实测 APE ≤30%，实测诊断 MAPE **16.75%／15.50%**，论文数值 **7.52%／8.22%**。屏障后三点两侧仿真峰值均低于同装置三发实测的各点最小值。实际受压侧和起爆早段低压位置待核，首版 13 个场景计数单列。[Xiao 终态批量证据](../case_reviews/Xiao2019-SteelPosts-M1V3/physical_20261109/job-8961953/index.html) · [三发原表与仿真偏差](../case_reviews/Xiao2019-SteelPosts-M1V3/repeatability_20261109/README.md)

Xiao 原工况的短窗回放 **8968933** 已正常完成。11 条压力各 **2,253** 项与原作业一致。早段 **0.515 kPa**、**125.05 K** 出现在装药后上方同一单元，最近固定测点距该单元 **4.149 m**。68 步中 61 步的最低绝压在源区 x 网格突变旁。局部过渡作业 **8969200** 建出 **4,880,165** 单元，因严格检查发现 **142** 个低行列式单元在积分前停止。原网格同口径复查 **8969316** 已证实两版 142 个单元逐一重合，含外域边缘 **114**、支撑下部 **28**，均在调整范围之外。S08 原生审计确认 **1 μs** 时间步上限高于早窗 **0.878 μs** 的实际最大步长。[Xiao 极值和网格位置图](../case_reviews/Xiao2019-SteelPosts-M1V3/early_extrema_20261109/README.md) · [S08 共同窗口与步长](../case_reviews/Beyer1986-Test4/followup/c_f2_registration_20261109/README.md)

Xiao 共用质量调整的两套网格经 **8969508** 严格验证，低行列式单元均为 **0**，六个测压板面的采样几何与原版一致。基线 **8970518** 与源区过渡 **8970514** 已完成并回收 11 条固定短窗压力。源区过渡的最低绝压 **0.518 → 0.536 kPa**，最低温度 **125.23 → 125.93 K**，极值移至装药另一侧。同网格 **maxCo 0.15 → 0.10** 对照 **8972311** 已正常结束，实际中位步长缩短 **33.45%**，最低绝压 **0.518 → 0.521 kPa**、最低温度 **125.23 → 126.40 K**，极值仍在同一单元。短窗仅供健康诊断。[双网格原生核验](../case_reviews/Xiao2019-SteelPosts-M1V3/early_extrema_20261109/job-8969508/quality_pair_verification.json) · [短窗终态与实际时间步](../case_reviews/Xiao2019-SteelPosts-M1V3/early_extrema_20261109/README.md)

S09 原报告 A1／B1／C1 均标注后壁 AB-1 以 **250 kHz** 采集。三份完整仿真的 AB-1 半高宽为 **78.81–80.41 μs**，任意均匀采样相位的峰值下界仍为 **7.862–8.145 MPa**，实测最高 **1.610 MPa**。附录 A2／B2／C2 后段累计冲量亦高于 AB-2 表值，先前约 12.5% 的冲量误差仅作条件性证据。[原文、三版波形和六点误差复算](../case_reviews/ERDC-SL99-5-0p11kg/followup/backwall_peak_width_20261109/README.md)

S09 的 AB-2／AB-3 在三版完整仿真中峰值和峰时均相同。三发实测中 AB-3 的峰值均高于 AB-2，为其 **1.46–2.79 倍**，且报告到达均早 **0.04–0.05 ms**。若两点共用同一预测峰值，原六项实验最多 **4／6** 项可达 30%，三版实际各 **3／6**。正式全组继续使用 18 项。[两点原表、对照图及诊断 MAPE](../case_reviews/ERDC-SL99-5-0p11kg/followup/backwall_peak_width_20261109/README.md#装药两侧的-ab-2ab-3)

S09 原报告第 2–4 页的实物尺寸可复算腔室及总几何容积，表 2 的装药加载密度与所选 **0.110 kg C‑4** 未直接互算。另有作者独立的 **0.280 kg** CTH 缩放工况。已分开归档这两套来源和质量换算缺口。[原文、装药口径与容积复核](../case_reviews/ERDC-SL99-5-0p11kg/followup/source_geometry_readback_20261109/README.md)

S09 三次完整仿真在固定 18 项中达标的 **6 项身份完全相同**。4 mm 版排气管九项 MAPE **31.60%**，同两份 5 mm 的 **32.38%／32.53%** 接近。4 mm 版腔室九项 **210.46%**，保留固定全组及各分组误差。[三版六点逐试次热图](../case_reviews/ERDC-SL99-5-0p11kg/followup/pressure_pickoff_audit_20261108/README.md)

S09 同发相减消去共同断线触发偏移。固定四段共 12 项传播时差，三版条件性 MAPE **12.22%／12.24%／12.27%**，均 **12／12** 项 APE ≤30%，阈值与表列舍入扰动下最大单项 **26.07%**。AB-5 → AB-10 时差仍整体偏长，腔室对称两点的相对先后仍未复现。绝对到达时间待匹配，峰值维持原组。[三版传播时差图、原文及逐项复算](../case_reviews/ERDC-SL99-5-0p11kg/followup/arrival_interval_20261109/README.md)

Anthistle A2 首算 **8962584** 与作者源卡对照 **8963218** 均已交付两点 **0–5 ms**。两版原生首峰均早于各自固定窗，S402 的窗内后续峰单列，两版均 **0／6** 项首峰可比。作者源卡版全域最低绝压 **0.092 kPa**，同刻两点仍为 104 kPa，低压位置待核。[首算终态](../case_reviews/Anthistle2016-QuarterCell-A2/job-8962584/index.html) · [作者源卡终态](../case_reviews/Anthistle2016-QuarterCell-A2/job-8963218/index.html)

S13 以原始试验表 4.11 固定轴向三点。作业 **8962834** 已正常结束，三点原生压力均完整覆盖 **0–5 ms**。S3／S8／S9 实测 APE **47.23%／57.91%／54.09%**，三点实测 MAPE **53.08%**，论文数值 **40.59%**。三个首峰窗的实际步长上限约 **0.115 μs**，原 1 μs 上限未触发。原六点分母另列。[S13 三点终态与 APE](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/job-8962834/index.html)

S03 的 CE9 台面与曲面障碍已在 C 集群生成 2,170,816 单元的共形诊断网格，通过原生严格拓扑与几何检查。五点各自映射到曲面墙的独立网格面，最大中心偏移 4.230 mm。正式压力预测及 APE／MAPE 待补。[五点可视化与原生执行记录](../case_reviews/A02/followup/ce9_mesh_preflight_20261108/job-8960568/index.html)

S03 新增同台面 C8 的自由场实测旁证。两项近场图示 TNT 超压当量约 0.53、0.79。C8 和 CE9 K10 按各自试次、仪器和压力分别保留，五个曲面主评分点不变。开算前仍缺同密度 Hexomax EOS。[原文与校核图](../case_reviews/A02/followup/ce9_source_validation_20261109/README.md)

S07 实物候选的原生预检 **8968476** 正常结束，315.8 万单元通过严格几何和拓扑检查，G1、G3、G11、G21 的独立壁面采样偏移均为 **3.54 mm**。本次物理积分为 0，四项实测峰值及 **8／8／8／12 ms** 固定窗继续保留。正式求解仍需实物装药、外域边界与端墙尺寸证据。[四点图与原生执行记录](../case_reviews/A07/followup/ec1_mesh_preflight_20261109/job-8968476/index.html)

S13 的名义阵列若保留 20 mm 安装孔的整孔净空，P4 半径上限为 772.82 mm，表列为 780 mm。仍需核对实际安装和坐标，保留六点分母。[安装原文、图和推导](../case_reviews/Fouchier2020-Channeling-RP80/port_clearance_20261109/README.md)

S03 采用 6.25 mm 均匀网格消除加密交界，凹单元从 8,879 降至 70，严格几何检查仍未通过。剩余凹单元集中在半圆柱两端，每端 35 个。S04 的在途压力前缀已覆盖四个固定到达窗，实测 14 项和 Viper 4 项到达时间 MAPE 暂为 13.79% 和 6.73%，完整 5 ms 压力交付仍在途。[S03 凹单元与预检](../case_reviews/A02/followup/ce9_mesh_preflight_20261108/README.md) · [S04 四点到达图](../case_reviews/Gabriel2023-Corner100pct/source_partition_20261108/arrival_prefix_20261108/arrival_comparison.png)

## 去重后的场景与下一步

| 场景与来源 | 代表工况及物理区别 | 固定测点或原图候选点 | 已有 APE／MAPE | 缺口及下一步 |
| --- | --- | --- | --- | --- |
| **S01 窄径敞口钢管** · [Kristoffersen 2024 · A03](../case_reviews/A03/README.md) | 第一轮 200 mm 内径、3 m 长、名义 20 g C‑4，长径比 15。沿轴传播、内壁反射与管口泄放 | Pi02、Pi03、Pi04，试次 1／2／4 共 9 项 | 实测峰值三试次 **7.11%／13.78%／6.78%**。单点最高 APE 32.14%。4 ms 冲量补评实测 22.79%、EPX 16.38%。[逐点 APE](../case_reviews/A03/reviewed_package/peak_comparison_diagnostic.csv) | 已人工入选。保留 22 g 等效源与时钟限制。第二轮 PIPE131–134 和外部网格变体只作补充，暂停续算 |
| **S02 宽径敞口钢管** · [Kristoffersen 2024 · PIPE99](../case_reviews/Kristoffersen2024-Pipe99-400g/README.md) | 400 mm 内径、3 m 长、长径比 7.5，名义 400 g。管径和外径改变，径向反射路径及管口泄放几何均变。与 S01 共用测量类型 | Pi02／03／04，距源轴向 0.60／1.30／1.40 m；实测两试次 6 项、EPX 3 项，0–4 ms | 峰值实测 **8.61%**、EPX **26.32%**；4 ms 冲量实测 7.01%、EPX 5.03%，单列为补评。[逐点审核](../case_reviews/Kristoffersen2024-Pipe99-400g/job-8943527/index.html) | **2026-11-08 已人工入选。** 保留 405 g 等效质量、瞬时 JWL、刚性壁及扇区近似。其余八档作补充证据 |
| **S03 半圆柱障碍** · [Gavart／IRSN · A02](../case_reviews/A02/followup/ce9_trial_crosscheck_20261107/index.html) | CE9，41.5 g Hexomax、0.27 m，台面半圆柱曲面反射与绕射 | K3、K4、K6、K7、K8，角度 30°／60°／90°／120°／150°，已生成五点曲面采样配置 | 五点实测峰值已归档。期刊图 15 的[五点到达时间](../case_reviews/A02/followup/ce9_peak_timing_20261107/README.md)补充归档。已绑定同工况试次 5–7 与[台面 K10／K11 控制参考](../case_reviews/A02/followup/ce9_trial_controls_20261108/README.md)。[归一化复核](../case_reviews/A02/followup/ce9_pressure_basis_20261108/README.md)支持约 1 bar 的图面尺度，现场气压待核。独立仿真 APE／MAPE 待补 | **未覆盖，实测优先。** 封闭台面及半圆柱几何已备。Hexomax EOS、环境、求解域和峰值窗口待核。到达补评另需核对触发偏移和提取规则。[CE9 输入](../case_reviews/A02/followup/ce9_input_v1/README.md) |
| **S04 有限刚性直角拐角** · [Gabriel 2023](../case_reviews/Gabriel2023-Corner100pct/README.md) | 100% 刚性钢构、21.3 g PE‑4，绕单个直角到遮蔽侧。75% 是缩尺证据。Gajewski A04 与 Denny 的砖源和不同装置分别保留资料，首版归入同一绕角能力 | A、B1、B2、B3，0–5 ms；14 项实测、4 项 Viper | [源区修正 7 mm](../case_reviews/Gabriel2023-Corner100pct/source_partition_20261108/job-8963453-continuation/index.html)与 [5 mm 遮蔽侧加密](../case_reviews/Gabriel2023-Corner100pct/job-8980940-continuation/index_review_20261112.html)均完整交付四点。11 项遮蔽侧首峰实测 MAPE **30.69% → 23.66%**，14 项到达时间 **13.79% → 12.08%** | **已人工入选。** 审阅对象为 5 mm 版四点 0–5 ms。A 首峰未匹配，四点峰值组 MAPE 留空，钢构与爆源近似继续列明。[前沿复核](../case_reviews/Gabriel2023-Corner100pct/first_front_timing_20261108/README.md) · [A04 双朝向](../case_reviews/A04/CURRENT_REVIEW.md) · [Denny 400 g](../case_reviews/Denny2022-Corner400g/CURRENT_REVIEW.md) |
| **S05 四臂十字路口** · [Johansson／MSB450 · A05](../case_reviews/A05/CURRENT_REVIEW.md) | 1∶5 四栋布局，试次 10／位置 IV、0.4 kg m/46。多个开口和街面、建筑面的传播路径 | 原表 B.2 全部 25 点，24 项有效实测。BA3C 必交时程，进入 25 项 AUTODYN 组 | [下游加密终态](../case_reviews/A05/followup/c_core60_20261109/ff12_propagation_20261109/result/index.html)实测全组 **29.969%**，论文数值全组 **32.06%**，事前固定六点实测 **20.40%**。60 mm 基线全组分别为 31.19% 和 33.46% | 25 点完整交付 0–50 ms，实测 12／24 项 APE ≤30%。负责人查看六点叠图后批准入选。墙面峰值对称性与时钟限制保留 |
| **S06 三组对照 T 形街口** · [Fouchier 2020](../case_reviews/Fouchier2020-Tjunction-RP80/README.md) | RP80、25 cm 街宽，沿进街轴遇终止墙后分向两侧，有限高墙允许越顶传播 | S4、S6、S8、S9，同一次试验的四个台面测点。A06 的 RP83 同场景，原 C4／C6／C8／C10 独立归档 | [墙顶加密终态 8991717](../case_reviews/Fouchier2020-Tjunction-RP80/admission_card_20261111_r2.html)四点完整覆盖 0–5.010 ms。实测 APE **26.85%／16.44%／29.86%／33.30%**，实测 MAPE **26.62%**，作者数值 **9.57%**。[横街加密 8981257](../case_reviews/Fouchier2020-Tjunction-RP80/transverse_x_grid_20261110/job-8981257-20261110_101837-qt8bil92/index.html)作为前版 | **墙顶加密终态已人工通过。** S9 实测 APE 仍超过 30%，保留原作者初场和早段物理健康限制。[最新批复](../case_reviews/Fouchier2020-Tjunction-RP80/human_decision_20261111.json) |
| **S07 有端墙的复杂街区** · [Brittle／Rose · EC1](../case_reviews/A07/followup/ec1_input_v1/README.md) | 1∶50 五栋混凝土建筑及两端墙，建筑群遮蔽和端墙反射；Tang／Smith–Rose 的同源实验统一归档 | 实测 G1、G3、G11、G21。四点壁面取样已配置；Mihali 数值近似仅有 G1、G21 | 固定实测峰值 206.71／65.78／75.00／81.94 kPa。[续算终态 8991098](../case_reviews/A07/admission_card_20261111_r2.html)四点完整覆盖 0–12.010 ms，实测 APE **28.58%／26.83%／34.70%／17.47%**。固定 8／8／8／12 ms 实测峰值 MAPE **26.90%**，OctVCE **8.67%** | **固定全窗终态已人工通过。** 等效气源、端墙、外域和时间零点待核。复跑定位早段最低绝压 **0.600 kPa**、最低温度 **75.25 K** 于源球外同一流体单元。[最新批复](../case_reviews/A07/human_decision_20261111.json) · [位置与压力连续性](../case_reviews/A07/followup/ec1_g1_path_grid_20261110/early_extrema_20261110/job-8987790/location_verification.json) |
| **S08 有限长单屏障墙** · [Beyer Test 4](../case_reviews/Beyer1986-Test4/CURRENT_REVIEW.md) | 无顶棚、8 lb 球形 C‑4，有限墙顶与墙端绕射，下游多高度侧向压力 | 表 5 原 18 点，S8-2 双高度共 19 条预测。固定地面 9 项、表高／图高各 17 项，S2-2 无参考 | [F2-1 流向对齐终态](../case_reviews/Beyer1986-Test4/job-8968724/index.html)完整交付 19 条 0–60 ms。三组实测峰值 MAPE **37.79%／36.58%／37.29%**，APE ≤30% 分别 2／9、5／17、5／17。固定三点 MAPE **28.38%**，2／3 项达标 | 暂缓。F2-1 同网格缩步后的 APE 为 **43.93%**，后续先核对墙端和原装置位置。S8-2 两高度分别报告。[时间步短窗](../case_reviews/Beyer1986-Test4/job-8973410/index.html) · [原文和历次对照](../case_reviews/Beyer1986-Test4/CURRENT_REVIEW.md) |
| **S09 带排气管的内爆腔室** · [Joachim／ERDC SL-99-5](../case_reviews/ERDC-SL99-5-0p11kg/CURRENT_REVIEW.md) | 0.11 kg C‑4、1.8 m 圆柱腔连 4 m 较窄排气管，腔内反射与受限排气 | AB-1、AB-2、AB-3、AB-5、AB-10、AB-11，三试次共 18 项，0–540 ms | 基线峰值 **117.99%**；时间步对照 **117.27%**；基线单项 APE 2.61%–850.49%。峰值冲量补评 **12.54%／12.50%**，原试验积分设置待核。[冲量逐点 APE](../case_reviews/ERDC-SL99-5-0p11kg/followup/peak_impulse_comparison_20261107/README.md) · [基线逐点审核](../case_reviews/ERDC-SL99-5-0p11kg/followup/c_cluster_scheduler_20261107/ch3-c-full-20261106t203434z/complete_review/index.html) | [4 mm 续算终态](../case_reviews/ERDC-SL99-5-0p11kg/job-8953242-continuation/index.html)已完整交付六点，18 项峰值 MAPE **121.03%**。6 项 APE ≤30%，其中 3 项 ≤15%。B07 改位置／开口的变体不借用原试验误差 |
| **S10 近地无障碍传播** · [Fouchier 2020 §6.1.4、图 6.7](../case_reviews/Fouchier2020-Ground-RP80/README.md) | RP80，台面反射、无侧墙。论文表 6.7 给出压缩半球源参数 | 台面半径 0.350／0.475／0.725 m，图 6.7 的峰值与首正相冲量 | [限幅重构终态](../case_reviews/Fouchier2020-Ground-RP80/job-8953576/index.html)三点峰值 MAPE 对实测 **3.40%**、对论文数值 **13.46%**。首正相冲量对实测 **21.11%**，图读范围 **16.79%–25.60%**。[同窗迎风基线](../case_reviews/Fouchier2020-Ground-RP80/live_job_8953576_terminal_baseline_20261108/index.html)暂算实测峰值 MAPE 38.77%。 | **已人工入选。** 限幅作业完整交付 0–3 ms。迎风基线在 2.914 ms 超时。图 6.8 面板与时钟待核，绝对到达时间暂不计分。原论文初场与外域仍有限制 |
| **S11 无岔口直街** · [Fouchier 2020 §6.2.2、图 6.14](../case_reviews/Fouchier2020-StraightStreet-RP80/README.md) | RP80、25 cm 直街，两侧平行壁反射与沿街导波，无岔口 | 图 6.14 台面距离 0.350／0.725／1.250 m，S5／S2／S3。已用原图核对首次评测识别规则 | [4.5 mm 加密终态](../case_reviews/Fouchier2020-StraightStreet-RP80/distal_y_grid_20261109/job-8976290-20261110_012357-a_7qfs5d/index.html)完整交付 0–5 ms，固定三点首峰实测 MAPE **20.11%**，论文数值 **14.92%**。[9 mm 限幅基线](../case_reviews/Fouchier2020-StraightStreet-RP80/job-8953778/index.html)分别为 **24.81%**、**20.17%** | 已人工入选。负责人认可相对时程；首个正压冲量 MAPE 57.87%，仍记未达标。S3 实测 APE **31.46% → 17.36%**。S5 的图读灵敏度跨 30%。早段低绝压在原版已定位于初始源区，加密版最低绝压约 0.691 kPa。原作者外域和起爆热力场待核 |
| **S12 无反射边界的球形自由场** · [Van Dorsselaer 2018](../case_reviews/VanDorsselaer2018-TNT1kg/README.md) | 1 kg TNT 完全球源，纯径向传播；与 S10 的地面反射边界不同 | 固定 13 个半径 0.25–5.50 m，OURANOS 12 项、LS-DYNA 13 项。[点位合同](../case_reviews/VanDorsselaer2018-TNT1kg/peak_comparison_20261107/reference_contract.json) | 论文数值峰值 **27.37%／28.78%**，已归档 25 项 APE；没有实测分组 | **负责人已批准入选。** 两组图读区间均跨越 30%，[时序复核](../case_reviews/VanDorsselaer2018-TNT1kg/native_c_20261107/health_timeline_20261108/README.md)确认近场两点绝对压力最低约 86、290 Pa，低温单元和成因仍待查。暂停新增求解，优先实测未覆盖场景 |
| **S13 间断街墙阵列** · [Fouchier 2020 §6.2.7](../case_reviews/Fouchier2020-Channeling-RP80/README.md) | RP80、四行四列木箱，箱间 50 mm 开口。相较 S11，增加开口侧向传播、阵列出口和同半径不同方位的交付 | 图 6.33 位置 1–6，对应 0.525／0.725／1.250／0.780／0.350／0.725 m，两个等距点独立保留 | 4 mm 基线、2 mm 近地版、165 mm 前缘版均完整交付固定三点 0–5 ms，实测峰值 MAPE **53.08%／53.17%／49.77%**，各 **0／3** 点达标。原图六点作者对实测 MAPE **17.62%**。[终态叠图和逐项 APE](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/job-9006589/index.html) | 暂缓提交。原六点 MAPE 留空，位置 4 坐标与位置 4／5／6 试次仍缺证据，近地版最低绝压约 0.779 kPa 的位置待核。[安装孔净空](../case_reviews/Fouchier2020-Channeling-RP80/port_clearance_20261109/README.md) · [原论文轴向对照](../case_reviews/Fouchier2020-Channeling-RP80/axial_reference_crosscheck_20261108/README.md) |

## 首版覆盖口径与派发

- PIPE99 是九档扫描前已建成的独立基线。保留它依据原表两次试验、三点可定位、完整原生输出和正常健康终态。500 g 的峰值 MAPE 更低，九档排序和逐点 APE 原样保留。S01 与 S02 使用同类工作流，增量来自管体几何和泄放边界的实际尺度变化，不能用装药变化解释全部差别。按**两种物理几何、一个端到端能力族**统计，并在正式划分时同源成组。[九档归档](../case_reviews/kristoffersen_400mm_series_20261107/README.md)
- 直角拐角的代表优先用 Gabriel 100%，依据是公开实测工作簿、独立的爆轰触发零点、原尺度四点映射和完整压力交付。Gajewski／Denny 的不同装置和砖源数据保留在各自原目录。
- A08 的 RECONASS 实体建筑外爆保留为未闭合线索，来源记载八个压力计，缺可评分的逐点压力和点位映射。A09 坡屋顶建筑已取得建筑 I／S2 的十点实测正相峰值反射超压，装药、爆距及逐点坐标待核，两篇文章的试次映射待核。两者均单列于首版 13 个场景之外。[A08 证据](../case_reviews/A08/followup/reconass_primary_evidence_20261107/README.md) · [A09 十点实测图与工况缺口](../case_reviews/A09/followup/andrae2019_building_I_s2_20261109/index.html)
- 原 30 个登记 ID 全部保留。A01、A10、B02、B03、B05、B06、B09、B10 的自建或教程变体无独立匹配参考，留作开发证据。B01、B04、B07、B08 对应 S12、S08、S09、S11 的能力线索，原始任务与文献代表工况分开维护。A08/A09 和补充变体均不占首版作业候选位。[原候选台账](../supplementary_simulations/20261105/all_case_simulation_queue.json)
- 下一批按条件成熟度从 S06／S10／S11／S13、S03、S07 的实测缺口准备。每个场景只生成一个提交版本，先锁材料、边界、测点、压力定义、时间零点、完整窗口和最低写入余量。S07 的论文数值恢复列为次优先。配额恢复且输入闭合后，由 `yhbatch` 申请 C 集群计算节点。[调度盘点与旧包处置](../supplementary_simulations/20261105/independent_scene_dispatch_20261107.json)
- 台面孔位复核支持 S06 四点、S11 三点和 S13 五点。S13 第 4 点的近似孔位比表列半径大约 19 mm，坐标仍留空。S10 已封装固定三点的单工况作业，提交前检查因共享组写入配额超限退出。原论文域尺寸和实测统计身份待核。[孔位对照](../case_reviews/Fouchier2020-Tjunction-RP80/evidence/hole-plan_gauge_readback.png) · [S10 作业计划](../case_reviews/Fouchier2020-Ground-RP80/c_cluster_v1/plan.json)
- 11 月 8 日北京时间 11:01，`/XYFS01` 项目组恢复约 100 GiB 软配额余量，三个已封包的独立场景均通过 `yhbatch` 提交。S10 通过原生预检并开始求解（8952323）。S06（8952318）因 S9 等距面的预检判定停止，S11（8952327）因 MPI 启动环境缺项退出。历史文件回收方案未执行。[调度台账](../supplementary_simulations/20261105/independent_scene_dispatch_20261107.json)
- [批量可视化审核页](../case_reviews/first_release_review_20261108.html) 本轮一次提交 S04、S05、S08、S09、S12 五份材料。本轮仅 S12 入选，S04、S05、S08、S09 保留待补。现有人工入选为 A03、PIPE99、S12。
- 负责人批准后续作业使用 XYFS02。新项目根已在 deimos 节点通过实际写入和本机回收哈希验证。S11 已在新根重提（8952736），S06（8953021）与 S04 7 mm 对照（8953046）同样在 XYFS02，S10（8952323）按原计划留在 XYFS01。[切换与作业执行记录](../supplementary_simulations/20261105/independent_scene_dispatch_20261107.json)
- S06、S10、S11 的回收入口从已核验哈希的提交包提取固定评分参考。三份现有包分别用合成调度执行记录和压力记录核验了完整但高误差、单点首次评测无法识别、漏采样和求解失败四条路径，并拒绝了被修改的包内参考。作业包和固定比较口径保留原版本。[回收验证与派发台账](../supplementary_simulations/20261105/independent_scene_dispatch_20261107.json)
- S08 在原文图 3–4 复核基础上，提交一次墙顶和近尾流 40／80 mm 局部加密（8953452）。C 集群 XYFS02 原生网格预检通过，求解中。事前固定墙后两倍墙高内的三个齐平地面测点作为补充重点，原 19 条交付与 9／17／17 评价组全部保留。[原图、固定重点与逐点 APE](../case_reviews/Beyer1986-Test4/followup/c_crest_grid_20261108/index.html)
- S06／S11 最近点的固定首峰窗在已归档压力前缀内取到右端最大值，其余点暂未识别。S10 基线已见峰值偏低，开展一次同网格、同时间控制的限幅重构对照（8953576），C 集群 XYFS02 上 8 个 MPI 进程求解。三个固定半径和实测、论文参考均保留。[S06 四点](../case_reviews/Fouchier2020-Tjunction-RP80/live_job_8953021_20261108/index.html) · [S11 三点](../case_reviews/Fouchier2020-StraightStreet-RP80/live_job_8952736_20261108/index.html) · [S10 重构](../case_reviews/Fouchier2020-Ground-RP80/reconstruction_20261108/index.html)
- S10 三个固定点已完成 0–3 ms，实测峰值 APE 为 2.12%／0.25%／7.83%，全组 MAPE 3.40%。S08 局部加密完整交付 19 条压力时程，重点三点 MAPE 47.41%，三个全组均无单项 APE ≤30%。同网格限幅对照 8954081 已在 XYFS02 进入原生求解。S06 限幅对照 8953823 保持四点、原网格、时间控制和 32 个 MPI 进程。[本轮批量图表](../case_reviews/first_release_review_20261108.html)
- S08 8954081 的同网格限幅对照已取得三个事前固定点的在途实测峰值，暂算 MAPE 27.10%，其中两点 APE ≤30%。S11 8953778 的 S5 按原首峰规则暂算实测 APE 27.53%，其余两点待出。S05 8954225 已在 XYFS02 启动同网格限幅对照，保持原 25 点和两组分母。[批量图表与原始证据](../case_reviews/first_release_review_20261108.html)

- S08 的 19 条 0–13.628 ms 在途快照覆盖三个固定实测组，暂算峰值 MAPE 为 37.69%／36.49%／37.16%。S05 的 FF01 在同网格同窗比较中，实测 APE 从 42.14% 降至 18.14%，其余重点点仍待。两项均保留完整交付要求。[批量审核入口与逐项材料](../case_reviews/first_release_review_20261108.html)

- S05 在 0–3.566 ms 的六个固定重点点复算中，限幅实测暂算 MAPE 22.93%，4 点 APE ≤30%，论文组 49.98%。25 条 0–50 ms 时程及两个完整参考组仍在途。[同网格逐点图表](../case_reviews/A05/followup/c_core_grid_20261108/live_job_8954225_late_20261108/index.html)

- S06 限幅对照 8953823 按原固定首峰规则识别 S4，实测暂算 APE 27.45%，论文 17.56%。S05 限幅 25 点已回收 0–6.871 ms 快照，六点实测暂算 MAPE 22.93%，全 24 项实测有 11 项窗内峰已回落，四项 APE ≤30%。两个限幅作业的完整交付均在途。[批量审核](../case_reviews/first_release_review_20261108.html)

- S07 论文数值补充检索单独续算。原中断作业的 G1／G21 暂算峰值 APE 18.61%／3.28%，双点 MAPE 10.95%。新作业 8955106 在 XYFS02 通过两点前五步接缝，保留原 0–8 ms 窗口和 64 个进程。实物 PE‑4 四点实验仍待匹配。[原生中断对照](../case_reviews/A07/followup/cityscape_models_20261107/job-8943106/index.html) · [接缝与条件](../case_reviews/A07/followup/cityscape_models_20261107/README.md)

- S11 限幅作业已按原规则取得 S5、S2 的首峰。实测暂算 APE 27.53%／15.45%。S2 的读图灵敏度区间 10.42%–19.94%，S3 和完整 5 ms 待回收。[三点快照与原文](../case_reviews/Fouchier2020-StraightStreet-RP80/live_job_8953778_middle_20261108/index.html)

- 16:11 盘点，S08 8954081 正常结束，19 条时程和三个固定组全部复算。S05 8954225 的 0–14.936 ms 快照覆盖全部 25 点，24 项实测同窗暂算 MAPE **33.07%**，25 项论文数值 **35.78%**，完整 50 ms 在途。[本轮批量审核](../case_reviews/first_release_review_20261108.html)

- 16:23 盘点，S04、S05、S06、S07、S11 均在 C 集群计算节点运行。S04 到 4.669／5 ms，S05 到 17.495／50 ms。S05 四个固定墙面点的已执行输入满足水平对称，实测 APE ≤30% 区间没有共同交集。若四点共用同一预测峰值，最多三点同时达标。原图显示实物混凝土箱体有闭合钢门，该细节在模型中简化，实际影响待核。[原文、达标区间和输入核验](../case_reviews/A05/followup/c_core_grid_20261108/wall_symmetry_20261108/index.html)

- S07 数值续算的两点原生记录已与原作业逐步核对至 5.550 ms。各配对 17,904 条，最大压力差 0.428 Pa，G21 重叠段峰时仍晚于论文。独立实物试验的四点匹配仍待核。[重叠段残差和证据](../case_reviews/A07/followup/cityscape_models_20261107/live_job_8955106_overlap_20261108/index.html)

- 17:00，S04 的 7 mm 作业正常结束并回收 0–5 ms 四点时程。17:03，S11 的 3.589 ms 快照已识别三个固定首峰，实测暂算 MAPE 24.81%。S06 的 1.963 ms 快照已识别 S4、S6，两点实测 APE 分别为 27.45%、17.07%。S05、S06、S07、S11 四项仍在 C 集群运行。[批量审核](../case_reviews/first_release_review_20261108.html)

- S11 的迎风与限幅作业已在同一原生时轴复核。两次算例的网格、时间控制和测点一致，算例文件仅 `system/fvSchemes` 变化。固定首峰识别由 0／3 变为 3／3，完整限幅 5 ms 在途。[原文、同网格叠图和 APE](../case_reviews/Fouchier2020-StraightStreet-RP80/reconstruction_20261108/index.html)

- S05 的 25 条限幅压力已回收至 26.812 ms，并与上一快照逐字节核对。峰值和峰时保持，固定实测／论文暂算 MAPE **33.07%／35.78%**。完整 50 ms 在途。[逐点核验](../case_reviews/A05/followup/c_core_grid_20261108/live_job_8954225_latewindow_20261108/index.html)

- 17:52，S07 数值续算正常结束。固定 G1／G21 的 0–8 ms 压力和 8 ms 原生场均核验通过，对 Mihali 的论文数值峰值 MAPE **10.95%**，APE **18.61%／3.29%**。G21 峰时偏晚。首版实物 EC1 的四点工况匹配仍待核，该两点补充检索单列。[终态原文和逐点比较](../case_reviews/A07/followup/cityscape_models_20261107/job-8955106-continuation/index.html)

- 18:00，S06 的第三个固定首峰 S8 已复算。实测暂算 APE **30.15%**，论文数值 **1.39%**。固定实测读值略超 30%，图读灵敏度范围为 25.49%–34.25%。S9 待识别。[三点首峰和原图](../case_reviews/Fouchier2020-Tjunction-RP80/live_job_8953823_third_closed_20261108/index.html)

- 18:06，S11 限幅作业正常结束并完整交付三个固定点 0–5 ms。实测首峰 MAPE **24.81%**，达到 30% 阈值，转人工审核。S05、S06 两项仍在 C 集群计算节点运行。[S11 终态与核验](../case_reviews/Fouchier2020-StraightStreet-RP80/job-8953778/index.html)
- S11 限幅全域绝压在 0.10190 ms 达最低 0.691 kPa，三个固定点此刻均为 100 kPa。固定首峰窗从 0.65846 ms 起，三个窗内全域最低绝压为 72.05／82.35／94.99 kPa。迎风基线也有早段低绝压，低值空间位置与对后续传播的影响待核。[两次运行的时间轴与原生记录](../case_reviews/Fouchier2020-StraightStreet-RP80/health_timeline_20261108/index.html)
- 18:59，S06 限幅 0–3.452 ms 前缀覆盖四个固定首峰窗。S9 取峰窗为 3.084–3.364 ms，峰值 1.463 kPa。较早三点的首峰值和峰时一致。四点实测暂算 MAPE 27.78%，完整时程仍在计算节点运行。[四点在途误差和压力曲线](../case_reviews/Fouchier2020-Tjunction-RP80/live_job_8953823_fourth_20261108/index.html)
- 19:11:48，S05 限幅作业正常结束并回收 25 条 0–50 ms 时程。两组全分母实测／论文峰值 MAPE 分别为 33.07%／35.78%，前缀核验通过。19:14 仅 S06 仍在 C 集群运行。[S05 终态与全部逐点 APE](../case_reviews/A05/followup/c_core_grid_20261108/result_limited/index.html)
- S13 图 5.4 可识别原作者的对称边与出口。按名义沿街节距缩放，图示出口约在 1.206 m，早于固定 P3 的 1.250 m；箱宽、缝宽与节距换算的尺度也不一致。计算域尺寸与 P4 仍待有量纲记录确认，六点绑定保留。[原图和尺度核验](../case_reviews/Fouchier2020-Channeling-RP80/domain_readback_20261108/README.md)
- 20:49:23，S06 限幅正常结束，四点各回收 47,746 条原生压力。终态逐字节匹配 3.452 ms 前缀，四个首峰与峰时不变。固定实测峰值达标场景增至 5 个。20:51 的队列无在途或排队作业。[S06 终态](../case_reviews/Fouchier2020-Tjunction-RP80/job-8953823/index.html) · [三档 S04 前沿核查](../case_reviews/Gabriel2023-Corner100pct/first_front_timing_20261108/README.md)
- 21:12:13，新增实测储备场景 Xiao M1／V3 的 XYFS02 作业 8958740 完成网格预检。横向柱缝透射、绕柱和越顶波会合有别于 S08 与 S13。已绑定同一试次四个侧向峰值，保留四个反射峰值及最低点高度冲突。网格质量通过，钢框和斜撑细节仍需核实。该作业无物理压力预测，当前首版进度分母保持 S01–S13。[原文、固定测点与预检报告](../case_reviews/Xiao2019-SteelPosts-M1V3/README.md)
- S04 已定位装药 x 向两个子段落入传播区分格，实际 6.27 mm。修正为 2.35 mm，保留原 7 mm 传播区目标、四点、窗口和全部分母。一次修正作业 8958868 已通过 `yhbatch` 在 XYFS02 获配计算节点。[装药分格图和固定比较](../case_reviews/Gabriel2023-Corner100pct/source_partition_20261108/README.md)
- S04 原生预检确认只改变网格字典。A 点压力回收到 0.5302 ms，固定首峰窗最大超压从 80.36 kPa 升至 113.60 kPa，窗末仍上升，A 的 APE 留空。作业继续输出四条完整时程。[窗口叠图与原始数据](../case_reviews/Gabriel2023-Corner100pct/source_partition_20261108/README.md)
- S04 修正作业四点共同前缀覆盖 1.0229 ms。B1 固定首峰由 48.83 升至 50.47 kPa，四次实测平均 APE 由 28.71% 降至 26.32%，APE ≤30% 由 2／4 增至 3／4。A 的诊断峰提前约 10 μs，仍晚于原首峰窗。B2、B3 和完整时程在途。[四点叠图和固定分母](../case_reviews/Gabriel2023-Corner100pct/source_partition_20261108/first_B1_gate_20261108/index.html)
- S04 修正作业四点共同前缀覆盖 1.5586 ms。B2 固定首峰由 26.11 升至 26.83 kPa，四次实测平均 APE 由 28.99% 降至 27.06%，APE ≤30% 由 2／4 增至 3／4。论文 Viper APE 由 31.28% 降至 29.41%。B3 的固定首峰窗和完整时程在途，遮蔽侧 11 项及全组 14 项实测峰值 MAPE 保持留空。[逐次 APE 与原生压力叠图](../case_reviews/Gabriel2023-Corner100pct/source_partition_20261108/first_B2_gate_20261108/index.html)
- 钢柱屏障 M1／V3 的正面梁照片图读约 0.11 m。作者有限元图在正交投影假设下支持背部底脚从框后向下游约伸出 1.07 m。原预检省略背部支撑，实物下梁及斜撑截面仍待核。该项继续作为实测储备，固定四点未变。[标定图和求解前缺口](../case_reviews/Xiao2019-SteelPosts-M1V3/README.md)
- 钢柱屏障图 5-15(a) 的实物背面确认双侧斜撑与底脚，并显示壁后测点安装板。若支撑与正面立柱横向齐平，拟定底脚伸出石笼背面约 0.33 m，最近测点 ps2 距其包络 0.84 m。实物翼缘和采样安装板尺寸仍待核。[实物背面与布置净距](../case_reviews/Xiao2019-SteelPosts-M1V3/README.md#后部支撑与测点安装)
- 钢柱屏障的同布置作者 LS-DYNA 四点峰值对 V3 实测 MAPE 为 **18.87%**，图读灵敏度 17.95%–19.80%。原文木板照片尺标支持名义厚度约 20 mm，作者 M1 图给出 pr1 高 0.63 m，保留原表的 1.00 m 冲突。该实测候选在 13 个场景之外，独立压力结果待出。[作者数值逐点图](../case_reviews/Xiao2019-SteelPosts-M1V3/evidence/figure6-31_peak_readback.png) · [木板尺标](../case_reviews/Xiao2019-SteelPosts-M1V3/evidence/figure5-4c_thickness_readback.png)
- 钢柱屏障的三个侧向测压板已按照片反算，候选统一取 300×240 mm。带开口的双侧支撑和独立测压板已导出为曲面。板厚、受压面和原生网格接触仍待核，四个侧向参考保持原绑定。[安装板原照、图读与网格输入](../case_reviews/Xiao2019-SteelPosts-M1V3/geometry_revision_20261109/README.md)
- 钢柱屏障修订网格作业 8961814 在 XYFS02 正常结束，原生 `checkMesh` 核实 4,821,755 个六面体。三个安装板的六个独立边界通过面数、面积和方向核验，实际仪器受压侧及独立峰值待核。[修订网格和六面证据](../case_reviews/Xiao2019-SteelPosts-M1V3/geometry_revision_20261109/README.md#c-集群原生网格预检)
- 钢柱屏障首个物理作业 **8961953** 已通过 `yhbatch` 分配 `cnode5379`，使用同一已验证网格。固定 0–20 ms 和四个实测峰值，ps2–ps4 两侧分别保留，pr1–pr4 作为诊断，共 11 条压力通道。[本次输入和归档](../case_reviews/Xiao2019-SteelPosts-M1V3/physical_20261109/README.md)
- S04 修正作业的四点共同前缀到 2.0588 ms，B3 固定首峰已识别，17.55 → 17.98 kPa，三次实测平均 APE 42.77% → 41.36%。固定遮蔽侧 11 项实测 MAPE **32.65% → 30.69%**，APE ≤30% 由 4／11 增至 6／11。固定 3 项 Viper MAPE **32.61% → 30.68%**。A 首峰仍缺，全组峰值 MAPE 留空，修正组完整 5 ms 仍在 C 集群运行。[四档同参考对照与逐项 APE](../case_reviews/Gabriel2023-Corner100pct/source_partition_20261108/first_B3_gate_20261108/index.html)
- 11 月 9 日 06:31，S05 下游加密作业 **8963364** 的 25 条压力回收到 **2.910 ms**。上游 FF01、FF02 加密前后实测 APE 分别约 **11.15%、34.72%**，两处下游目标点待峰。S13 **8962834** 的三点压力回收到 **1.012 ms**，首峰尚未识别。1.000033 ms 的 32 个分区已写出 p、U、T、rho。[S05 同窗曲线](../case_reviews/A05/followup/c_core60_20261109/ff12_propagation_20261109/prefix_20261109_063056/index.html) · [S13 压力与检查点](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/README.md)
- 06:36，S05 下游加密版 **3.348 ms** 快照覆盖事前固定六个上游峰值，两版实测暂算 MAPE 均为 **20.40%**，4／6 项 APE ≤30%。S04 **8963453** 续算到 **4.053 ms**，与原作业各探针配对 **4,455 步**，最大压力差 **0.014 Pa**。[S05 逐点误差](../case_reviews/A05/followup/c_core60_20261109/ff12_propagation_20261109/prefix_20261109_063424/index.html) · [S04 原生重叠段核验](../case_reviews/Gabriel2023-Corner100pct/source_partition_20261108/continuation_readiness_20261108/overlap-8963453-20261109_063546/verification.json)
- 07:21，S05 下游加密版压力覆盖 **0–9.108 ms**。首个目标 FF03 的实测 APE **37.05% → 24.82%**，论文数值 APE **40.83% → 29.33%**。固定实测已覆盖 18／24 项，FF12 和完整 50 ms 仍在途。共同早段两版最大步长约 **1.336 μs**，配置上限降至 2 μs 高于已观测的全部步长。[FF03 波形和逐点 APE](../case_reviews/A05/followup/c_core60_20261109/ff12_propagation_20261109/prefix_20261109_072131/index.html) · [时步与 Courant 数](../case_reviews/A05/followup/c_core60_20261109/ff12_propagation_20261109/prefix_20261109_064316/native_timestep_audit.png)
- 08:07，S05 下游加密版压力覆盖 **0–14.817 ms**，24 项实测均有回落峰，暂算全组 MAPE **31.19% → 29.969%**，APE ≤30% 由 10／24 增至 12／24。FF12 实测 APE **69.56% → 56.33%**，完整 50 ms 在途。S13 已识别 S3、S8 的固定首峰，实测 APE **47.23%／57.91%**，S9 待首峰。A2 首算两点已交付 0–5 ms，替代源卡已覆盖两处固定窗，两版均无合格匹配首峰。[S05 逐点与下游波形](../case_reviews/A05/followup/c_core60_20261109/ff12_propagation_20261109/prefix_20261109_080759/index.html) · [S13 三点](../case_reviews/Fouchier2020-Channeling-RP80/axial_diagnostic_20261109/prefix_20261109_080723_8962834/index.html) · [A2 首算终态](../case_reviews/Anthistle2016-QuarterCell-A2/job-8962584/index.html)
