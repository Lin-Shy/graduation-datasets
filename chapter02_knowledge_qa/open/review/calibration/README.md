# 第一阶段校准结果

领域专家独立逐项评分，覆盖60份回答和162个必要点。两路最终评审模型各60/60有效。EAS、K、F完整60项可比较，A为30项条件题。第35项（R-98886a357967，N56-03）的人工F=0.25，K=0/0/0/0、A不适用，算术EAS=12.5、几何EAS=0。第49项模型输出失败按冻结规则计零分，并纳入分母。

## 当前唯一入口

- [最新人工JSON](calibration/calibration_completed_human_labels.json)与[已填写页面](completed_review.html)。
- [人工完成记录](calibration/human_review_completion.json)、[标签校验](calibration/human_labels_validation.json)、[第35项复核依据](calibration/item35_review_revision_20261112.json)。
- [最终评分比较报告](final_comparison_20261112/REPORT.md)、[比较JSON](final_comparison_20261112/comparison.json)、[逐项结果](final_comparison_20261112/per_sample.json)。
- [当前任务来源映射](final_comparison_20261112/source_mapping.json)与[哈希清单](final_comparison_20261112/manifest.json)。

双模型评审均值 EAS MAE=5.88、偏差−0.08，Pearson 与 Spearman 均为0.968。

另一次[第二阶段60份跨题人工参考](../validation_20261112/README.md)已完成，由与第一阶段不同的另一位领域专家独立评分。两阶段因研究目的与抽样批次不同分别统计；第二阶段双均值MAE=9.86、偏差−7.19。两批问题ID不重叠，但共享领域来源，不构成外部未见测试集。

## 评分与复现

K为必要点等权平均，F为整答事实，A为条件适用性；非条件题A不参与分母。两路评审模型独立计算后取逐答均值，不择优。数据、回答、参考答案和规则不因文稿维护改变。

统计由制图脚本 `refresh_calibration_final.py` 读取人工标签及实验 `current/index.json` 下的最终有效回答与评分。
