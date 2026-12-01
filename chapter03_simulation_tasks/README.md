# 第 3 章评测数据

更新：2026-11-23。以下均为开发材料，不能直接当作未暴露正式测试集；题包存在或历史READY不构成新批次启动授权。

| 开发材料 | 当前身份与入口 |
| --- | --- |
| 48题多层级爆炸与可压缩流评测集 | [题包、分母与两层确定性评分](blast_multitier_benchmark_20261125/README.md)；覆盖 L1 本地轻量 24 题、L2 跨尺度 12 题、L3 三维真实试验 12 题（正例 48/48、反例 197/197 自检通过；`grading/` 仅留研究侧，未启动付费模型批次） |
| 24题普通流体增量、6个任务族 | [题包与判定说明](expansion_20261121/README.md)；[已完成双系统评价](../../graduation-experiment-results/chapter3_end_to_end_evaluation/dsh/expansion_public_increment_20261121/RESULT.md)，原始DSH最终17/24、专业系统21/24，限于已暴露开发题 |
| PIPE-01独立条件 | [材料目录](pipe01_independent_20261122/)；对照限制见[当前证据范围](../../graduation-experiment-results/chapter3_end_to_end_evaluation/dsh/CURRENT_DEVELOPMENT.md) |
| 启动平板剪切流 | [事前题包](couette_start_20261122/README.md)保留发布时状态；后续v1.2真实双系统完整交付均0/1，见[实验结果](../../graduation-experiment-results/chapter3_end_to_end_evaluation/dsh/startup_couette_pair100_20261122/RESULT.md) |
| 18题早期开发批次 | 见下方组成表，保留原题号、来源与协议 |

各目录发布时的说明、校验与冻结文件保持原身份，后续运行成绩以上述实验入口为准。当前计算规则见[Linux部署入口](../../DSH_REMOTE_WORKSPACE.md)：轻量建网、检查和小规模分析可在独立Linux本地执行；重计算经yhbatch。旧题包中的执行位置仍属于原协议，新批次按规模确定并记录，不自动重跑旧实验。

[环形截面流量单位开发回归](annular_diagnostic_20261122/README.md)提供 C3X10、C3X12 两个已暴露公开包的派发、独立判定和专业工具离线复核入口。

[18 道开发题（公开发题）](development_batch_20261118/dispatch/README.md)是2026-11-18早期开发批次入口；[数据组成和来源家族](development_batch_20261118/README.md)、[评分设计](../../graduation-thesis-materials/graduation-research/benchmarks/chapter03.md)、[对应实验](../../graduation-experiment-results/chapter3_end_to_end_evaluation/dsh/development_batch18_20261118/README.md)。

上表之外的后续任务不计入以下18题组成表。

| 任务起点 | 本地读出或采集工程 | 节点求解 |
|---|---:|---:|
| A 教程修改 | 0 | 3 |
| B 公开研究背景修改 | 9 | 3 |
| C 给定需求，从零创建 | 1 | 2 |

本机现有算例均可用于开发；[9 个审核场景](benchmark/approved/README.md)是素材与来源，不等于 9 个正式测试，也不同于 18 道开发题。数据开发者与评分者维护原件，受测系统每次只领取单题公开包。正式测试集由负责人在外部另行保管，本机不查找、不导入，本轮未验证其独立性。论文按来源家族、初始资源、任务目标和是否执行完整求解分层报告。
