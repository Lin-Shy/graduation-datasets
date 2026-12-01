# 自由场爆炸端到端开发样题

更新日期：2026-11-02。样题编号：C3-DEV-FF-001，版本0.1.0-development，派生自原B01-2。

本样题检验Agent能否根据明确需求完成案例构建、求解、后处理与可复现交付。任务与输入资料已整理，现有参考结果通过工程完整性复核，但不能用于结果精度合格判定；现已执行DSH并启动新求解，因原始日志出现非正温度而停止；没有修改求解器。

## 使用入口

- Agent只接收[任务需求](public/request.md)、[交付要求](public/deliverables.md)及`public/`内的条件和模型资料。
- 操作员使用[验收标准](private/acceptance.md)、[参考可用性报告](private/reference_report.md)及[机器核查结果](private/reference_audit.json)。不得将整个benchmark或本目录根目录挂载给Agent。
- [输入血缘](private/input_provenance.json)保存公开固定材料与数值配置的来源和哈希。[状态](private/status.json)区分文档准备、参考资格和真实执行。

只向独立工作目录复制`public/`内容，并创建空`case/`。四份固定材料/数值配置是明确提供的任务资源；不提供完整参考案例、初始化后的场、求解结果或指标答案。普通工具使用文档可以查阅，私有参考不可读。

## 参考检查结论

离线复核116个带哈希证据文件，全部匹配；原生三测点各522条数据，覆盖0至0.5ms，导出压力逐值一致；实际网格上的初始装药质量检查通过。

B01-2保存的温度场没有非正值，但未记录本题全部早期/RK阶段。它使用的Kurganov/Riemann路径已在另一任务B02-1上显示会影响压力；不能将B02-1的误差百分比直接归给本题。当前判定为`engineering_only_accuracy_blocked`。

现有结果可以用于验证数据读取、后处理和工作流接通，不能作科学参考基准或正式成功率依据。按用户边界停止在报告阶段，不开展模型修订、求解器修复或对照求解扩展。

## 开发身份

原B01-2和其历史Test身份保持不变。本样题作为新的开发资产，原来源族`author-c4-cartesian-20261022`已实际暴露给开发Agent；后续正式划分须重新按来源/构造族安排，不能沿用旧Test未见声明。

2026-11-02已接入DSH并使用第3章独立XCM凭据尝试运行。SSH恢复后已生成64,000单元算例并实际求解，日志25次min(T)=0，首次约4.37e-08秒，按约定停止并保留证据；另有DSH工具通道中断及内存上限未落实。求解与交付未通过，没有精度评分或求解器修复。接入失败、人工停止及完整调用开销见[开发运行报告](../../../../../graduation-experiment-results/chapter3_end_to_end_evaluation/development_samples/b01_2_dsh/README.md)。

## 复核命令

从benchmark目录执行：

```powershell
python development_samples/b01_2_e2e_20261102/tools/check_reference.py
```

命令只读取既有原始证据并更新本样题私有校验反馈。退出0表示离线完整性检查通过，不表示参考精度合格。原30题manifest、合同、参考基准与历史运行文件不改。
