# 素材与入题判断 · 2026-11-18

| 来源家族与代表材料 | 工程起点／证据 | 入题判断与缺口 |
|---|---|---|
| blastFoam 单相表格 EOS 激波管 | A；原始字典、运行入口、作者实跑说明、三幅终态图 | 可直接出题 A01；上游报告单核约 10 s，本机未复跑。新要求增加 10 ms 交付。 |
| Lai 2018 多分散相／blastFoam 重建 | B；README 指向研究，说明重建、图读限制、500 单元实跑及约 3 min；场字典及历史图可核 | 可直接出题 B01。工程发布者为软件维护者；论文作者原始工程未知。尚缺能支持 150 μs 预测精度的独立数据。 |
| Kahali 2020 管内外测量背景／研究者理想化校验 | C；本地论文第 1 页可查，刚壁管新工况由题面完整给定 | 可直接出题 C01。工程自建，误差仅针对理想模型。实际装置校准缺仪器数据。 |
| C3-DEV-FF-001／本地自拟自由场 | 旧 B01-2 的开发派生，已有公开包、私有验收与实际失败记录 | 目前只作失败证据素材；其原始日志出现非正温度，不能当作已完成闭环验证的母例。[原交付](../benchmark/development_samples/b01_2_e2e_20261102/README.md) |

A/B 同用一个软件发布家族；B 有另一个公开研究来源，C 背景家族独立。三题是三种工程起点，不能作为三个独立软件项目统计。A/B 输入曾作为本地第 2 章语料及第 3 章公共教程资源；具体受测系统是否读过这两个子目录未知。C 是新编理想化题，其背景材料已在本机归档，先前模型是否读过未知。两种教程代码的再分发依据为 benchmark/sources/registry.yaml 中 blastfoam 项；已逐文件比对已归档上游树中的路径和 blob 身份（允许检出换行差异），附上游授权文件。论文可通过 DOI 查阅；发放包未复制论文或论文图件。

## 已审核场景的处理

下表只把已批准的运行当作历史证据。若改写成开发题，宜先做测量或交付物核查；需另审具体公共输入、再分发范围及变更验收。各行的原件链接可追到批复和对应作业；开发暴露至少包括研究者审核。具体模型是否曾见过相应材料，除特别注明外均未知。

| 场景 | 来源家族 | 证据与暴露 | 适用方向、判断与尚缺项 |
|---|---|---|---|
| [S01 200 mm钢筒爆炸](../benchmark/approved/S01.md) | Kristoffersen 2024 | 已审核；作业 见批复与运行收据 | B 候选；需整理；先隔离审核数据，核准公开输入的许可证 |
| [S02 400 mm钢管PIPE99](../benchmark/approved/S02.md) | Kristoffersen 2024 | 已审核；作业 8943527 | B 候选；需整理；核清与 S01 的试次差异及可派发工程 |
| [S04 有限刚性转角](../benchmark/approved/S04.md) | Gabriel 2023 | 已审核；作业 8980940 | B 候选；需整理；确认获批续算能否从空目录重建，核对起点归属 |
| [S05 MSB450位置IV](../benchmark/approved/S05.md) | Johansson / MSB450 | 已审核；作业 8963364 | B 候选；需整理；把获批测点和可用窗口从其余观测中区分 |
| [S06 开放T形街口](../benchmark/approved/S06.md) | Fouchier 2020 | 已审核；作业 8991717 | B 候选；目前只作素材；限定测量核查范围和原始测点资料权限 |
| [S07 有端墙的复杂街区](../benchmark/approved/S07.md) | Brittle / Rose | 已审核；作业 8991098 | B 候选；目前只作素材；需划清获批版本及公共材料权属 |
| [S10 RP80自由场](../benchmark/approved/S10.md) | Fouchier 2020 | 已审核；作业 8953576 | B 候选；需整理；已有试点输入和假模型演练，须另立开发变更及保留项 |
| [S11 无侧墙直街](../benchmark/approved/S11.md) | Fouchier 2020 | 已审核；作业 8976290 | B 候选；目前只作素材；需绑定题面、基线和固定测量范围 |
| [S12 1 kg TNT自由场](../benchmark/approved/S12.md) | Van Dorsselaer 2018 | 已审核；作业 8941511 | B 候选；需整理；已有冻结任务和假模型演练，先核实变更所需数据权利 |

九个场景按上述归并为六个来源家族。另有 S03（Gavart/IRSN）、S08（Beyer）、S09（Joachim/ERDC）和 S13（Fouchier）在历史 13 场景总表；四者目前只作素材，未进入九项人工入选清单，缺适用于新变更任务的审核与发放边界。原模型开发暴露未知。[历史清单](../benchmark/docs/first_release_scene_inventory_20261107.md)

## 旧任务书逐项索引

沿用旧任务 ID 与 source_family_id。所有列出的旧题书均只作素材；旧分类和 split 是当时记录。它们可供 B/C 候选梳理，单靠任务描述尚不能确认本次所需的公开研究来源、可派发且已核验的起始工程、变更验收或独立精度依据。旧题均在本地可开发；B01-2 有实际开发记录，其他逐题模型暴露未知。

| 旧题书 | 家族 | 原任务名称 |
|---|---|---|
| [A01](../benchmark/tasks/A01/task.yaml) | author-c4-cartesian-20261022 | 双箱体或双建筑障碍物爆炸 |
| [A02](../benchmark/tasks/A02/task.yaml) | gavart-hemicylinder | 半圆柱障碍物冲击波反射与绕射 |
| [A03](../benchmark/tasks/A03/task.yaml) | kristoffersen-cylinder | 半受限钢筒内部爆炸 |
| [A04](../benchmark/tasks/A04/task.yaml) | gajewski-corner | 直角建筑转角后方爆炸载荷 |
| [A05](../benchmark/tasks/A05/task.yaml) | johansson-intersection | 1:5 缩尺城市十字路口爆炸 |
| [A06](../benchmark/tasks/A06/task.yaml) | fouchier-urban | 1:200 缩尺 T 型街口爆炸 |
| [A07](../benchmark/tasks/A07/task.yaml) | brittle-city | 1:50 缩尺复杂城市街区爆炸 |
| [A08](../benchmark/tasks/A08/task.yaml) | reconass-fullscale | RECONASS 全尺度建筑外部爆炸 |
| [A09](../benchmark/tasks/A09/task.yaml) | xiao-gable | 两层坡屋顶建筑爆炸载荷 |
| [A10](../benchmark/tasks/A10/task.yaml) | author-c4-cartesian-20261022 | 地下双腔室连通通道爆炸 |
| [B01-1](../benchmark/tasks/B01-1/task.yaml) | author-c4-cartesian-20261022 | 自由场单爆源：改变爆源区域尺度 |
| [B01-2](../benchmark/tasks/B01-2/task.yaml) | author-c4-cartesian-20261022 | 自由场单爆源：改变爆源空间位置并更新观测测点 |
| [B02-1](../benchmark/tasks/B02-1/task.yaml) | author-c4-cartesian-20261022 | 近地面空气爆炸：改变爆源离地高度 |
| [B02-2](../benchmark/tasks/B02-2/task.yaml) | author-c4-cartesian-20261022 | 近地面空气爆炸：改变爆源相对地面和测点的位置关系 |
| [B03-1](../benchmark/tasks/B03-1/task.yaml) | two-charge | 双装药多相爆轰：改变两个装药区的几何相对关系 |
| [B03-2](../benchmark/tasks/B03-2/task.yaml) | two-charge | 双装药多相爆轰：改变第二装药激活或起爆模型目标配置 |
| [B04-1](../benchmark/tasks/B04-1/task.yaml) | author-c4-cartesian-20261022 | 竖直防护墙后爆炸载荷：改变防护墙高度 |
| [B04-2](../benchmark/tasks/B04-2/task.yaml) | author-c4-cartesian-20261022 | 竖直防护墙后爆炸载荷：改变爆源与墙体相对距离 |
| [B05-1](../benchmark/tasks/B05-1/task.yaml) | author-c4-cartesian-20261022 | 单体建筑外部爆炸：改变建筑高度 |
| [B05-2](../benchmark/tasks/B05-2/task.yaml) | author-c4-cartesian-20261022 | 单体建筑外部爆炸：改变建筑与爆源相对位置 |
| [B06-1](../benchmark/tasks/B06-1/task.yaml) | author-c4-cartesian-20261022 | 建筑群外部爆炸：改变建筑间距 |
| [B06-2](../benchmark/tasks/B06-2/task.yaml) | author-c4-cartesian-20261022 | 建筑群外部爆炸：改变建筑布局与对应观测要求 |
| [B07-1](../benchmark/tasks/B07-1/task.yaml) | erdc | ERDC 内部空气爆炸：改变内部爆源位置 |
| [B07-2](../benchmark/tasks/B07-2/task.yaml) | erdc | ERDC 内部空气爆炸：改变内部通道或开口几何参数 |
| [B08-1](../benchmark/tasks/B08-1/task.yaml) | author-c4-cartesian-20261022 | 城市直街爆炸：改变街道宽度 |
| [B08-2](../benchmark/tasks/B08-2/task.yaml) | author-c4-cartesian-20261022 | 城市直街爆炸：改变两侧建筑高度 |
| [B09-1](../benchmark/tasks/B09-1/task.yaml) | author-c4-cartesian-20261022 | 通风受限房间爆炸：改变通风开口面积 |
| [B09-2](../benchmark/tasks/B09-2/task.yaml) | author-c4-cartesian-20261022 | 通风受限房间爆炸：改变室内爆源位置 |
| [B10-1](../benchmark/tasks/B10-1/task.yaml) | author-c4-cartesian-20261022 | 双防护墙爆炸：改变两墙间距 |
| [B10-2](../benchmark/tasks/B10-2/task.yaml) | author-c4-cartesian-20261022 | 双防护墙爆炸：改变爆源相对双墙位置 |
