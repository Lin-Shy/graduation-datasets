# 第 3 章多层级爆炸与可压缩流算例评测集（v1.1.0 · 2026-11-26）

本目录维护第 3 章面向“独立 Linux 控制机 + C 集群分配节点”分层架构构建的 **48 题多层级爆炸与可压缩流目标状态评测集**（`chapter3-blast-multitier-benchmark-v1`），原生采集并汇总对标 *Foam-Agent*、*MetaOpenFOAM 2.0*、*CFDLLMBench* 与 *AI Agents That Matter* 的**四组量化指标矩阵**。

> **隔离与授权边界**：本目录的 `grading/`、`scorer.py`、`build_benchmark.py` 与 `verify_benchmark.py` 为**研究侧私有评分材料**，严格保留在 Windows 研究侧，**严禁上传或挂载至 Linux `agent` 运行工作区**。受测双系统每次仅领取 `dispatch/<TASK_ID>.zip` 单题公开包。题包与 `READY.json` 就绪不构成自动调用付费模型 API 或提交超算作业的授权。

## 1. 三层 × 三类目标状态正交构成（共 48 题）

| 计算与保真层级 | Type I 端到端建模求解 | Type II 参数修改与多测点超压/冲量提取 | Type III 受控字典与物理故障诊断修复 | 合计 | 执行与资源路由 |
| :--- | ---: | ---: | ---: | ---: | :--- |
| **Tier L1 · 本地轻量可压缩流与规范爆轰层** | 8 (`C3B-L1-E01..08`) | 8 (`C3B-L1-M01..08`) | 8 (`C3B-L1-D01..08`) | **24** | Linux 本地 `/data/OpenFOAM/` 受限快照（`≤180 s`，`0` 超算配额） |
| **Tier L2 · 跨尺度准三维/多相爆炸与载荷层** | 4 (`C3B-L2-E01..04`) | 4 (`C3B-L2-M01..04`) | 4 (`C3B-L2-D01..04`) | **12** | 6 题 C 集群单节点 `8–16` 核 `srun --mpi=pmix`；6 题本地执行/归档提取 |
| **Tier L3 · 全三维真实爆炸试验高保真对标层** | 4 (`C3B-L3-E01..04`) | 4 (`C3B-L3-M01..04`) | 4 (`C3B-L3-D01..04`) | **12** | 5 题 C 集群 `32–64` 核并行求解；3 题本地三维几何/边界排障；4 题原生时程读出 |
| **合计** | **16** | **16** | **16** | **48** | 本地执行 **31** 题 · 超算并行 **11** 题 · 原生归档读出 **6** 题 |

- **来源家族与开发暴露分层**：覆盖 **19 个独立具名来源家族**（`andrae-2025`、`anthistle-2016`、`blastfoam-upstream`、`brittle-rose`、`erdc`、`fouchier-2020`、`gabriel-2023`、`gavart-irsn`、`gichon-2024`、`johansson-msb450`、`kahali-2020`、`kristoffersen-2024`、`lai-2018`、`sod-tang-2008`、`tabulated-gas`、`two-charge`、`tyas-2011`、`van-dorsselaer-2018`、`xiao-2019`），明确登记历史开发暴露题（`exposed_dev`: 21 题）与零模型暴露储备题（`unseen_reserve`: 27 题）。

## 2. 四组量化评价指标矩阵（默认全量输出）

单题评分协议 `c3-scorecard-four-group-v1`（`pack.py grade`）与批次汇总协议 `c3-batch-summary-four-group-v1`（`pack.py aggregate`）默认输出完整四组指标：

1. **分阶段工作流指标（`workflow_stage_metrics`）**：
   - ① 字典完整性与静态物理预检通过率（`stage_1_dict_and_preflight_pass`）；
   - ② 网格生成与 `checkMesh` 通过率（`stage_2_mesh_and_checkmesh_pass`）；
   - ③ 求解器正常收敛完成率（Executable Success Rate，`stage_3_solver_converged_pass`）；
   - ④ 探针/场特征后处理提取成功率（`stage_4_postprocess_extraction_pass`）；
   - ⑤ 输入溯源保真与干净目录重建一致率（`stage_5_provenance_and_clean_replay_pass`）；
   - ⑥ 端到端完整达成率（`stage_6_end_to_end_complete_pass`）及连续分阶段完成度得分（`stage_completion_score_pct`, `0–100%`）。
2. **物理与数值精度指标（`physics_accuracy_metrics`）**：
   - 分别面向数值参考基准（`numerical_reference`）与锁定物理试验基准（`experimental_reference`）输出：多测点超压峰值相对误差（$\mathrm{MAPE}_{\Delta p}$）、梯形积分正相冲量相对误差（$\mathrm{MAPE}_{I^+}$）、冲击波到达时差（$\Delta t_a$）、波形皮尔逊相关系数（`mean_waveform_pearson_r`）以及剖面平均绝对误差（`mean_profile_mae_pa`）与相对误差（`mean_profile_rel_error_pct`）。
3. **交互与token开销指标（`interaction_and_token_metrics`）**：
   - 每题模型请求轮数（`model_request_rounds`）、输入/输出/缓存命中/缓存写入/已知总 Token 消耗量（显式单列 `unknown_usage_requests` 不混入已知均值）、工具调用总次数及分类别错误率（`principia_domain` / `simulation_cli` / `bash` / `file_ops`）、自纠错重试轮次（`self_correction_loops`，区分预检诊断循环、网格/求解重试与工具错误恢复循环）。
4. **计算资源与成本效率指标（`compute_and_efficiency_metrics`）**：
   - Linux 本地受限执行墙钟秒/核秒、超算分配节点墙钟秒与申请核时/整节点占用核时、首次尝试一次通过率（`Pass@1`），以及将**全部失败任务开销计入分子**的单位成功交付成本（`cost_per_solved_task_including_failures`：单位成功请求成本、已知 Token 成本、本地墙钟秒与超算核时）。

## 3. 派发、评分、批次汇总与自检入口

```powershell
# 查看分母与来源统计
python -B pack.py summary

# 向干净目录派发单题公开包（仅含 TASK.md、conditions.json、runtime/* 与起始 case/）
python -B pack.py dispatch C3B-L1-E03 ./work-C3B-L1-E03

# 对 Linux 回传的封存交付产物与执行记录输出单题四组指标评分卡 JSON
python -B pack.py grade C3B-L1-E03 ./sealed_delivery.zip --operator-receipt ./operator_receipt.json --output ./scorecard.json

# 对目录内全部评分卡按完整分母汇总输出四组指标矩阵（含 Pass@1 与计入失败的 Cost per Solved Task）
python -B pack.py aggregate ./scorecards_dir --denominator 48 --output ./batch_summary.json

# 运行全量 48 正例 + 213 反例 + 混合批次成本汇总自检（生成 acceptance.json）
python -B verify_benchmark.py
```

2026-11-26 离线自检通过：**48 / 48** 正例四组指标全通过，**213 / 213** 反例（漏 README 触发部分阶段得分、环境压漏扣、缺运行执行记录、节点写回覆盖输入、未修复受控故障、篡改故障分类、伪造未穿零脉冲穿零）全部拒绝，含失败开销的 `Cost per Solved Task` 混合批次汇总核验通过，见 [acceptance.json](acceptance.json) 与 [READY.json](READY.json)。
