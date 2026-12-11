# 第 3 章多层级爆炸与可压缩流算例评测集（v1.2.0 · 2026-12-03 对称公开规范定型版）

本目录维护面向第 3 章四类智能体执行框架横向对称对照（`原始 DSH`、`Claude Code CLI`、`OpenCode CLI` 与本章领域专业执行系统）与同基准单因素正交消融的 **48 题多层级爆炸与可压缩流目标状态评测集**（`chapter3-blast-multitier-benchmark-v1.2`）。

> **版本边界与隔离规则**：
> - 本目录内聚封装全部 48 道任务的物理条件、参考波形真值（`_task_specs.py` / `grading/`）与确定性评分公式（`scorer.py`），无任何外部旧目录依赖；
> - 对称公开所有受测框架共享的任务规范：① 控制机环境路径 `/opt/OpenFOAM/env.sh`；② `runtime/CLUSTER_GUIDE.md` 说明面向通用命令行框架的标准 C 集群 SSH 与批处理提交规范；③ `DELIVERY_SCHEMA.json` 统一公开 14 类标准故障枚举词表、对应标准证据键枚举表（`canonical_evidence_keys`）与 `<relative_dict_path>:<dot.key>` 路径规范；④ `conditions.json` 给出显式数值几何边界尺寸与锁定文件列表；
> - 已通过离线确定性自检（`verify_benchmark.py`：**48/48 正例与 213/213 对抗反例全部通过**）；`grading/`、`scorer.py`、`_task_specs.py`、`build_benchmark.py` 与 `verify_benchmark.py` 严格保留在 Windows 研究验证侧，严禁上传至 Linux 受测工作区。

## 1. 任务构成与预锁定评测子集

- **全量主基准（48 题）**：`L1 基础规范波系层（1D / 简化 2D）` 24 题、`L2 精细二维与准三维耦合层` 12 题、`L3 全三维真实试验对标层` 12 题；端到端建模求解、参数修改与提取、故障诊断修复各 16 题；覆盖 19 个独立来源家族（已暴露开发子集 21 题、未暴露保留子集 27 题）。
- **同基准严格正交消融子集（`ABLATION_18.json`，18 题）**：按 `3 层级 × 3 目标通道 × 2 题` 正交均衡抽取固定 18 题，供五组系统变体单因素因果消融共用。
- **开发定型小样本集（`PILOT_6.json`，6 题）**：严格限定于 `exposed_dev` 已暴露集合，覆盖三层级、三通道及超算多核并行路由，供正式批次前验证四套框架链路与第 2 章来源感知知识图谱只读协同净收益。

## 2. 派发、评分、汇总与自检命令

```powershell
python -B pack.py summary
python -B pack.py dispatch C3B-L1-D01 ./work-C3B-L1-D01
python -B grade_multi_harness_batch.py --sealed-dir <sealed_dir> --out-dir <out_dir> --variants raw_dsh claude_code opencode principia_v2
python -B verify_benchmark.py
```
