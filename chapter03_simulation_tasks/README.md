# 第 3 章评测数据

更新：2026-12-11。以下均为开发材料，不能直接当作未暴露正式测试集；题包存在或历史READY不构成新批次启动授权。

| 开发材料 | 当前身份与入口 |
| --- | --- |
| 48题多层级爆炸与可压缩流评测集（v1.2 对称规范定型版） | [题包、分母与多框架确定性评分](blast_multitier_benchmark_v1_2/README.md)；覆盖 L1 基础波系 24 题、L2 跨尺度耦合 12 题、L3 全三维真实试验 12 题，含 `ABLATION_18.json` 与 `PILOT_6.json`（正例 48/48、反例 213/213 自检通过；已完成 v2.1 [四框架 192 项全量隔离独立评测](../../graduation-experiment-results/chapter3_end_to_end_evaluation/multitier_48_v2_1_quad_harness_20261209/README.md)与[五变体 90 项正交消融](../../graduation-experiment-results/chapter3_end_to_end_evaluation/ablation_18_v2_1_20261209/README.md)，2026-12-03 首版档案并列留存备查） |
| 24题普通流体增量、6个任务族 | [题包与判定说明](expansion_20261121/README.md)；[已完成双系统评价](../../graduation-experiment-results/chapter3_end_to_end_evaluation/dsh/expansion_public_increment_20261121/RESULT.md)，原始DSH最终17/24、专业系统21/24（论文第3.5.2节表3.16、图3.11） |
| PIPE-01独立条件 | [材料目录](pipe01_independent_20261122/)；稳态层流直圆管独立从零建模验证（论文第3.5.2节表3.16） |
| 启动平板剪切流与工具缺口复测 | [启动平板剪切流](couette_start_20261122/README.md)（论文表3.17）、[环形截面流量回归](annular_diagnostic_20261122/README.md)与[审核诊断复测](diagnostic_20261122/README.md)（论文第3.5.2节只读工具缺口复测） |

当前计算规则见[Linux部署入口](../../DSH_REMOTE_WORKSPACE.md)：轻量建网、检查和小规模分析可在独立Linux本地执行；重计算经yhbatch。

[审定爆炸基准母场景库](benchmark/approved/README.md)为 24 个典型爆炸物理场景素材与来源。数据开发者与评分者维护原件，受测系统每次只领取单题公开包。论文按来源家族、初始资源、任务目标和是否执行完整求解分层报告。
