# 评分协议与实现范围

## 2026年11月5日关键特征评价待冻结口径

负责人接受以峰值超压、到达时间等可核对关键特征作为参考，匹配完整时程为可选补充，不再作为所有题目的入选前置。对预先固定且匹配的测点分别报告各指标MAPE：≤30%合格，≤15%为较高精度档。不得按误差选点，不把不同指标混成一个MAPE。零/近零参考须预先定义适用下限和其他误差尺度及其通过限，不用epsilon代替分母。

误差与任务完成分别判定：必需点缺失、求解未完成或必需产物缺失，不能依剩余点MAPE判完整成功。材料、爆源、几何、工况/测点/压力定义/时间零点未匹配，以及已发现模型异常仍独立阻塞。人工判断仅为“场景目标认可，接受关键特征评价；尚未批准各题具体条件、参考匹配及参考基准资格”。

完整草案及30题审核包见[审核入口](../references/review/feature_mape_20261105/README.md)。当前为`pending_freeze`，尚未改动旧评分器、合同、参考基准或ready；以下各轮公式与实现说明保持历史身份，不因草案被静默替换。正式适配仍需冻结逐题比较集合、指标、算法/窗口、非零规则与聚合方式；历史到达MAE不冒充新到达MAPE。

## 第三轮：实验参考等级及独立误差

| 等级 | 文件血缘 | 允许的物理指标 |
|---|---|---|
| R0 | 任务匹配的 参考基准 数值参考 | Agent–参考基准 数值误差；科学验证状态独立记录 |
| R1 | 作者发布的原始实验记录 | 已确认定义、时间零点和测点的时序/标量误差 |
| R2 | 正式出版数值表 | 仅表中提供且定义可匹配的标量；不能生成时程 NRMSE |
| R3 | 真实实验图的标定及描点/矢量提取 | 经审核的可见区间时序或图中明确标量；提取误差与科学误差分开 |

`comparison_kind` 明确标为 `agent_vs_gold`、`gold_vs_experiment` 或 `agent_vs_experiment`。`python -m evaluator.experimental_reference` 提供不依赖任务 ready 或 Agent 结果的独立 参考基准–实验接口。没有 Agent 结果时不制造 Agent 分数；参考基准–实验不因 Agent 缺输出而丢失。

R3 正式 gate 要求来源图/标定/像素点/CSV 和叠加图哈希、具名审核且绑定 CSV 哈希、工况与测点匹配、压力及时间基准核实、事前提取误差限及实际误差限内。`pending`、低质量或遮挡跨越均返回 `not_evaluable`，不给零误差。重采样不能跨原图不可见段。图像字段不是仪器原始数据。

同一工况的同一标量按事先固定的 R1、R2、R3 来源优先顺序选择，R2 表格标量优先于 R3 图上峰值；同等级重复试次保留各自身份，未定义实验聚合方案前不自动平均。来源选择不依误差大小，跨物理工况不能使用此优先序替代匹配检查。

具体操作、质量判据和误差包络见 [数字化流程](digitization_workflow.md)；本轮实际提取见 [实验数据报告](experimental_data_digitization_report.md)。当前没有新数据获得人工批准，正式阈值仍以逐题审核为准。

## 原有完整评测规则

严格通过为 `ready AND C AND M AND E AND O AND P AND N`。资产不ready返回 `not_evaluable, strict_pass=null`；参考损坏返回 `invalid_reference`；参考基准有效时Agent缺输出或求解失败返回 `strict_pass=false`，不从分母剔除。

| 阶段 | 目前实现 | 尚需各题适配 |
|---|---|---|
| C | Linux foamDictionary解析执行记录；关键字按数值/字符串token比较和上下界；必需文件 | 复杂包含、动态代码须审核；不是通用语义证明 |
| M | 实际polyMesh文件、独立checkMesh进程、Mesh OK、指定几何配置断言 | STL拓扑/几何实体与动态网格测点包含性尚需专用检查 |
| E | 独立进程退出码、非root、超时、异常、日志End、最后日志物理时刻、实际时间目录 | 多段重启、并行重构需额外冻结协议 |
| O | 最终场、原生标量p/patchProbes时序、Probe头坐标、完整物理时间窗 | 一般patch面积积分表仍需适配；曲面采样须逐题验证 |
| P | ASCII/binary标量与矢量场有限值、冻结量纲、绝对p/rho/T等边界 | 复杂材料与开放边界通量守恒须逐题加入；不要求负超压为正 |
| N | 固定物理测点/参考时刻插值；完整窗口；参考基准比较 | 不按不同网格的cell索引直接比较，不拟合几何尺度 |

参考基准误差 `NMSE = sum((prediction-reference)^2) / sum(reference^2)`，无量纲；`NMSE_percent=100*NMSE`。零或近零能量按冻结的 `minimum_energy_pa2` 判定，必须采用提前定义的绝对RMSE回退策略及其阈值，否则拒绝；不加epsilon。不同任务的阈值、依据与版本写在私有 comparisons 中，不设统一10%。

实验压力历史 `NRMSE_percent = 100*sqrt(mean((prediction-reference)^2))/scale_pa`。scale从独立参考提前冻结，不能从Agent输出选取。`Peak APE=100*abs(pred_peak-ref_peak)/abs(ref_peak)`；正冲量同理。一个测点称APE，多个有效点平均称MAPE；参考值不高于仪器分辨率时not_applicable，记录有效点数/全部点数，不算零误差。禁止整条压力曲线普通MAPE。

到达时间采用固定阈值和上升沿线性内插，逐点保存绝对时间差；跨有效点均值为Arrival MAE，单位s。到达未检出、初始已经超过阈值均报错，不悄悄删点。正冲量 `I+ = integral(max(overpressure,0), t_start,t_end)`，分段线性精确处理零交点；模拟没覆盖完整冻结窗口直接缺失/失败。

读入压力时，原生 `p` 是 absolute_static 才减冻结baseline；gauge_static不再次减压。量纲必须为SI秒/帕，压力定义、condition_id、采样位置/方式、坐标系、传感器法向均一致。负超压允许存在。实测表/图若未完成定义、采样、单位和窗口核对不参与比较。

时间对齐只允许提前确定的触发offset以及在真实时间轴上线性重采样；不外推，不DTW，不事后优化最佳平移。逐测点对齐序列随JSON保存。参考基准自身与实验、Agent与实验并列输出；实验误差默认附加连续指标，未配置可信的实验门槛前不决定严格通过。

SSR分母为本次已提交且具备有效参考基准/契约的ready任务数；正式runner必须提交完整指定清单，不能通过省略失败任务改善SSR。Basic与Advanced分别算SSR；SSR_Balanced为二者均值，缺任一类别时null。各阶段边际通过率仍用全部可评估提交为分母。Dev/Test、docs_only和docs_and_readonly_tutorials协议分开汇总，不能混算。coverage_ready、gold_coverage和experimental_comparison_coverage描述资产，不能当作Agent成绩。

2026-10-22 实现核验补充：

- `foam_fields.py` 按头部 arch 或预先冻结的字节序/label/scalar宽度解析 binary，不按本机猜测；截断、NaN、量纲错误及注释伪造均有负控制。当前真实环境为 little-endian/label32/scalar64。未声称支持所有张量或压缩场。
- 压力历史 NRMSE 用固定参考时间轴插值；峰值误差读取候选原生采样窗口，避免窄峰被重采样漏掉。时间平移只能来自事先定义的触发偏移。
- `table_metrics.py` 只比较出版表实际提供的峰值、到达或冲量。定义/窗口不一致、缺值或近零分母返回 `not_evaluable`，不得作为零误差。表格不产生历史 NRMSE。Agent/实验与 参考基准/实验分别输出。
- 原生 patchProbes 坐标打印会舍入；A03 使用预先记录的 `1e-11 m` 序列化容差（12位有效数字），不是允许移动物理测点。保留原始头坐标，毫米级错误仍失败。
- `foam_mesh.py` 独立读取实际 points/faces/owner/neighbour，计算有向体积与质心；作者笛卡尔静态网格用预定质心集合签名检查真实几何。楔形/动态拓扑与复杂壁面面积统计尚需专门适配。
- `check_reference_physics.py` 记录实际装药体积。粗网格的 `sphereToCell` 体积可比名义球体少43.4%，这种结果即使求解完成也未通过科学验证。保守球体积分数初始化作为单独新版本保存，不覆盖原运行。
- A10 封闭域实际网格体积为0.448 m³；初始与各输出时刻总质量的最大相对偏差约7.3e-14（旧初始化版本）。这是质量诊断，不代表压力峰值已经收敛。开放域未积分边界通量，返回不可评价守恒。
- 人工审核必须是具名 `approved` 并有哈希证据；敏感性、重复性、自评分、负控制和隔离必须是具证据的 `passed`。`pending` 字典或字符串不能通过 ready gate。当前真实任务没有伪造人工签字。

正式阈值仍未冻结。当前源体积1%标记只用于提醒工程缺陷，不是事后设定的压力评分验收阈值。合成控制、真实组件控制、候选 参考基准 的工程通过及完整科学验收分别记录。

新增核验约束：所有当前两相C4案例都要求无量纲alpha/lambda场及严格[0,1]界限，B03分别检查RDX/TNT且两相须发生活化。约1e-23负值也会触发当前严格检查；没有用epsilon或事后容差使其通过。开放域未积分出入流，剩余相反应率不能称为全装药转化率。

A03新 `processed_si_v2` 用50位Decimal精度将全部原始压力通道Bar乘100000，保留触发电压、全部采样行及0..40ms记录时钟；不减经验基线、不平移。旧转换文件原样保留。当前只计算不依赖共同时间原点的“采样峰时差”描述统计，不冒称到达时间MAE或压力精度。

Joachim/Beyer出版表分别保留原始ms/MPa/kPa-ms和ft/psi/psi-ms数值及SI转换。Joachim的kPa-ms恰等于Pa-s；Beyer的total impulse不自动等同正相冲量。表中缺测保留缺测，未匹配的总压、测点、变体与窗口返回not_evaluable，不能生成实验零误差。

检查点续算仅供操作员参考构建。`restart_probes.py` 在预定保存检查点处拼接原时钟：原段保留至检查点，新段仅保留检查点后样本；保留原始两段及血缘，拒绝坐标错配、缺少检查点和伪造提前时间段。不对齐峰值或搜索平移。正式Agent评测的多段执行收据认证尚未整合，仍不能据此发布ready任务。

作者C4案例的P检查还直接积分实际初始网格的 `alpha.c4*rho.c4*cellVolume`，同时独立检查相密度、量纲及有限值，不能通过减半密度/加倍体积分数补偿错误参数。名义球体质量与实际总和的浮点预算为 `128*N*machine_epsilon*target_mass`，相密度预算为 `128*machine_epsilon*1601`；这是预先编码并经ASCII/binary负控制验证的计算舍入界限，不是压力误差阈值，也不用于容忍负相分数。

相同质量还必须满足源区空间支持：基于实际网格质心与冻结笛卡尔轴，完全位于球体外的单元不允许含装药，完全位于球体内的流体单元必须alpha=1。部分相交单元的分数仍需分辨率核查。真实A10负控制交换等体积单元中的装药分数，保留质量而移动至源区外，必须触发 `initial_phase_outside_source_sphere`；不能只根据字典声称的源位置判定通过。

A03/B07楔形诊断分别报告实际扇区质量、乘360/角度的有限体积等效质量和连续轴对称旋转质量。单角向平面楔形相对连续旋转体积的因子为 `sin(phi)/phi`（phi为弧度）；这能核对当前网格体积，不能代替复杂曲面或动态网格通用几何证明。A10保守初始化版本的封闭质量偏差约1.55e-13；相同装药量粗/细网格P1峰值仍相差65.89%，空间收敛尚未通过。新增更细网格和时间步检查保持原3ms窗口，诊断结果不能自动冻结正式阈值。

<!-- ROUND4 UPDATE -->
## 第四轮适配（2026-10-23）

C/M/E/O/P/N继续分别为configuration/mesh/execution/output/physical/gold_numeric。`phase_closure.py`独立核查同快照多相之和；不裁剪alpha、不提供默认接受epsilon。正式P使用时必须显式给出maximum_absolute_residual与rationale；当前B03不自动放宽或冻结。

`restart_lineage.py`只认证操作员参考基准构建的原始输入、保留初场、检查点与原压力前缀，不能作为正式Agent多段执行认证。`scientific_readiness.py`核查十项客观证据及SHA256，scientific_review_ready不包含人工审批、不意味着gold_validated或ready。

视觉确认侧记与完整R3科学准入分开，visual_review_user_confirmed不能满足approved科学review确定性准入校验。三种comparison及原生峰/显示重采样、固定时间窗、R2标量优先等规则保持。

<!-- ROUND5 UPDATE -->
## 第五轮准入与诊断边界（2026-10-25）

`experimental_reference.compare_reference`对R1/R2的正式参考基准/实验、Agent/实验比较新增独立适用性核验：物理工况、传感器映射、压力定义、时钟定义各须有verified说明及哈希绑定文件，同时绑定condition_id和sensor_id。相同身份字符串不能代替物理证据；非零触发offset须有独立依据，禁止拟合平移。低层算术函数不构成正式实验准入。

R2返回逐指标`formal_metric_eligibility`；若出版表只支持峰值而不支持到达，可分别记录支持情况，不能生成曲线NRMSE或将整组缺项叫作全部可评估。实际30题尚无新增完整物理匹配资产，不因代码正控制通过而产生实验资格。

scientific_review_ready与human_scientific_approval分开：前者仅为十项客观材料和绑定有效，不包含研究者批准；后者pending时不自动阻止材料就绪，但就绪也不等于科学接受、契约冻结或正式ready。实际数值/物理问题和缺证据必须明列。

开放域质量诊断使用原生质量与有符号流出通量，对左端、右端和梯形积分分别保留；不加epsilon、不填缺失端点，不以三种积分的差异冒充RK阶段严格误差界。反应源、温度/内能限制修正尚未重建时不声称精确能量守恒。数值对照不改变已冻结物理输入或接受限。

操作员多次续算认证递归核验原始输入、每级检查点、祖先压力前缀及当前原生段；禁止循环/缺失祖先/前缀篡改。它仍不是正式Agent多段执行协议。Dev/Test交叉审计同时检查source_family_id与construction_family_id，论文族名不能隐藏共享数值构造器。

