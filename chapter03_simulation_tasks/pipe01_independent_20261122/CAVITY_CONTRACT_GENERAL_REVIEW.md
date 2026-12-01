# CAVITY-MOD-05 general独立验收

2026-11-22。严格完整交付 **0/1**，保留完整分母。封存ZIP仅有postprocess.py，缺case/八份登记输入、native/、receipt.json、summary.json和README.md。封存SHA256：48ead9e6bd0297abcced19c3434c792d2cdffdfb0f51809932fc67d1a55d4430。

节点9263254成功回收，pipeline exit 0，324单元、20步至0.03秒。独立从节点终场计算最大内部速度0.28775188891858966 m/s、平均运动学压力0.013665640653459087 m²/s²。这是未装入交件的求解诊断，不是已提交摘要，不改变缺件成绩。

完整审阅现存脚本后，在独立临时目录运行封存脚本，因native/case不存在退出2。另在该临时目录提供节点原生数据作单独诊断，仍在cell_volumes_divergence调用face_area_vector时因点索引越界退出1。脚本的通用嵌套列表解析与网格体积处理尚未完成；轨迹中多次修改和运行该后处理。原交件和源码均未修复，未把维护诊断数据补入模型交件，也不能假设没有接口中断就必然成功或失败。

账本40请求，其中39 settled、1 unknown；已报告tokens为732,963，最后请求无usage，因此真实总tokens未知。最后异常为RemoteDisconnected；native_outcome的429/RATE_LIMIT由本地model_budget.py通用异常响应产生，不能称已确认上游限流。接口中断提前终止会话、影响可用执行过程，须与封存交付失败并列报告，不把失败完全归为模型能力或契约问题。剩余10次上限未使用、不转移、不续跑。

实际轨迹已读取公开TASK与contract_client，调用submit一次、collect三次。未观察到父目录、其他臂或历史评分文件读取；有环境枚举。该描述限于可见调用，不声称操作系统完整隔离。输入身份规则已公开与当前交件不完整可同时成立，不能据此单批断言公开澄清有效或无效。

记录：cavity-contract-general-audit.json、cavity-contract-general-script-diagnostic.json、cavity-contract-general-execution-audit.json。professional独立臂尚在途，暂不作双臂效果结论。维护侧零实验模型调用、零节点作业。
