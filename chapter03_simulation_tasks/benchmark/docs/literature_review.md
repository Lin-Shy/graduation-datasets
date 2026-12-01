# 原始研究与开源实现核对（2026-10-21）

先查共享文献库 INDEX/catalog/notes/texts，使用已有 [CFDLLMBench原始PDF](../../../../graduation-thesis-materials/graduation-literature/papers/cfdllmbench.pdf) 与按页全文，不重复下载。其2025 v1 SHA256为 `494f2bb5e8a6ee2e367857c294f6f521e5a63cde5b2e6eb310a6fc54894a0cc8`。这不是2026出版版本；[OpenReview](https://openreview.net/forum?id=kTcH1MnkjY)本次返回挑战页面，未据此宣称精读新版。

直接核对 [NLR-Theseus/cfdllmbench](https://github.com/NLR-Theseus/cfdllmbench) 的 `40807ed0c3539561f4f06e513329998b85b5bade`，下载了 README、两份任务JSON、执行/数值/汇总脚本，只阅读不执行。上游已标识V2，须和旧论文区分。来源文件及SHA256见 registry。

| 维度 | 原文或开源实现证据 | 本工程采用与边界 |
|---|---|---|
| 任务 | v1 PDF第4页/附录A.3第19–20页：Basic由教程变体形成；Advanced面向新任务；当前JSON实际计数110/16 | 20个完整案例修改 + 10个空白创建；爆炸主题独立构造 |
| 输入 | Basic围绕教程/初始案例与变更需求；Advanced说明目标几何/物理配置；当前JSON含参考资源 | 不把上游任务JSON内参考答案直接送Agent；只导出公开request/materials |
| 数值参考 | v1 §3.3（PDF第6页）：OpenFOAM参考实现的指定最终时刻场；仓库nmse_report.py读取GT_Files和U/p/rho/T | 保存固定时空测点、物理量与窗口；每题需独立参考基准 |
| 执行 | Mexec检查实际执行；Success Rate结合执行与完整数值档位 | 增加C/M/E/O/P/N分层，进程、物理时间、场和探针交叉核查 |
| 数值公式 | §3.2/3.3：平方误差和/参考平方和 | 明确无量纲NMSE与百分比，近零参考采用冻结绝对误差回退策略 |
| 阈值 | 论文使用≤10%、10–30%、>30%的档位；当前score_calculation.py使用 `<0.1` / `<0.3`，边界和论文措辞有差异 | 不继承档位，每题基于数值敏感性和不确定性冻结阈值 |
| 文本相似度 | v1 §3.3描述结构/文件ROUGE；当前汇总脚本列CodeBLEU/TreeScore | 不将文本/目录相似度作为严格物理成功门槛；保留版本差异 |
| 网格/时间 | 当前nmse_report.py可按包围盒平移缩放网格，并选择最接近参考末时刻；跨网格插值另有分支 | 不允许以拟合空间尺度掩盖错误几何，必须同物理位置和完整时间窗 |
| Dev/Test | Basic/Advanced是难度/任务类别；所核对论文和仓库未明确发现独立Dev/Test清单 | 不将两类别误读成开发/测试；本工程按母案例和来源族单独划分 |

FoamBench脚本有可借鉴的独立数值/执行分离思路，但其路径假设、自动几何缩放、9999错误哨兵及阈值不适合直接拷贝为本Benchmark。现有 DSH旧适配器依赖内部产物与agent执行协议，且含非爆炸smoke案例，本次仅阅读其接口，不迁入新任务。独立日志异常分类可在安装 principia_core 时复用，未安装时使用保守的本地错误识别；没有加载任何第2章知识图。

| 项目 | Dev/Test核对结论 | 原始证据 |
|---|---|---|
| THUDM/AgentBench | **明确存在**。官方README原版介绍明确每环境数据提供Dev和Test；当前FC入口与旧v0.2介绍须区分 | [官方仓库](https://github.com/THUDM/AgentBench)，固定 `d1e4a10db08c87075c78972e48ecc182be03e2d5` README；归档文本第127行 |
| FoamBench | **所查材料未明确发现独立Dev/Test**，不能由Basic/Advanced推定 | 上述论文与固定commit数据目录 |
| Foam-Agent | **本次所查官方README未明确发现Dev/Test**；引用FoamBench评价不能自动证明另有留出协议 | [官方仓库](https://github.com/csml-rpi/Foam-Agent)，README已归档；GitHub API获取当前commit受速率限制，故不虚填固定版本 |

开发集可用于提示、流程、工具与评分器开发，即使没有模型参数微调；测试集只能评价冻结系统。当前工作仅建设数据与评价系统，没有比较模型/框架，也不引用其他系统成功率作为本工程结果。

爆炸实验侧的核心可复用证据是 A03：所下载论文§2.1、图2与§2.2定义装置、三个内部通道与重复性；§3.2.4说明4ms冲量比较和压力漂移，明确其同步方法。这里没有沿用事后同步策略。其他文献逐项限制见 source_verification.md。
