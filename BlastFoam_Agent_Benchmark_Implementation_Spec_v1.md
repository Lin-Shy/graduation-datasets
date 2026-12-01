# BlastFoam-Agent-Bench：30 题基准构建与自动评测实施规范（交付 Codex）

> **文档定位**：本文件是一份可执行的工程任务规范（implementation specification），不是论文正文，也不是实验结果报告。请在阅读现有项目结构、核实开源资料和运行环境后，依照本规范直接建设第 3 章的 **Benchmark 数据集、参考数据管理与独立自动评价系统**。
>
> **版本**：v1.0（2026-10-21）  
> **目标规模**：30 题 = 10 个 Basic 母案例 × 2 个变体（20 题）+ 10 个 Advanced 独立案例  
> **建议划分**：Dev 6 题 / Test 24 题，按母案例和数据来源分组，避免泄漏  
> **重要声明**：文内 30 题是**拟建设的完整候选清单**，不代表各题已获得完整开源配置、参考基准算例 或可直接比较的原始实验数据。严禁把“已找到论文”直接标成“Benchmark 任务已验证”。

---

## 0. Codex 角色、工作目标和最高优先级约束

你是本项目的科学计算 Benchmark 工程师、blastFoam/OpenFOAM 工程维护者和独立评分器开发者。你可以联网，应该独立核对公开论文、上游源码、数据许可及案例目录。**你要执行任务，而不是仅给出一份新的建议书**。

### 0.1 当前研究边界（必须严格遵守）

1. **第 2 章与第 3 章完全独立**：第 2 章研究知识图谱/RAG 的专业知识问答系统；第 3 章研究面向 blastFoam 的端到端仿真智能体。两章的方法、数据集、评测协议互不混用。
2. **不得将第 2 章知识图谱引入第 3 章 Benchmark**，不得添加“启用/关闭图谱”一类消融维度；不要把问答集混进仿真任务集。
3. **本次只做 Benchmark 与评价指标体系**：任务定义、来源核验、Dev/Test、参考基准、实验数据、自动评分器、文档、单元测试及验收工具。**不要实施单智能体/多智能体比较、消融实验、模型选型、批量 LLM 调用或论文结果填表**。
4. **所有正式 Benchmark 任务必须与爆炸有关**：爆源、爆轰、冲击波传播、地面/墙面反射、绕射、内部/受限爆炸、城市街道/建筑爆炸等。不得用标准激波管、一般通用 CFD 题目充数。
5. Benchmark 采取 FoamBench 启发的两个任务层级：
   - **Basic / Case Modification**：提供**已有的完整可运行案例**作为初始目录，要求智能体理解并修改，最终执行与后处理。
   - **Advanced / Case Creation**：从**不含现成求解案例的空白工作目录**自主生成配置、几何/网格、求解及结果产物。
6. **目标结构锁定为 10×2+10=30 题**。在核验中若发现某候选不适用，先标为 `blocked` 并提出**同类型、同覆盖维度的替代候选**；不得悄悄删减总数或用高度重复的任务补齐。只有获得可执行参考、有效验收契约之后才可标为 `ready`。
7. 文档必须一次性定义任务、划分、数据、评分和验收范围；执行可以按依赖顺序进行，但不要反复更改整体设计，也不要未经证据宣称任务已完成。
8. 优先以现有仓库为基础实现，避免侵入性重构主 DSH 多智能体工作流、求解器源码和论文正文。**Benchmark 的评分器应独立于被测 Agent 运行，不依赖内部协调者、专家角色或 Agent 自报结果。**

### 0.2 准确性与安全性底线

- **来源可追溯**：记录原始 URL/DOI、版本、访问日期、下载文件哈希、许可、文中图/表/测点编号。没有核实的资料标为 `unverified`。
- **不伪造任何实验数据、参考基准算例、求解日志、仿真输出、成功率或误差阈值。** 无法运行时保留 `blocked`/`pending_gold`，并输出可复现的阻碍说明。
- 真实实验只允许采用**条件相匹配**的数据。修改爆源/建筑参数后的新 Basic 工况，不能继续沿用原始实验曲线当“真值”。
- 保证执行可控：隔离目录、资源限制、普通非 root 用户、命令白名单/显式命令日志；从互联网下载的脚本不能未经审查直接执行。不得覆盖或清理用户原有工程。
- 允许使用公开资料复现**数值仿真**；不需要也不应撰写现实爆炸物制备、装配或实施操作说明。

---

## 1. 总体目标、任务结构与完成定义

### 1.1 目标结构

| 维度 | 规模 | 起始条件 | 标准输出 | 核心作用 |
|---|---:|---|---|---|
| Basic | 20 | 10 个已有母案例，各派生 2 道变化 | 修改后的案例目录、真实求解结果、后处理 | 工程理解、配置修改、跨文件一致性、端到端完成 |
| Advanced | 10 | 空白案例目录 + 题面允许的物理/几何资料 | 自主创建的完整案例、求解结果、后处理 | 几何与网格生成、物理配置、自主求解及恢复 |
| **总计** | **30** | 统一输入/输出契约 | 独立可验收 | 爆炸仿真 Agent Benchmark |

**Basic 与 Advanced 是任务类别；Dev 与 Test 是数据用途，两者是正交划分。** 不允许将整个 Basic 划为 Dev、整个 Advanced 划为 Test。

### 1.2 每题必须具备的东西

每道题必须形成一份不可含糊的 `task.yaml` 和配套资产：

1. 唯一 ID、名称、Basic/Advanced、Dev/Test、场景族、来源族、任务版本。
2. **自然语言任务**（实际给 Agent 的需求），说明必要的几何、工况、测点、交付物和允许的输入资料。
3. Basic 的**初始案例快照**，或 Advanced 的**空白工作目录契约**及合法提供的几何/资料。
4. 参考求解器/工具链版本、运行环境、预期关键工程文件、网格/求解/后处理要求。
5. **私有的**有效性检查与数值采样定义；参考数据类型、文件、来源、单位和坐标系。
6. 数值参考基准（或明确 `pending_gold`）；有实验数据时再附实验来源及指标适用性。
7. 最大可执行资源约束、阶段检查项、任务完成条件和评分规则。
8. `status`、核验状态、未解决问题、证据链接、产物校验和哈希。

### 1.3 四种正式状态（不得混淆）

- `draft`：已有候选定义，仍有工况/来源细节待定。
- `source_verified`：对应案例、论文或实验资料已核实，但尚未完成可评测 参考基准。
- `pending_gold` / `blocked`：参考运行或评测数据不完整，不能进入正式成功率分母。
- `ready`：**同时**通过来源、物理条件、参考基准、自动评分器正负样例以及任务可重复性核查，可进入官方 Dev/Test。

30 个任务条目可以先完整登记；**官方发布必须明确报告 30 个规划任务中实际 `ready` 数量，不能将规划数量冒充已验证数量。**

---

## 2. 设计依据及需要联网验证的基准研究

### 2.1 FoamBench：必须直接研读原文与仓库

- **CFDLLMBench / FoamBench GitHub**：https://github.com/NLR-Theseus/cfdllmbench
- **论文与出版信息**：https://openreview.net/forum?id=kTcH1MnkjY
- 已知公开结构：**FoamBench 110 Basic + 16 Advanced**。Basic 基于教程变化构造；Advanced 面向新的几何、网格、场景和多步骤求解。
- 应当借鉴：`任务结构化 -> 案例生成/修改 -> 求解 -> 数值比较 -> 任务通过` 的完整链路。
- 可参考其 `M_exec`、数值误差等指标；**不主张将 ROUGE 文件相似度作为本 Benchmark 的主要成功门槛**，因为不同合法的 OpenFOAM 目录组织、网格和数值离散也能得到有效物理解。
- 本 Benchmark **不机械移植 FoamBench 或 CFDCodeBench 的 NMSE 档位**。任何候选容差（包括文献中的 10%）都必须有针对本爆炸场景的定义与依据。
- 在 Codex 联网核实时，写出 `docs/literature_review.md`：具体对照 FoamBench 的任务定义、输入资源、参考输出、评价公式、阈值、是否已有 Dev/Test。**目前没有证据表明 FoamBench 的 Basic/Advanced 就是 Dev/Test。**

### 2.2 开发集/测试集范例

- **THUDM/AgentBench（注意不是同名的其他项目）**：https://github.com/THUDM/AgentBench
- 官方 README 明确声明每个环境数据集提供 `Dev` 和 `Test`。
- 这说明即使没有参数微调，也可以用 Dev 优化提示、工作流、工具交互与判分系统，并用 Test 做独立评价。
- 搜索其他相关科学智能体/CFD Benchmark 是否采用 Dev/Test，标出“明确存在”与“仓库未明确发现”，**不得把 verified/validation 字眼自动当 Dev/Test**。

---

## 3. 统一任务协议：Basic 与 Advanced

### 3.1 Basic：已有案例修改（20 题）

- Runner 复制冻结的母案例至本次工作目录；保证母案例在原环境中可运行，但**母案例本身不能已经满足新任务的全部验收条件**。
- Agent 可以读取、修改、增加必要文件；要求真正运行 blastFoam 并产出指定结果。
- 改动可以包含初始/边界条件、爆源位置/形状、几何/网格、材料物性、测点、后处理等；不得让“只改日志路径/输出间隔”成为独立的核心任务。
- 评分应检查**目标新条件**，不要求配置文件逐字与某份 参考基准 一致。
- 每个母案例两个任务均从**同一个未修改的母案例快照**独立启动，不能彼此继承运行状态。

### 3.2 Advanced：空白目录构建（10 题）

- Agent 的目标工作目录从空白开始，不预置 `0/`、`constant/`、`system/` 的完整求解配置。必须生成完整案例，包括必要场变量、物性、边界、网格及控制文件。
- 可以随任务给出：**实验论文、物理场景说明、可公开分发的几何参数、STL 等原始几何资产、测点位置信息**。提供 STL 不等于提供完整可运行案例。
- **建议默认参考权限 `docs_only`**：可查求解器文档/合法工具说明，不能直接复制某个可运行教程作为最终工程。若代码框架需要允许“只读教程参考”，必须单独标为 `docs_and_readonly_tutorials`，作为另一种清晰的权限协议；不同协议成绩不能混算。用户尚未额外确认此细节，应该做成显式配置，而非隐式写死。
- 不得使用既有案例克隆操作伪装空白创建；禁止把私有 参考基准 或评价结果暴露给 Agent。
- 对复杂三维几何，允许从给定原始几何资产生成网格；评估“完整数值建模与求解”而不是强制要求 AI 逐点手绘 STL。

### 3.3 全部任务共通

- 时间窗口须覆盖任务要求的目标现象（激波到达、压力峰值；若要求冲量则还须覆盖规定有效积分区间）。
- 必须从求解器实际记录验证运行结束，不能只读取 Agent 写的 `success: true`。
- 必须在隔离工作目录中保存输入快照、配置 diff、日志、真实时间序列、输出场/探针以及评测诊断。
- 完整求解所需资源按场景分别定义，避免对不同网格尺度采用不合理由来的同一超时阈值。

---

## 4. 30 道候选任务的正式清单

> 本节清单明确**必须建设的 30 道目标题**。所有描述均为**任务语义规范**；装药、几何尺寸、求解网格和时间窗口等精确数值须从实际教程、公开论文或经过验证的工程资料中填写。**不得凭空捏造具体数值来满足清单。**
>
> 来源标记：`O`=已找到官方开源教程线索；`V`=官方公开验证场景但案例目录/版本需核实；`D`=基于合法资料建立 Benchmark 派生母案例。`O` 也要求核对目标本地 blastFoam 版本中的精确路径。

### 4.1 Basic：10 个母案例 × 2 个变化 = 20 题

| 母案例 | 主题与来源等级 | 任务 1（ID） | 任务 2（ID） | 主要验收观察 |
|---|---|---|---|---|
| **B01** | 自由场单爆源（`freeField`，O） | **B01-1**：改变爆源区域尺度，完成对应工况的求解 | **B01-2**：改变爆源空间位置并更新观测测点 | 参考位置上的压力历史、到达时间、峰值、源区约束 |
| **B02** | 近地面空气爆炸（从 `freeField` 派生，D） | **B02-1**：改变爆源离地高度 | **B02-2**：改变爆源相对地面/测点的位置关系 | 地面反射、传播时间、近地面压力分布 |
| **B03** | 双装药/多相爆轰（`twoChargeDetonation`，O） | **B03-1**：改变两个装药区的几何相对关系 | **B03-2**：改变第二装药的激活/起爆模型相关目标配置 | 相间模型与跨文件配置、压力波交互、求解完成 |
| **B04** | 竖直防护墙后爆炸载荷（Beyer 公开验证，V） | **B04-1**：改变防护墙高度 | **B04-2**：改变爆源与墙体相对距离 | 墙前/墙后压力、遮挡、绕射、网格完整性 |
| **B05** | 单体建筑外部爆炸（`building3D`，O） | **B05-1**：改变建筑高度 | **B05-2**：改变建筑与爆源相对位置 | 建筑立面压力、网格更新、测点有效性 |
| **B06** | 建筑群外部爆炸（`building3DWorkshop` 派生，D） | **B06-1**：改变建筑间距 | **B06-2**：改变建筑布局与相应观测要求 | 多障碍物相互作用、几何/网格、局部压力 |
| **B07** | ERDC 内部空气爆炸（blastFoam 公开验证，V） | **B07-1**：改变内部爆源位置 | **B07-2**：改变内部通道/开口的几何参数 | 近远端压力历史、内部波传播、有效时间窗口 |
| **B08** | 城市直街爆炸（Fouchier 等城市直街资料派生，D） | **B08-1**：改变街道宽度 | **B08-2**：改变两侧建筑高度 | 街道导流、多个测点压力、反射特征 |
| **B09** | 通风受限房间爆炸（自建派生，D） | **B09-1**：改变通风开口面积 | **B09-2**：改变室内爆源位置 | 室内/开口/室外测点、压力释放传播 |
| **B10** | 双防护墙爆炸（竖直墙验证启发，D） | **B10-1**：改变两墙间距 | **B10-2**：改变爆源相对双墙位置 | 遮挡、二次反射、沿传播路径压力历史 |

#### Basic 来源与独立性提醒

- 直接目录名称 `freeField`、`building3D`、`building3DWorkshop` 已在公开 blastFoam 教程/仓库资料中出现；`twoChargeDetonation` 出现在用户指南中。**仍需在实际锁定的仓库 commit 上逐一核对。**
- B02 与 B01 可能共用 `freeField` 上游来源；B05/B06 可能共享建筑教程体系；B04/B10 来自竖直墙相关案例。**必须记录 `source_family_id` 和 `parent_case_id`，避免 Dev/Test 泄漏。**
- B07-1/B07-2 都是偏离指定 ERDC 原始实验工况的变化任务，**默认只能与对应 参考基准算例 对比**；若要加入实验对比，必须有准确对应的未变更实验工况和测点，不能直接挪用其他工况的数据。
- B08 基于 Fouchier 的直街研究，不能把论文公开图表直接称为原始波形文件；应区分可提取数字与原始数据。
- 如果当前求解器不支持某个物理设置或现有目录缺失，保留 ID 与业务目标，在来源记录中明确阻碍和可替代实现；不得默默改写为非爆炸类题目。

### 4.2 Advanced：10 个从空白目录生成的案例

| ID | 物理场景 | 主要资料来源 | 主要验收目标 | 数据可用性初评 |
|---|---|---|---|---|
| **A01** | 双箱体/双建筑障碍物爆炸 | 自建几何与独立 参考基准 | 新建几何/网格、爆源/边界、两个障碍物压力与反射 | `Gold-only` |
| **A02** | 半圆柱障碍物冲击波反射/绕射 | Gavart 等（2023） | 曲面前后测点、峰值/到达时间、反射与绕射 | 已有开放论文；原始波形下载**待核验** |
| **A03** | 半受限钢筒内部爆炸 | Kristoffersen 等（2024）+ Mendeley | 钢筒几何与求解、对应传感器压力时程、峰值/冲量 | **已确认开放原始压力记录** |
| **A04** | 直角建筑转角后方爆炸载荷 | Gajewski & Sielicki（2020） | 直达/遮挡区域测点、峰值、到达时间、冲量 | 公开**表格和曲线**；原始传感器文件待核验 |
| **A05** | 1:5 缩尺城市十字路口爆炸 | Johansson 等（2007） | 四建筑路口、多测点表面载荷、绕射反射 | 文献报告测点数据；原始文件待核验 |
| **A06** | 1:200 缩尺 T 型街口爆炸 | Fouchier 等（2017） | T 形分岔处及街道内传播、超压峰值、冲量 | 公开论文中的数值结果；原始时序待核验 |
| **A07** | 1:50 缩尺复杂城市街区爆炸 | Brittle（2004），blastFoam 城市街区复现介绍 | 不规则城市几何、建筑表面和街道测点压力 | 报告/比较图可查；几何与原始数据待核验 |
| **A08** | RECONASS 全尺度建筑外部爆炸 | blastFoam RECONASS 公开示例 | 全尺度建筑外爆、立面压力和传播 | 官方案例说明及实验报告线索；原始测点文件待核验 |
| **A09** | 两层坡屋顶建筑爆炸载荷 | Xiao 等（2021） | 墙面/屋顶压力与反射、复杂屋面网格 | 全尺度论文（33 个压力传感器）；原始文件待核验 |
| **A10** | 地下双腔室连通通道爆炸 | 自建几何与独立 参考基准 | 双腔室压力传播、开口/通道绕射、后处理 | `Gold-only` |

#### Advanced 设计要求

- **10 题确实独立**：A01 双障碍物、A02 曲面障碍物、A03 钢筒内部、A04 单转角、A05 十字路口、A06 T 路口、A07 不规则街区、A08 全尺度建筑、A09 坡屋顶、A10 地下双腔室；不要简化成 10 道相似箱体任务。
- 每道应有**一套固定的目标工况**。不能把同一场景改十次装药数值来替代 10 个 Advanced 场景。
- A03 必须选定**一个明确的公开实验工况/一次试验或重复试验集合**，并记录采样时间、测点和压力基准；不能凭空选择条件。
- A07 是根据典型城市布局设计的**缩尺街区模型**。原公开介绍称 Brittle（2004）采用约 **1:50** 缩尺；不应未经证实地写成“对某条真实道路的精确复刻”。
- A08 的公开 blastFoam 示范不意味着存在可直接下载的完整 case 或全部测点原始值；源码和数据分别核验。
- A09 如果涉及结构动力响应，而当前系统只模拟流场与刚性壁面，则只评价物理模型实际覆盖的**爆炸压力载荷**，不评价结构变形/破坏。
- A10 **不得**为了让数据看起来“真实”而伪造实验来源；明确标为 `self-designed / gold-numerical`。

### 4.3 推荐场景覆盖矩阵

请自动生成 `docs/coverage_matrix.md` 或 `.csv`，记录每道题下列标签（多选）：

- `open_field`、`ground_reflection`、`multi_charge`、`barrier`、`building_external`、`multi_building`、`internal_blast`、`venting`、`street_canyon`、`junction`、`curved_obstacle`、`complex_cityscape`、`full_scale`。
- 配置变更维度：`source`、`geometry`、`mesh`、`boundary`、`materials`、`time_controls`、`probe/postprocess`。
- 可评分量：`pressure_history`、`peak_overpressure`、`arrival_time`、`positive_impulse`、`field_snapshot`。
- 参考数据：`gold_numerical`、`raw_experiment`、`published_table`、`digitized_figure`，以及 `unavailable`。

通过矩阵证明扩大到 30 题带来的是**物理覆盖与操作能力覆盖**，而不只是重复参数替换。

---

## 5. Dev/Test：6 题开发集 + 24 题留出集

### 5.1 建议固定清单

**Dev（6 题，20%）**：

- Basic：`B03-1`、`B03-2`、`B07-1`、`B07-2`（2 个完整母案例，共 4 题）。
- Advanced：`A01`、`A04`（2 题）。

**Test（24 题，80%）**：

- Basic：`B01`、`B02`、`B04`、`B05`、`B06`、`B08`、`B09`、`B10`，各 2 题，共 16 题。
- Advanced：`A02`、`A03`、`A05`、`A06`、`A07`、`A08`、`A09`、`A10`，共 8 题。

该方案保证 Dev/Test 均包含 Basic 与 Advanced，并将 A03 的**独立公开原始压力数据任务**保留在 Test。

### 5.2 防泄漏规则（比比例更重要）

1. 同一个 `parent_case_id` 下的两道 Basic 变化必须在**同一 split**。
2. 若两道任务共享同一现成模板、同一原始几何、同一文献/实验的同一工况、同一 参考基准 数据，则标注 `source_family_id`、`experiment_id`、`asset_hash`，尽量**整组划分**。
3. 如果选定的 6/24 划分出现共享来源族的实质性泄漏，**保留 6/24 数量目标但允许在组内交换任务，必须记录更改理由与新映射**，不能暗中随机拆分。
4. Test 的 参考基准、检查器内部阈值及私有参考数据**不得作为被测 Agent 的输入，也不能用于反复优化任务实现**。公布了公开论文不等于允许把 Test 的参考曲线直接放到 Agent 上下文。
5. Test 的 `task.yaml` 对 Agent 可见部分与私有评分配置分离。平台应能检测 Agent 输出目录中是否事先含私有数据文件。
6. 不要声称完全“全新领域/全新物理”的外推：相近物理场景可能跨 split，但**母案例、同一次实验、数据资产不能交叉**。报告中准确称 `held-out tasks, source-group-aware split`。
7. 每一个 split 的 ID 清单、来源族、完整性检查结果和版本哈希必须可自动复核；发布冻结后的 split 不应随结果调换。

请实现 `audit_splits`：验证任务总数 30、Basic 20、Advanced 10、Dev 6、Test 24、ID 不重复、Basic 每个母案例有且仅有两个题、同一 parent/source/experiment 不发生未记录的交叉、没有未知 split。

---

## 6. 来源登记、实验数据与 参考基准

### 6.1 为每份资料建立 provenance registry

建议 `sources/registry.yaml` 为每篇论文、报告、仓库 commit、下载数据集记录：

- `source_id`、`title`、`authors/year`、`doi/url`、`source_kind`；
- `access_verified`、`verified_at`、`license`、`can_redistribute`、`retrieved_files`（相对路径、SHA256、大小）；
- `experiment_geometry`、`condition_ids`、`units`、`sensor_coordinates`、`pressure_definition`、`sampling_hz`、`time_zero_definition`、`window`；
- `available_form`: `raw_timeseries` / `numeric_table` / `figure_only` / `simulation_example` / `description_only`；
- `extract_method`：原始文件读取/表格转录/图表数字化；若数字化须记录图表号、坐标轴、单位、校准点和提取误差；
- `limitations`、`license_notes`、`task_ids`、`applicability`。

**文献公开 ≠ 数字化数据公开 ≠ 原始实验记录开放 ≠ 数值模型可直接复现。** 必须分栏陈述。

### 6.2 参考数据的分类：不要用一个“精度等级”混淆

- **G / 数值参考基准**：独立人工核验的数值仿真结果，要求完整求解与可校验输出；供全部正式任务使用。`参考基准` 不是物理真理，只是同求解体系下的参考实现。
- **E1 / Raw Experimental**：可下载的原始实验压力序列。至少已确认 A03 的 Mendeley 数据为此类，但须验证具体文件格式、有效采样范围和所选条件。
- **E2 / Published Numerical Values**：论文提供的峰值、到达时间、冲量等数字表格。
- **E3 / Digitized Figure**：只能从公开图中提取数值，并应附图像校准/数字化不确定性。

G 与 E1/E2/E3 **不是单一从高到低的互斥序列**：一个任务应同时有 G，并且可以另外挂 E1/E2/E3 中一种或多种实验依据。禁止以 E3 推测出不存在的完整原始数据。

### 6.3 参考基准准备和验收

开发规范中的 `gold` 字段、路径和 `pending_gold` 等机器状态沿用实现中的名称。论文正文与答辩幻灯片用“参考基准”说明其研究含义。

对每个目标任务都准备 `gold/reference.yaml`（可以处于 `pending` 状态），明确：

1. 锁定 blastFoam/OpenFOAM 版本、源码 commit、编译器与运行环境信息。
2. 目标工况与几何坐标系、爆源/物性/边界、测点、物理时间轴完整确定。
3. 参考基准 工程与任务要求一致，不能只运行到冲击波尚未抵达观察点的时刻。
4. 真实求解退出码、日志状态、最后时间目录、有效场变量、非 NaN/Inf、完整后处理数据均经独立核对。
5. 压力历史及场变量导出为版本固定、可机器读取的数值表，具有单位、物理时间和位置定义。
6. 完成适当的数值可信性检查（例如网格/时间步敏感性、参考场景物理一致性）；未经充分核验不得称 `reference_validated`。
7. 把 参考基准 工程、日志、数据和文件哈希存于**独立于 Agent 工作目录**的位置；如太大，保存下载/再生成配方及元数据，不强迫把 GB 级结果提交 Git。

如果 Codex 所在服务器缺少 blastFoam 或无法运行高计算量场景：可以完成任务 manifest、来源核查、预期输出契约和评分器的**合成测试**，但 参考基准 状态仍然写 `pending_gold`；绝不模拟一份日志或假造真实计算结果。

### 6.4 实验测点与定义映射

为具有实验数值的任务创建 `reference/experiments/<source_id>/`：

- `experiment_metadata.yaml`：真实工况 ID、装置/几何示意出处、每一压力传感器位置及方向、基准压强、是否静压/总压/壁面载荷、记录采样率等。
- `raw/`：原始只读数据（若许可允许）；不对原始文件原地修改。
- `processed/`：标准化后的 `time_s, sensor_id, overpressure_pa` 或明确对应的物理量，附处理脚本与版本。
- `data_quality.json`：数据缺失、基线漂移、噪声、触发偏移、有效窗口、异常测点、图表数字化误差。
- `mapping.yaml`：实验测点 ID ↔ CFD probe/patch/坐标系，允许的空间插值方式。

若论文对压力积分有效窗口做了限制，必须严格遵循其定义；**不可随意计算完整冲量或通过平移实验曲线来获得更好评分**。

### 6.5 建议优先核对的“实验对比任务”

| 任务 | 候选数据与当前证据 | 可以考虑的附加指标 | 必须注意 |
|---|---|---|---|
| A03 | Mendeley **原始压力数据** | Pressure NRMSE、Peak APE/MAPE、Impulse APE/MAPE、Arrival MAE | 钢筒尺寸、具体试次、传感器、压力基线、模型适用性 |
| A04 | Gajewski & Sielicki：表格与曲线 | Peak、到达时间、冲量数值误差；曲线经数字化后才算 NRMSE | 曲线/表格测点与目标工况一致 |
| A02 | Gavart：实验测点与两尺度比较 | Peak、Arrival；曲线条件具备时 NRMSE | 两尺度、传感器频响差异，原始数据开放程度待确认 |
| A05 | Johansson：1:5 城市路口、多个压力测点 | 峰值、压力历史（若数字化可行） | 选定明确的实验工况和有效测点 |
| A06 / B08 | Fouchier：1:200 直街/T 字路口 | 峰值/冲量误差 | B08 的派生变化不能拿原始工况实验作为真值 |
| A07 | Brittle 缩尺街区与数值复现报告 | 图表可用时的峰值/冲量等 | 城市几何模型和原始试验工况可还原性 |
| A08 | RECONASS 公开试验和 blastFoam 示例 | 可获得的建筑立面压力指标 | 工程报告是否提供可用定量压力数据需实查 |
| A09 | Xiao 等双层坡屋顶全尺度实验 | 有效测点的峰值/曲线/冲量 | 只评价适用的爆炸流场载荷，不越界评价结构响应 |

**不要预先宣传上述任务全部有原始实验波形。已明确能指向公开原始记录的核心来源是 A03；其他需联网验证并注明可用数据形态。**

---

## 7. 评价体系：所有任务统一基础判定，实验任务额外数值指标

### 7.1 核心评价目标

将 `任务是否可运行`、`配置/物理是否有效`、`结果是否完整`、`数值是否与 参考基准 一致` 分开判定。

| 维度 | 名称建议 | 面向 30 题的统一判定 |
|---|---|---|
| C | Configuration Validity | 配置文件存在且可解析，关键参数/边界/物性/几何满足任务约束 |
| M | Mesh/Geometry Validity | 网格与几何符合目标、基础网格质量通过、测点位于定义位置/patch |
| E | Execution Success | 求解器真实运行完成指定物理时间，无不可接受异常/超时 |
| O | Output Completeness | 指定的压力历史、场变量、时间范围和后处理产物齐备 |
| P | Physical/Numerical Sanity | 密度、绝对压力等基本物性约束、无 NaN/Inf、必要的数值稳定性/守恒检查 |
| N | 参考基准 Numerical Agreement | 与 参考基准 在预先定义的相同时空位置上进行可比数值检查 |

**严格通过**：只有 `C & M & E & O & P & N` 全部满足预先冻结的关键条件，且任务 `ready`，才计 `StrictPass=1`；否则为 0。缺少 参考基准 的任务为 `not_evaluable`（Benchmark 资产尚未就绪），不能作为已经验证完成的正式任务参与总体分母。Agent 缺输出（在 参考基准 有效的前提下）是 **失败**，不能标为 `not_evaluable`。

### 7.2 总体指标

对可正式评价的任务集合 \(\mathcal{T}\)：

\[
SSR = \frac{1}{|\mathcal{T}|}\sum_{i\in\mathcal{T}} \mathrm{StrictPass}_i.
\]

分别给出：

- `SSR_Basic`：Basic 层内的严格成功率；
- `SSR_Advanced`：Advanced 层内的严格成功率；
- `SSR_Balanced = (SSR_Basic + SSR_Advanced) / 2`：两个层级等权的**辅助**综合指标，避免 20 个 Basic 将 10 个 Advanced 淹没；
- `C/M/E/O/P/N` 各阶段**以全部已提交且可评估任务为分母**的边际通过率；必要时另报条件通过率；
- `coverage_ready`、`gold_coverage`、`experimental_comparison_coverage`：反映 Benchmark 自身完善程度，不与 Agent 成绩混淆。

Dev 与 Test 必须独立汇总；正式报告默认使用 Test，不能将 Dev 与 Test 混在一个未经说明的整体 SSR 中。

### 7.3 参考基准 数值指标：NMSE 与补充误差

沿用基于参考数值解的 **NMSE** 思路，但明确目标字段、时间采样、空间映射：

\[
NMSE(y,\hat y)=\frac{\sum_{k=1}^{K}(\hat y_k-y_k)^2}{\sum_{k=1}^{K}y_k^2}.
\]

- \(y_k\) 是同坐标、同物理时间、同物理量的 参考基准 值；\(\hat y_k\) 是 Agent 求解值。
- 对于不同网格，不直接比较数组索引；在预先定义的**物理采样点/空间网格**上插值比较。
- 若 参考基准 能量分母很小或接近零，必须按任务采用事先定义的绝对误差/NRMSE 尺度兜底，不得偷偷修改分母。
- 冲击波波前微小的时间/空间错位会显著影响 NMSE；在任务契约中同时保留 `peak_error`、`arrival_time_error` 等补充指标，以区分振幅和相位差。
- 若论文中的 NMSE 以百分数呈现，定义 `NMSE_percent = 100 * NMSE`；**代码和表格禁止把无量纲 0.10 与 10% 混用**。
- `N` 是否为严格通过门槛、阈值大小均为**per-task 可审计配置**，须在独立正式评测前冻结。不能把某篇论文的 10% 阈值当全部爆炸场景的默认物理真值。

### 7.4 实验对比：MAPE/NRMSE/MAE 的精确定义

**仅当实验工况、测点、物理量、单位、时间窗全部匹配时才可计算。**

#### (a) Peak overpressure MAPE

\[
MAPE_{peak}(\%)=\frac{100}{K}\sum_{j=1}^{K}
\left|\frac{\hat p^{max}_j-p^{max}_j}{p^{max}_j}\right|.
\]

- \(j\) 对应 **K 个有效实验测点**，使用**正峰值超压**而非绝对压强的混合值。
- 单一测点报告 `APE`，多测点平均才称 `MAPE`。
- 实验峰值为 0、接近测量分辨率或不可靠时，该测点标为 `not_applicable` 并说明；不得强行加入 epsilon 计算伪精确值。

#### (b) Pressure history NRMSE

\[
NRMSE_p(\%)=100\frac{\sqrt{\frac1T\sum_{k=1}^{T}(\hat p_k-p_k)^2}}{p_{scale}}.
\]

- \(p_{scale}\) 必须事先定义，例如在规定有效窗口内实验超压的**最大绝对幅度**；不得按 Agent 结果动态改变。
- 将两组波形统一到**真实物理时间轴**。只允许预先定义的实验触发时间校正和合理重采样；不得为减少误差进行无约束的动态时间规整（DTW）或事后最佳平移。
- 实验波形中存在零超压的前沿段，因此**不对整条压力曲线直接计算普通 MAPE**。

#### (c) Arrival time MAE

\[
MAE_{arrival}=\frac1K\sum_{j=1}^{K}|\hat t_{a,j}-t_{a,j}|.
\]

- 到达时间检测规则须固定（如基线噪声与上升沿阈值），记录 `threshold_definition`，单位 s 或 ms。未检出的有效冲击波按规定标记失败/缺失，不可以悄悄排除。

#### (d) Positive impulse MAPE

\[
I^+_j=\int_{t_{start,j}}^{t_{end,j}}\max(\Delta p_j(t),0)\,dt.
\]

对有效的正冲量非零测点计算 APE/MAPE。`t_start` 和 `t_end` 由实验文献定义的正相窗口、已发布积分截点或事先统一的物理区间确定。**如果模拟未覆盖完整积分窗口，标记缺失/失败，不许把不完整冲量拿去做 MAPE。**

### 7.5 物理量、坐标、压力定义与时间窗约束

评分器必须验证：

- 压力是 `absolute pressure`、`gauge overpressure`、`static`、`total` 还是 `wall reflected`；不同定义不能直接互比。
- 传感器轴向、坐标系、几何尺度、单位、测点在 mesh 中的位置或 patch 采样方式一致。
- 缩尺场景必须用原始实验模型尺度或有明确依据的相似律；**不能随意把长宽缩小后直接使用原时序和原压力**。
- 实际压力超压可能因稀疏波暂时为负值，这并不是“绝对压强非法”；基本数值物理检查应作用于**正确的变量定义**。
- 实验传感器频响、噪声、基线漂移与重复试验散布会影响 NRMSE；不可将实验测量不确定性简单计为 Agent 错误。

### 7.6 不应混淆的两类误差

- **Automation/参考基准 error**：Agent 结果相对于人工核验 参考基准 数值解的偏差，反映其自动工程建模与求解实现的一致性。
- **Physics/Experiment error**：Agent/参考基准 各自相对于实测数据的偏差，混合了物理模型近似、实验误差、离散误差及工程实现误差。

实验任务需要保存 `Gold vs Experiment` 和 `Agent vs Experiment` 的**并列**结果；不能因为一个方法与 参考基准 一致但实验误差仍大，就直接把后者认定为 Agent 失败。除非针对具体任务存在可信的预设实验误差阈值，否则**实验 MAPE/NRMSE 默认作为附加连续指标，不纳入严格通过门槛**。

### 7.7 指标缺失、分母与失败处理

- 参考数据不具备的实验指标 -> `not_applicable`，并记录数据可用性原因；不是 0 误差。
- Agent 求解失败 -> 基础任务 `StrictPass=0`，实验误差 `missing_due_to_agent_failure`；不把这些失败静默剔除，只报“成功任务条件下的实验误差”并附成功数/总数。
- 参考基准 未验证 -> `not_evaluable`，属于 Benchmark 就绪问题；不能算 Agent 通过或失败。
- 数据文件损坏、测点不一致、异常小的参考分母、无法解释的时轴偏移 -> 明确 `invalid_reference`，必须修复才能评价。
- 保留 `per_sensor_metrics`，不可仅存一个平均 MAPE；强反射点与遮挡点的误差必须可追溯。

---

## 8. 建议的软件架构和项目目录

以现有仓库实际结构为准，推荐在独立的 `benchmark/` 目录下新增如下文件（已有等价能力则复用，不重复造轮子）：

```text
benchmark/
  README.md
  benchmark.yaml               # 版本、30题、评分协议、参考策略
  splits/
    dev.txt                     # 6 IDs
    test.txt                    # 24 IDs
    split_audit.json
  tasks/
    B01-1/task.yaml
    B01-2/task.yaml
    ...
    B10-2/task.yaml
    A01/task.yaml
    ...
    A10/task.yaml
  parent_cases/                 # Basic母案例，或明确指向外部只读路径的元数据
  assets/                       # 可合法分发的几何等输入资产
  sources/
    registry.yaml
    downloaded/                 # 大文件可不入Git，只保留重建信息/校验和
  references/
    gold/                       # 参考基准配置与数据/manifest（Test需隔离）
    experiments/                # 实验数据及清洗流程
  evaluator/
    schemas.py
    task_loader.py
    split_audit.py
    source_audit.py
    case_validator.py
    mesh_validator.py
    execution_validator.py
    physical_validator.py
    output_validator.py
    numerical_metrics.py
    experimental_metrics.py
    scoring.py
    cli.py
  tests/
    test_manifest.py
    test_split_audit.py
    test_numerical_metrics.py
    test_experimental_metrics.py
    test_execution_validator.py
    test_strict_scoring.py
    fixtures/                   # 显式标记为 synthetic，绝不混作真实参考基准
  docs/
    literature_review.md
    source_verification.md
    task_catalog.md
    coverage_matrix.csv
    metrics_spec.md
    benchmark_status.md
    outstanding_issues.md
```

目录不必逐字照搬，但应保持 **公开题面 / Test 私有参考 / 原始实验数据 / 独立评分器** 之间的清楚隔离。

### 8.1 任务 Manifest 示例（字段仅为结构示意，禁止当作真实物理参数）

```yaml
id: B03-1
name: two-charge geometric variation
level: basic
split: dev
parent_case_id: B03
source_family_id: blastfoam-two-charge-tutorial
scenario_tags: [multi_charge, detonation]
status: draft

source_refs:
  - id: blastfoam-user-guide
    url: https://www.blastfoam.org/documentation/
    verification_status: pending

agent_input:
  instruction_zh: "待依据母案例和目标参数完成具体任务文本"
  input_mode: existing_case
  initial_case_manifest: null   # 核验后填写，禁止臆造路径
  permitted_reference_policy: case_and_docs
  allowed_geometry_assets: []

runtime:
  blastfoam_version: null      # 实查
  openfoam_version: null       # 实查
  solver: null                 # 实查
  resource_profile_id: null

expected:
  configuration_assertions: []
  geometry_assertions: []
  required_fields: []
  pressure_probes: []
  required_artifacts: []
  minimum_physical_end_time_s: null

reference:
  gold_status: pending
  gold_manifest: null
  experiment_refs: []
  gold_comparison_targets: []
  metric_thresholds: {}        # 来源与合理性未核验前不能填写

provenance:
  curated_by: null
  source_commit: null
  input_sha256: null
  verification_notes: []
```

**重点**：`null` 是合法的待完善状态，不是代码错误；评测器应阻止 `draft/pending_gold` 进入正式成绩汇总，而不是推测默认值。

### 8.2 评价输出契约

每次评测输出标准 JSON，至少包含：

```json
{
  "task_id": "A03",
  "split": "test",
  "benchmark_version": "v1.0",
  "evaluability": "ready_or_not_evaluable",
  "strict_pass": null,
  "stage_pass": {
    "configuration": null,
    "mesh": null,
    "execution": null,
    "output": null,
    "physical": null,
    "gold_numeric": null
  },
  "gold_metrics": {},
  "experiment_metrics": {},
  "per_sensor_metrics": [],
  "missing_metrics": [],
  "failure_reasons": [],
  "evidence_paths": [],
  "reference_hashes": {},
  "evaluator_version": null
}
```

这里的 `null` 不是通过。正式被评测运行应填真实的 `true/false`，未就绪则给出机器可读的 reason code。

---

## 9. 自动评测器的实现范围与测试要求

### 9.1 必须提供的能力

1. **Manifest validation**：检查 30 题结构、JSON/YAML Schema、必填字段和可选字段、物理量单位。
2. **Source verification**：核对链接/DOI/commit/哈希与许可，不把链接状态等同科学可复现性。
3. **Split audit**：核对 6/24、Basic 20/Advanced 10、母案例不拆分、来源/实验资产不泄漏。
4. **Input staging**：Basic 复制母案例；Advanced 建立空白目录并只提供合法资料；保持参考数据私有。
5. **Configuration & geometry checks**：不是简单 ROUGE 文字比对；重点是内容可解析、字段语义和坐标约束。
6. **Solver execution checks**：综合进程退出码、日志、最终物理时刻、实际输出时序及错误类别验证完成。
7. **Numerical/experimental metrics**：可读取探针/数值 CSV，并在预先指定的空间/时间网格进行比较；保存中间对齐数据。
8. **Score aggregation**：Dev/Test 分开，Basic/Advanced 分开，支持 balanced aggregate 和按来源族聚合。
9. **Status and diagnostics**：明确 `ready / pending_gold / invalid_reference / agent_failure / success`；输出可解释错误信息。
10. **Documentation**：可复现安装依赖、任务构造、参考数据下载、评分步骤及局限。

### 9.2 建议 CLI（名称可按代码框架适配）

```bash
python -m benchmark.evaluator.cli validate-manifest --all
python -m benchmark.evaluator.cli audit-splits
python -m benchmark.evaluator.cli audit-sources --online
python -m benchmark.evaluator.cli check-reference --task A03
python -m benchmark.evaluator.cli score --task A03 --run-dir /path/to/run --out /path/to/result.json
python -m pytest benchmark/tests -q
```

- **默认只读/干运行**。不要默认启动 30 个重型 blastFoam 求解，也不要默认触发模型 API。
- 如实现 `run-case`/`gold-check`，必须需要显式参数与受控工作目录，支持超时及资源限制；不能对原始目录做不可逆清理。

### 9.3 必须包含的正负单元测试

使用明确的 **synthetic fixtures** 测试评分器本身，至少覆盖：

- 正常配置、必需配置文件缺失、关键参数值错误、字典语法错误。
- 求解器退出码 0 但没到要求的物理时间；状态 JSON 报成功但日志真实失败。
- 测点文件缺失、列名不匹配、采样时间窗口不完整、无数据、NaN/Inf。
- 不同网格下的空间采样/插值；时轴采样率不同、触发时间偏移、越界插值。
- 参考基准 NMSE 为 0、已知非零、近零分母、绝对误差降级策略。
- 一个/多个测点的 Peak APE/MAPE、参考峰值为零时拒算；压力曲线零超压段的 NRMSE。
- 冲量积分区间不完整时不产生假冲量值；到达时间检测阈值及未检出处理。
- 测点坐标/静压-总压/绝对-超压定义不一致时拒绝进行实验误差比较。
- `ready` 与 `pending_gold` 在汇总分母中行为不同。
- Basic 同母案例跨 Dev/Test、同实验资产跨 split 等泄漏检测。

**所有 synthetic 用例应在 README 和文件头明确标注**；不得作为论文或实际仿真成绩。

---

## 10. 推荐实施顺序（这是依赖顺序，不改变已经一次性确定的总方案）

完成以下工作，缺少真实环境时仍要交付可执行的代码、规范和未完成项，不要只回复“建议”。

### P0 — 仓库与环境盘点

- 查看现有目录、安装脚本、当前 blastFoam/OpenFOAM 版本、是否已有 Benchmark 脚本、参考基准 输出及数据。
- 核验已有旧 3 案例轻量回归、130 条配置修改数据与新 30 题是否重复。**旧数据保留为历史/辅助资产，不自动合并到新 30 题。**
- 写出 `docs/benchmark_status.md` 的起始状态，并列出可以复用的资产。

### P1 — 文献与公开案例来源核查

- 阅读 FoamBench 论文及官方代码，核实其评分方案与任务分层。
- 逐个核验 10 个 Basic 母案例的上游路径/工程版本与可派生性。
- 逐个核验 10 个 Advanced 场景的原始论文、几何资料、数值表格、原始数据与下载许可。
- 建立 source registry；不能确认的就记录明确缺口，**不要因为一个媒体演示视频存在就宣布其原始数据可下载**。

### P2 — 30 题 Manifest 与完整 Task Catalog

- 建好 **30 份**有独立 ID 的任务 Manifest，按来源信息填写题面、场景标签、变动点、输入条件、输出、参考基准 计划和相关检查项。
- 把 `O/V/D` 类别、来源资产归属、允许的输入资料写清楚。
- 落实 Dev/Test 分配与 leakage audit。若需要移动题目，记录旧/新 split 和理由。

### P3 — 参考基准与实验数据管理框架

- 建立 参考基准 manifest 模板、人工参考工程记录、原始/处理后实验数据记录和测点映射。
- 对实际可取得的公开数据完成许可允许范围内的下载、读取、样例解析和数据质量审查。对数据量较大的来源，优先建立可复现下载脚本及 checksum 清单。
- 如具备可运行的环境并且合理安全，验证**已有**参考案例；否则不要伪造 参考基准，记录 `pending_gold`。

### P4 — 独立评分器、公式及测试

- 实现 `C/M/E/O/P/N` 检查；实现 NMSE、Peak APE/MAPE、Pressure NRMSE、Arrival MAE、Positive Impulse APE/MAPE。
- 编写独立的 `StrictPass` 和适用性逻辑，尤其正确区分“Agent 失败”和“基准参考未就绪”。
- 实现上述单元测试，产生正确的通过/失败诊断和可追溯结构化 JSON。

### P5 — 文档与验收

- 自动导出 30 题清单、来源核验状态、参考数据等级和覆盖矩阵。
- README 写清楚如何新增任务、如何验证来源、如何划分、如何评价**已存在的仿真输出目录**。
- 输出尚未准备好的 参考基准 与未能获得的原始实验数据列表，以明确剩余工作量。

> **本次任务到此为止**：不要继续执行单 Agent vs 多 Agent 比赛、改动 Agent Prompt、统计模型成功率、开展消融或重写毕业论文第 3 章。

---

## 11. 最终交付物与验收清单

### 11.1 必须交付的文件

- [ ] `benchmark/README.md`：可执行的使用和验证说明。
- [ ] 30 份 `task.yaml`：20 Basic + 10 Advanced，任务 ID 唯一、语义具体、状态真实。
- [ ] 10 个 Basic 母案例的来源清单与路径/版本/状态。
- [ ] `splits/dev.txt`（6）、`splits/test.txt`（24），以及自动泄漏审计。
- [ ] `sources/registry.yaml`：论文、数据集、开源案例及许可与可用性。
- [ ] 完整 Reference 管理约定；已有数据则实际存档，缺失则 `pending_gold`。
- [ ] 独立 evaluator 及 CLI，支持给定任务 + 仿真运行输出进行评分。
- [ ] 数值误差计算单元测试，尤其 MAPE 近零分母和时间轴问题。
- [ ] 自动汇总的场景/指标覆盖矩阵。
- [ ] `docs/benchmark_status.md` 与 `docs/outstanding_issues.md`：完成项、阻塞项、证据、剩余工作和准确的 ready 数量。

### 11.2 客观验收门槛

**静态/代码层面的验收**：

1. `task count=30; Basic=20; Advanced=10; parent_basic=10; variants_per_parent=2; Dev=6; Test=24`。
2. 不存在任务 ID 重复、母案例跨 split、未记录的来源族泄漏。
3. 文献来源有真实链接和访问记录，原始实验数据、表格和图像数据没有被混淆。
4. 单元测试能够对**正确与故意错误的合成输出**产生预期结果。
5. 未准备好的任务不能被错误算作已通过、已完成 参考基准 或已有实验误差。

**正式 `ready` 的额外验收**：

1. 能从冻结输入启动案例，完成对应的参考求解与后处理。
2. 参考基准 求解记录与输出文件真实存在，哈希可追溯。
3. 每个被用来评分的字段/测点/时间窗都具有一致的物理定义。
4. 对 参考基准 自身评分，应该按已冻结的契约通过（不是通过放宽标准硬凑）。
5. 故意篡改配置、压力输出或求解时间，评分器可以拒绝。

只满足静态清单不等于“30 道正式 Benchmark 已完成”。最终状态必须分开报告：`planned / source_verified / ready / blocked`。

### 11.3 Codex 最终工作汇报格式

在完成本次工作时，按下列顺序向用户汇报：

1. **已创建/修改的文件路径**及功能，说明是否触及原有工程文件。
2. **30 题总表**：每题 Basic/Advanced、Dev/Test、来源、参考基准、实验数据可用性、`status`。
3. **确实查到的公开资料**（DOI/URL、数据类型、许可、测点信息等）与**未查到的资料**。
4. **评分器支持的指标与公式**，自动化检查覆盖范围。
5. **实际运行过的测试命令及结果**；若没有 blastFoam 环境，明确说明只通过了静态/合成数据测试。
6. **Blocked/待处理事项清单**，按缺少实验数据、缺少几何、缺少版本兼容、缺少参考基准或计算资源区分。
7. 不生成任何没有实际运行依据的成绩、误差曲线或论文结论。

---

## 12. 优先使用的公开资料链接（需由 Codex 进一步逐项核验）

### A. Benchmark 与数据划分

1. **CFDLLMBench / FoamBench（官方）**：https://github.com/NLR-Theseus/cfdllmbench
2. **CFDLLMBench 论文**：https://openreview.net/forum?id=kTcH1MnkjY
3. **AgentBench Dev/Test（THUDM 官方）**：https://github.com/THUDM/AgentBench

### B. blastFoam 官方源码与验证资料

4. **blastFoam 官方仓库**：https://github.com/synthetik-technologies/blastfoam
5. **blastFoam 文档与验证页面**：https://www.blastfoam.org/documentation/
6. **blastFoam User Guide**：https://www.blastfoam.org/static/blastFoam_User_Guide-c09d6c02353f2ecaf5d0aa59616990e5.pdf
7. **blastFoam Examples 汇总**：https://www.blastfoam.org/examples/
8. **RECONASS 全尺度爆炸说明**：https://www.blastfoam.org/examples/reconass-explosive-test.md/

### C. 独立爆炸物理实验与验证

9. **Kristoffersen et al. (2024), Semi-confined blast loading: experiments and simulations of internal detonations**：https://doi.org/10.1007/s00193-024-01161-w
10. **Kristoffersen & Hauge, Mendeley 原始压力记录（V2）**：https://data.mendeley.com/datasets/zv7y78twd9/2 （DOI: `10.17632/zv7y78twd9.2`；页面明确为原始记录、CC BY 4.0）
11. **Gajewski & Sielicki (2020), Experimental study of blast loading behind a building corner**：https://doi.org/10.1007/s00193-020-00936-1
12. **Gavart et al. (2023), A two-scale approach ... around a hemicylindrical obstacle**：https://doi.org/10.1007/s00193-023-01135-4
13. **Fouchier et al. (2017), Experimental investigation of blast wave propagation in an urban environment**：https://doi.org/10.1016/j.jlp.2017.06.021
14. **Johansson et al. (2007), Explosion at an intersection in an Urban Environment – Experiments and analyses**：https://research.chalmers.se/publication/203342
15. **Brittle (2004), Blast Propagation in a Geometrically Complex Urban Environment**：https://core.ac.uk/download/pdf/155787692.pdf （请核查学位论文的**实际题名、学位类型、出版单位、是否可访问**；不要仅依据二手引文确认）
16. **blastFoam Cityscape Explosive Modeling & Validation 复现介绍**：https://www.linkedin.com/pulse/blastfoam-cityscape-explosive-modeling- （二手技术介绍，**不能**替代原始实验数据来源）
17. **Xiao et al. (2021), Investigations of blast loads on a two-storeyed building with a gable roof: Full-scale experiments and numerical study**：https://doi.org/10.1016/j.jobe.2021.103111
18. **Beyer (1986), Blast Loads Behind Vertical Walls**：在 blastFoam 文档中引用；进一步找报告原文、报告号 `AD-A181 274`，核查可获得的数字化结果。
19. **Joachim et al. (1999), Airblast Effects Research: Small-Scale Experiments and Calculations**：在 blastFoam 官方 ERDC 验证中引用；核查 DTIC/ERDC 报告、可用测点与波形数据。

### 使用这些链接的强制规则

- 打开原始论文/数据页面核对 DOI、作者、题名与**数据内容**，不允许只看搜索摘要。
- 记录是否开放原始数据、仅给表格、仅给图或只是演示截图，避免误报。
- 对源码链接记录仓库 commit；不同版本的 `phaseProperties`、求解器及网格工具不一定兼容。
- 下载文件必须记录许可与 SHA256；没有分发权限时只记录外部引用和获取方法。
- 必要时继续检索更高质量的独立实验数据，但新增材料原则上应**丰富上述 30 题的参考与评分质量**，而不是自行扩到 40 或 50 题。

---

## 13. 一句话验收目标

**交付一个结构完整、来源可追溯、划分严格、30 题全部明确登记、能够独立验证真实 blastFoam 工程输出并对公开爆炸实验计算有效数值误差的 Benchmark 工程；所有未核实或未运行的资产必须诚实标记，绝不以假 参考基准、假日志或假评分填充完成度。**
