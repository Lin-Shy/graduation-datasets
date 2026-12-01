# 第二阶段跨题人工验证结果

另一位领域专家独立评分60份开放回答，覆盖50道题、164个必要点及30份条件题。两路裁判各有60条有效评分。双裁判均值 EAS_arith 的 MAE 为9.86、偏差（裁判−人工）为−7.19、Spearman ρ 为0.942、CCC 为0.915。

## 抽样与统计口径

从第一阶段校准未覆盖的50道题的8,550个正式回答任务中抽样，三模型各20份，S0/S1/M0/M1各15份。50道题均有样本，其中10道题各抽取两个配置的回答。抽样种子见[抽样清单](administration/selection_commitment.json)，两阶段题目 ID 无重叠，主题、知识组和来源可能相关。这是正式运行后的跨题验证，统计按题目 ID 聚类，两阶段分别报告。

`tools/compare.py` 根据人工标签与封存的裁判评分进行离线比较。分别报告两路评分与逐答均值，并区分裁判失败、人工 Unknown 和未评分。

## 来源与核验

- [人工评分 JSON](human_review/validation_completed_human_labels.json) · [人工评分原表](human_review/submitted_scores.txt) · [转录核验](human_review/transcription_audit.json) · [完成回执](human_review/completion.json)
- [120条裁判评分](administration/existing_judge_results.json) · [样本来源与哈希](administration/sample_mapping.json) · [全量评分核验](administration/EFFECTIVE_AUDIT_REPORT.md)
- [分析报告](comparison/c3bfc83a13ef/diagnostic_analysis_20261112/REPORT.md) · [逐题对照](comparison/c3bfc83a13ef/diagnostic_analysis_20261112/CASES.md) · [匿名评分材料](reviewer/index.html)
