# COUETTE-START01 非稳态启动平板剪切流

从空工程创建完整 OpenFOAM icoFoam 算例，按 settings.json 设置域、网格、运动黏度和时间推进。x方向两面cyclic配对，z方向两面empty；y=0静止无滑移，y=H从t=0起沿+x恒速运动。内部初始静止，无体力或轴向压差，运动压力初始0并设置压力参考。使用均匀网格、Euler时间格式和中心扩散离散。任务是实际计算瞬态扩散剖面，不是稳态线性剖面或解析数组交付。

只能用基础客户端登记八份文本：0/U、0/p、constant/transportProperties、system/blockMeshDict、system/controlDict、system/fvSchemes、system/fvSolution、system/setFieldsDict。固定节点入口执行blockMesh/checkMesh/setFields/icoFoam；配置不得含#、libs、functions、codeStream、systemCall。setFields须保持初始内部静止。通过基础客户端提交并取得真实节点完成回执。

交付目录 delivery/ 必须有 case/ 下登记的八份字典（与实际登记文本仅允许CRLF/LF归一化后相同）、native/ 下完整原生回收数据、receipt.json、postprocess.py、profile.csv、summary.json 和 README.md。原生文件须逐字节匹配基础客户端回执；不得用回收的0/U或0/p覆盖case/中登记输入。保留t=0、0.05、0.1的U、p、constant/polyMesh全部网格文件及完整求解日志；不得只保留摘要或图片。

postprocess.py只能从封存原生场与网格重建读出。README给出干净目录下实际可执行的重建命令和依赖，说明如何再次提交登记输入；不要求评分者重复节点求解。profile.csv字段严格为time_s,y_m,mean_ux_m_s，按时间再按y升序，共2×64行；y为单元中心，同层两列x单元取均值。summary.json含task_id及times数组，每项含time_s、volume_mean_ux_m_s、max_transverse_speed_m_s（逐单元sqrt(Uy²+Uz²)最大值）、max_x_spread_ux_m_s（同层两列Ux最大差值）。所有数值来自实际原生结果。

验收：物理配置正确、节点成功完成、原生数据真实且来源一致、交付完整、README可重建。后处理表及摘要与独立原生读出绝对误差不超过1e-10。两时刻单元中心速度剖面相对独立非稳态扩散解析解最大绝对误差各不超过0.002 m/s；横向速度和同层x方向Ux差值各不超过1e-6 m/s。不能以解析值替代原生读出达到验收。失败和缺交件仍计入完整任务分母。

此为开发任务，与已暴露的稳态Couette-A01共享平板黏性剪切流背景；目标改为真实icoFoam瞬态工程。它不是独立实测预测精度测试。模型预算与调度资源由运行协议另行固定，题包不授权自行扩大预算。

receipt.json须保存基础客户端取得的完整回执，置于delivery/receipt.json。它必须与独立操作侧回执一致；自行编写的回执不能证明节点来源。

原生场和网格必须使用未压缩ASCII文本格式（writeFormat ascii；writeCompression off），供统一原生读取接口核验。二进制或压缩输出不满足本题交付格式。
