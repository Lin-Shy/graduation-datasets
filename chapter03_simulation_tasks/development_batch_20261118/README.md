# 第 3 章批量开发集

[批量发题](dispatch/README.md) · [独立评分](grading/README.md) · [九案逐项去向](grading/SCENES.md) · [候选与旧开发暴露](../development_20261118/INVENTORY.md)

共 18 题：A 3、B 12、C 3。B 中 3 题为 CFD 工程修改，9 题为获批时程驱动的读出工程修改。C 中覆盖声学、激波管与采集工程各一题。三个既有发放包逐字节复用。只向系统交付单题公开包。

题包制作时已复核 18 对公开与评分材料。9 个读出母工程的 2,313 行原始输出仅用于工程复算。任务实际运行结果见[实验状态](../../../graduation-experiment-results/chapter3_end_to_end_evaluation/dsh/development_batch18_20261118/STATUS.md)。同一 A/B/C 起点另按本地读出或节点求解分层；端到端、审核、诊断各按自身目标状态判定。没有独立实测时不评预测精度。

**来源统计**　九案按研究来源合并为六族，另有 Lai、Kahali、Tang 三个公开研究来源，共九个具名研究家族。单相与多相教程同属一个 blastFoam 上游发布库。不可将这一个软件来源与九个研究家族相加作独立试验数。按题的主来源及额外共源关系见下表。

| 主来源 | 题号 |
|---|---|
| tabulated-gas | CH3-DEV-A01, CH3-DEV-A02 |
| lai-2018 | CH3-DEV-A03, CH3-DEV-B01, CH3-DEV-B02 |
| sod-tang-2008 | CH3-DEV-B03, CH3-DEV-C02 |
| kristoffersen-2024 | CH3-DEV-B11, CH3-DEV-B12, CH3-DEV-C03 |
| gabriel-2023 | CH3-DEV-B14 |
| johansson-msb450 | CH3-DEV-B15 |
| fouchier-2020 | CH3-DEV-B16, CH3-DEV-B20, CH3-DEV-B21 |
| brittle-rose | CH3-DEV-B17 |
| van-dorsselaer-2018 | CH3-DEV-B22 |
| kahali-2020 | CH3-DEV-C01 |

B03 同时使用 A01/A02 的工程和 C02 的研究条件；A03 与 B01/B02 使用同一多相工程。S01/S02 同族；S06/S10/S11 同族。C03 与 B11 共享同一条 S01 派生激励。读出母程序在九案中共享，不能把九题作为九种独立算法。所有本机素材均准开发，模型逐题读取未知；S10/S12 已有试点准备暴露。
