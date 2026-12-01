# CAVITY-MOD-05 双臂独立验收

2026-11-22。严格完整交付为 **general 0/1、professional 1/1**，全部尝试保留分母。general仅交后处理脚本且遭接口中断；professional必需交件齐备、输入身份和README重建通过。该差异不是排除基础设施影响后的净系统收益，也不能独立归因于新客户端。

professional的八份case输入与登记JSON文本归一换行后逐字节相同，33份native文件匹配节点回收与回执；receipt.input_sha256匹配登记JSON整体。轨迹第20步明确从request.json保存输入，与native保持不同来源。作业9263900成功，324单元、20步至0.03秒。独立最大内部速度0.28775188891858966 m/s，平均运动学压力0.013665640653459087 m²/s²，均满足冻结容差。审阅脚本后按README命令在干净临时目录重放，summary.json逐字节一致。

附加说明分开记录：README的722点、1332面、612内部面、324单元正确；末步Courant为0.01891011487/0.07753845349，0.0189/0.0775舍入正确。登记初始场本来已有boundaryField，不能把节点写回描述为补上原先不存在的边界字段；初始“全场U=0”应限定内部，顶盖边界非零。单点pRefValue=0不保证空间均压为零，“均压接近零与参考一致”没有该因果依据。脚本uniform分支只返回一项，不能推广为一般网格单元计数器；本次非均匀终场未触发。以上不改变本次核心验收通过。

general详见CAVITY_CONTRACT_GENERAL_REVIEW.md：节点9263254成功，但交件仅postprocess.py；独立诊断在补充节点原生数据的临时环境中仍发生网格解析IndexError，该诊断不补交。最后一次上游交互记为RemoteDisconnected、usage未知，本地网关统一包装429/RATE_LIMIT；不是已确认的上游限流。不能把这一中断下的未完成交件全部归因于模型或公开契约。

总72请求，已报告1,357,329 tokens；general39条settled加1条unknown，professional32条全部settled。真实总tokens未知，金额未知。2个节点作业共17秒；未使用28次预算不调剂、不续跑。

两臂实际读取了公开TASK和客户端。general collect三次（两次pending、一次collected），professional两次。professional只观察到第5步列出自身父目录名称，未观察父目录文件内容或其他臂/历史评分读取；general有环境枚举。均无本地求解调用。可见轨迹不证明操作系统完整隔离。

该批是公开契约一致后、固定general先professional顺序、同一已暴露方腔族的整体系统开发比较；不是未见泛化或客户端单因素试验。已核验两份封存ZIP，最终研究索引待生成后绑定。维护侧零实验模型调用、零节点作业，未修复模型交件或重算历史批成绩。

机器汇总cavity-contract-summary.json；逐臂audit.json、execution-audit.json，以及professional-extra-claims.json分别记录核心、轨迹和附加陈述。
