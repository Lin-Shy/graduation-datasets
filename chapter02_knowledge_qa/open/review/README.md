# 当前复核工作区

records.json：当前逐题人工审核及问题/参考答案绑定，真实状态保留。current_issues.json：当前仍适用的未决问题。selection.json：当前正式题位与配额。开放题source_pages/保留当前原文公式复核页面。客观题overlap.json登记当前来源事实重叠。新增人工校准、资料复核及结果可在此维护；生成和检索禁止读取本目录。

回答评审模型人工对照现包括两个分别统计的阶段：第一阶段60份校准见[calibration/README.md](calibration/README.md)，由领域专家独立逐项评分；第二阶段60份跨题验证见[validation_20261112/README.md](validation_20261112/README.md)，由与第一阶段不同的另一位领域专家独立评分。两阶段因研究目的与抽样批次不同分别统计。
