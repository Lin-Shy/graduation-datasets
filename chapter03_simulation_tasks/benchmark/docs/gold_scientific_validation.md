# 参考基准 科学验证（2026-10-27）

独立重算：完整原任务候选 **22/30**，科学复核就绪 **0/30**，正式科学批准仍无。逐项证据见[重算执行记录](../references/review/round6/gold-recount.json)、[源质量/能量](../references/review/round6/source-mass-energy/index.json)、[全部保存场温度](../references/review/round6/temperature/index.json)。

公共路径的直接证据已闭合到面/单元/守恒场：26.4ns，B02-1单元3347的C4质量分数约99.78%。面9674的两侧lambda为0.000319和1，有符号通量约5.99754与−5.99963m³/s，净量约−0.00208968m³/s；Kurganov插值得到面lambda≈2870.155。相质量通量相乘后，六面通量重建出原生激活散度约−1.26332353016×10¹¹kg/(m³·s)，与记录值一致。单元lambda在输运中越过1后被限回1，而该单元的输运前化学反应率为0。

随后产品EOS零温冷能对应焓约2.3598MJ/kg，高于当时约0.2276MJ/kg焓；THE直接求出约−1524.6K。原生TLow=0分支重置焓，首次3个单元增加约332029J内能。`compressibleBlastSystem::decode`将修正后的e写回rhoE。这是有质量、影响EOS和流场的混合热力学问题；初始混合温度为正，不能归为不活跃相显示或仅文件初始化问题。

完整1.5ms记录对照与原B02-1的89个共同输出文件逐字节一致。只关闭焓重置的非物理因果对照，三点峰值变化47.25%/59.77%/48.49%，正冲量变化60.34%/30.86%/4.63%。因此该路径影响压力参考基准。该对照仍有负温/零温，不是修复。原生每次corrector内能修正的未加RK权重合计约7.94MJ，不能当作净物理能量增量；原生五步守恒场则直接记录了不同版本的总能量差。

独立上风诊断仅改变激活输运离散，前五步最低温约253.735K、焓重置为0；没有提高TLow、裁剪输出或放宽条件。它尚未完成原窗口、网格/时间步/边界及EOS适用性验证，未获采用。公共路径涉及21个已有输入任务，其中20个已有完整候选；直接短时0K证据覆盖10个优先Basic变体，不能声称其余全部任务均已实测同一异常。

高温仍作为真实混合场证据保留：B04/B05/B06-1/B10等需结合逐单元密度、相质量分数与内能判断。B10-1保存场最高127687K；原3ms窗口仍未完成，且材料EOS温度有效范围未建立。后态满足JWL热量恒等式不能证明前态可接受，也不能证明科学有效。

原16/40项优先Basic完整验证及全部比较保留。B02-1空间峰差约8.60%/20.99%/10.55%；B04-1外移边界后P2/P3峰差约97.83%/84.74%；B05-1空间峰差约41.21%/9.59%/59.40%；B08-1空间峰差约15.46%/36.93%/4.44%。这些是观测差异，不是已接受的误差限。剩余23项未派发、B04-1空间算例到1.438/1.5ms即预算结束；其未完成部分不能计为验证通过。

B03已新增各自真实网格上的闭合异常单元、组成、体积和质量定位；静态对照仍失败，AMR不是必要条件。A01/A10/B01空间问题及B10热点均未用改配置冒充解除。楔形A03/B07质量同时保留有限体积扇区、360/角度缩放与轴对称旋转定义，避免把扇区质量误当完整装药。

可复现分析：
```powershell
python tools/round6_recount_gold.py
python tools/round6_analyze_thermal_controls.py
python tools/round6_analyze_transport.py
python tools/round6_temperature_inventory.py
python tools/round6_source_mass_energy.py
python tools/round6_b03_localize.py
python tools/round6_analyze_surface_mapping.py
python tools/round6_check_temperature_policy.py
python tools/write_round6_report.py
```

构建/部署脚本拒绝覆盖既有组号；重建受控计算须采用新的明确版本目录。全套原输入、方法拦截源码、编译记录、环境、原生场和压力测点均在round6证据中。没有Agent或论文结果生成。
