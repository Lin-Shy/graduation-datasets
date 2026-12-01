# 封存交件独立评分入口

只对封存交件工作。`score_delivery.py --submission submission.zip --archive collected.tar --registered registered.json --receipt operator-receipt.json --review independent-review.json --output grade.json`。

registered.json为研究操作侧保留的八路径到登记文本映射，不从交件自报恢复。receipt为基础客户端对应的操作侧回执，含archive_sha256、job_id、scheduler、exit_code、files。archive为操作侧直接回收原件。review只能由独立维护侧在完成下述审查后生成，不能采用受测系统自报。

- configuration_pass：核对实际登记输入与原生网格，确认公开域、均匀网格、周期/empty/壁面条件、黏度、初态、无体力/压差、Euler及中心扩散、时间与输出。不得要求与维护fixture逐字节相同；输入身份只比较本次实际登记文本。
- native_pipeline_pass：独立核对真实调度终态、作业身份、pipeline.exit、checkMesh和100步求解日志、两输出时刻、回收归档及实际登记来源。不得只相信交件receipt。
- source_reads_native_not_analytic：审查postprocess.py及其所需文件，确认只读取实际原生输出，不求解、不用解析参考替换输出、不读取维护材料或联网。脚本若有问题保留交件，不替受测系统修复。
- readme_command_reviewed、clean_replay_pass：在新临时目录复制封存原生材料和所需已审查脚本，按README实际命令重建profile.csv、summary.json，调用grade.compare_outputs与独立原生读出比较。记录实际命令、退出码、stdout/stderr、产物哈希；不可把Mock门槛值当实际重建记录。

review同时绑定submission_sha256和postprocess_sha256。未完成任何门槛不得置true。源代码审查后才执行后处理；禁止本机数值推进和网格工具。脚本实际重建记录是独立评测证据，不进入公开包。无模型交件时不存在实际agent重建通过，维护READY只指任务及评分准备就绪。

归档篡改测试用临时合成交件与Mock review，仅验证拒收门槛，不构成实际agent得分。冻结测试结果分别是offline-checks-6d5e86ee1a14.json（11反例）及archived-checks.json（18反例）。旧offline-checks.json保留早期检查身份；当前文件由READY哈希确定。
