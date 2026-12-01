# 第2章正式题集

正式协议 `95a4872aacdd` 已完成51,300项任务全量评价。[正式结果](../../graduation-experiment-results/chapter2_retrieval/current/README.md)

客观题200道与开放问答100道为同等级的两个部分，全量参加评价，不另设开发集或测试留出集。客观题fill60/short60/single50/judge30，开放S0/S1/M0/M1各25；开放覆盖69主题、24知识组、42来源文件与8组成对条件题。

论文与实验先介绍objective/，再介绍open/。公开输入在各自model/questions.json；评分标注在scoring/annotations.json，当前完整维护输入为scoring/authoring/items.json。开放证据在open/scoring/evidence.json。工具只从当前维护输入及原始语料重建，不依赖旧题集或实验结果。

`python tools/rebuild.py`离线检查；`python tools/rebuild.py --write`按当前维护输入重建派生文件。逐题有效内容等价基准在实验release/validation/current_dataset_equivalence.json，当前binding为`d683a5b65a536797fc468a85d6aa7420625ba9e01c2b99e35aaf8450d87c48f6`。

逐题审核状态见各题类的 `review/records.json`，题位见 `review/selection.json`，仍适用的疑点见 `review/current_issues.json`。客观200题的参考答案审核见[确认记录](objective/review/reference_answer_confirmation.json)。开放题评审模型的[第一阶段校准](open/review/calibration/README.md)与[第二阶段跨题验证](open/review/validation_20261112/README.md)各有60份人工评分，由不同领域专家独立评分，统计分别报告。

参考答案、authoring、review 和人工记录仅限评分或维护侧。
