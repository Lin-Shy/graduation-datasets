# 实验曲线数字化操作与审核

本工具处理原文图像中的真实像素点。矢量路径提取与手工描点都属于 R3，不能写成 R1 原始仪器数据。正式发布图像前必须另核来源许可；未确认许可的图像仅存私有审核区。

## 离线工作台

直接打开 [digitization_workbench.html](../references/experiments/digitization_workbench.html)。界面不调用模型或网络。当前会话没有连接可用浏览器，因此交互界面仍需人工试用；坐标映射、导出、复核图和失败条件已有命令行测试。

1. 加载合法取得的图像，填写真实传感器与实验曲线身份。工作台计算原图 SHA256。
2. 用 Bounds 选择绘图区的两个对角。逐个选择横纵轴刻度位置并填物理数值。每轴至少两点，三点及以上用于残差检查。逐轴选择 linear/log10 及单位，保留非零起点。
3. 只在可见实验线上描点。图例遮挡、线条不可辨处画 exclusion，填写原因；在遮挡后增大 segment 编号。不得凭仿真曲线重构不可见峰值。
4. 保存 session JSON、calibration.json 与 picked_points.csv。峰值、到达及主要反射区由另一位操作者重新独立描点，保存第二份会话；复制原描点不算重复操作。
5. 在 source_metadata.json 中写论文题名/作者/年份/DOI、URL、页图、工况、压力与时间定义、原图分辨率、线宽/像素定位误差、提取方法及许可。保留不确定项为 pending，不擅自填定。

元数据最少例子（字段内容必须按原文填写，不能直接作为某篇文献的真实记录）：

```json
{
  "sensor_id": "原文测点编号",
  "curve_id": "原文试次/实验线身份",
  "source_figure": "原文页码/Figure/子图",
  "extraction_method": "manual_visible_pixel_picks",
  "line_width_px": 2,
  "localization_px": 1,
  "pressure_basis": {"status": "pending"},
  "time_basis": {"status": "pending"},
  "physical_match": {"status": "pending"},
  "redistribution_policy": "private_review_only_pending_license_review"
}
```

示例中的线宽和定位误差仅说明字段格式，实际必须测量。不得把示例数值用作某张图的不确定性依据。

```powershell
python tools/digitize_experiment.py extract --image private/figure.png --calibration private/calibration.json --points private/picked_points.csv --metadata private/source_metadata.json --output private/new-extraction
```

输出独立 SI CSV、原图叠加、重绘图、标定模型、提取误差包络与全部文件哈希。输出目录必须全新；原图哈希和标定绑定，身份混用、遮挡内点、越界点和重复时刻拒绝。文件保留 segment 编号，不跨遮挡计算冲量。

## 质量与评分

横纵轴的拟合残差使用像素单位记录。两点标定残差没有独立检验自由度，必须如此标注。像素误差包络为线宽一半、定位误差与锚点残差之和；对数轴在原数值域传播，给出包络，不能称为统计置信区间。

`high_confidence` 要求预先记录并有哈希的提取误差上限、误差在限内、两轴多锚点检验和独立重复描点。具备限内误差和重复描点但锚点不足时至多 `moderate_confidence`。缺少独立重复、限值或超限为 `low_confidence`；曲线身份不可辨则 `not_extractable`。矢量原路径可有单独明确的质量判据，仍需独立审核身份/坐标/工况；两次运行同一脚本不构成人工独立重复。

出版表标量优先于同工况的图上标量。提取峰与表格的差异只用于核查提取，不据此移动点或挑选误差更小的数据源。图像不能给出的仪器时间零点、基准压和传感器法向不能从仿真反推。

正式 R3 误差计算还要求实验定义、测点映射、时间基准、压力定义、图像哈希、单位、叠加图、误差限依据及具名人工审核全部成立。审核必须绑定 CSV 哈希；重描或改数后原审批失效。见 `evaluator/experimental_reference.py` 的 gate。当前新提取数据均为待审，不计正式实验比较覆盖。
