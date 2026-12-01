# 合成测试边界

`tests/helpers.py` 在 pytest 临时目录动态生成标记为 SYNTHETIC 的解析控制。
这些日志、数值和参考仅用于正负单元测试，不是 blastFoam 仿真、实验数据或可发布 参考基准。
它们不保存在 `references/gold/` 的正式任务目录，不参与 ready 计数或 Agent 成绩。
