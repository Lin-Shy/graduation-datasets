# 第二阶段人工评分与核验

以 submitted_scores.txt 中专家完整评分表为唯一人工输入。validation_completed_human_labels.json 可通过 reviewer/index.html 的“载入已导出草稿”恢复。60条记录、164个必要点、30个条件题A、30个N/A，无漏填及Unknown。

K/F/A采用专家原表数值；K均值与EAS按精确原值计算。第3、22、24、31、40、47、55份EAS为派生列算术修正；第14、57份Sample笔误按题号及位置规范。逐项原值及修正见 transcription_audit.json。import_revised.py 保留导出逻辑。

第二阶段由与第一阶段不同的另一位领域专家对照完整原始语料与逐题回答独立评分。两阶段因研究目的与抽样批次不同分别统计。reviewed_utc 是转录时间，没有假造逐题评分时间。

[完整分析报告](../comparison/c3bfc83a13ef/diagnostic_analysis_20261112/REPORT.html) · [逐例原文对照](../comparison/c3bfc83a13ef/diagnostic_analysis_20261112/CASES.html)
