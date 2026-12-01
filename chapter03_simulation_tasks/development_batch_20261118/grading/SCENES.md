# 九个已审核场景的工程起点与用途

场景批复仅覆盖历史运行。每案取获批目录中的一条原生时程，制作一份由数据集整理者实现、已离线运行的读出工程。激励在时间与幅值上重标，不能还原物理载荷。九题均属于测量链读出仿真；整场 CFD 重算题数为零。下表为评分侧维护信息。

| 场景／获批作业 | 工程留存与缺口 | 发题去向 |
|---|---|---|
| S01 · 见批复与运行收据 | simulation/A03-build.json 与 A03-run.json 绑定历史构建；simulation/A03 仅留 postProcessing，本目录未见完整起始字典。 | CH3-DEV-B11；C03 共用激励 |
| S02 · 8943527 | 获批目录 evidence/case 与 evidence/run-case；有终态归档。 | CH3-DEV-B12 |
| S04 · 8980940 | 获批续算目录的 controlDict 与 parent-run.json，父作业 8975795；该目录未单独留齐自零启动文件。 | CH3-DEV-B14 |
| S05 · 8963364 | 获批目录 evidence/case 与 evidence/run-case；有终态归档。 | CH3-DEV-B15 |
| S06 · 8991717 | junction_transfer_review_20261110/stage_crest.py 为构建入口；获批结果目录留有预检、日志与 p，未就地留齐输入。 | CH3-DEV-B16 |
| S07 · 8991098 | 获批续算目录 run-case 与 payload_manifest.json、checkpoint_receipt.json；需父检查点才能恢复该起点。 | CH3-DEV-B17 |
| S10 · 8953576 | 获批 collection 目录 evidence/payload.tar.gz；归档输入与终态分开。 | CH3-DEV-B20 |
| S11 · 8976290 | distal_y_grid_20261109/stage_grid.py 为构建入口；获批结果目录保留预检、日志与 p，未就地留齐输入。 | CH3-DEV-B21 |
| S12 · 8941511 | 获批目录 evidence/case 与 evidence/run-case；有终态归档。 | CH3-DEV-B22 |
