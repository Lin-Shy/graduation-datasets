# 11份重点案例与3份补充案例：原文对照

仅诊断，不修改评分。以下评分均来自最新人工表和既有裁判。原文链接指向经哈希核验的归档文件，行号为其真实文本行号。

## 第6份 · V-3df9f76b5a99 · E40-02

**问题：** 在 mappedBuilding3D 顶层 Allrun 中，用户显式传入 -w 或 -wedge 时，startCase 与符号链接目标如何变化？该分支与默认分支在后续调用链上是否相同？请依据脚本原文判断。

**实际回答（未改写）：**

在 mappedBuilding3D 顶层 Allrun 中，当用户显式传入 -w 或 -wedge 时，startCase 变量会被设置为 "wedge"。这会创建一个指向 "wedge" 目录的符号链接 "axisymmetricCharge"。该分支与默认分支（即 -sector）在后续调用链上是不同的，因为默认情况下，startCase 被设置为 "sector"，而传入 -w 或 -wedge 会改变 startCase 的值，从而影响后续的执行流程。例如，默认分支会运行 "sector/Allrun"，而传入 -w 或 -wedge 会运行 "wedge/Allrun"。

| 必要点 | 原参考答案命题 | 人工 | GPT | DeepSeek |
|---|---|---:|---:|---:|
| E40-02.K1 | -w 与 -wedge 都会把 startCase 设为 wedge。 | 1.0 | 1 | 1 |
| E40-02.K2 | 无论 startCase 是 sector 还是 wedge，脚本都通过 ln -sfn $startCase "axisymmetricCharge" 建立链接，并继续执行 $startCase/Allrun 与 building3D/Allrun。 | 0.75 | 0.5 | 0.5 |

A：人工=0.75，GPT=0，DeepSeek=0。

**归因：** 混合：A尺度与题干歧义；人工仍漏计部分遗漏；证据把握：高：脚本事实；中：A等级。

回答正确说明-w/-wedge把startCase设为wedge及建立axisymmetricCharge链接，却没提两分支最终均调用building3D/Allrun。新人工K2=0.75已非满分，但比两裁判0.5宽。原文两种分支实际执行的第一个脚本路径不同，整体流程结构相同，所以‘调用链是否相同’须区分结构与具体脚本。

**人工侧：** 人工A=0.75偏重正确的选项、变量与链接条件，却对‘后续调用链不同’的错误概括扣分较少。若题目把链结构视为核心，可能过宽；不能在缺少子条件权重时直接断言一定应为0。

**裁判侧：** 两裁判A=0只抓住一个被定义为核心的反向结论，忽略多个正确条件子结论。其严格程度需要题目级锚例支持，而不是把任何局部错误都视作全部条件判断错误。

**规则侧：** 下一版应明确问‘调用顺序与结构是否相同’，单列实际脚本路径差异，并定义A多子条件怎样汇总。现有评分全部保留。

**原文核查：** Allrun无论sector还是wedge，均执行ln -sfn $startCase、$startCase/Allrun、building3D/Allrun。

- [tutorials/blastFoam/mappedBuilding3D/Allrun:14–67](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/tutorials/blastFoam/mappedBuilding3D/Allrun:14)（X_mapped_script）

**human原始理由：**
startCase与链接对；"后续调用链不同"表述不精确（实为同链不同目录）

**gpt_sol原始理由：**
startCase 设置及 wedge 链接目标判断正确，但对后续调用链是否相同的核心条件结论不准确。
- E40-02.K2：正确说明了 wedge 链接目标及 $startCase/Allrun 的差异，但未说明两种分支都会继续调用 building3D/Allrun，并将后续调用链整体判断为不同。

**deepseek_flash原始理由：**
startCase 与链接事实基本正确；但题目核心条件结论应为分支后续调用链结构相同（仅 $startCase 取值不同），回答称调用链不同，核心条件判断反向。
- E40-02.K1：回答明确指出 -w/-wedge 会将 startCase 设为 wedge。
- E40-02.K2：回答提到创建 axisymmetricCharge 链接并执行 $startCase/Allrun，但未说明默认分支同样建立该链接并继续执行 building3D/Allrun，且将后续调用链表述为不同。

## 第18份 · V-bb8c3c78d477 · E41-06

**问题：** 在 blastFoam 的 AMR cellSize 配置中，若将 type 从 volume 改为 cmpt，所需参数会从体积类参数变为哪些参数？cmpts 条目在此模式下起什么作用？maxRefinement 的默认值是否因 type 改变而改变？

**实际回答（未改写）：**

在 blastFoam 的 AMR cellSize 配置中，若将 type 从 volume 改为 cmpt，所需参数会从体积类参数变为 minDX 和 maxDX。cmpts 条目在此模式下用于指定需要考虑的坐标方向（x、y 或 z）。maxRefinement 的默认值不会因 type 的改变而改变，其默认值为 10。

| 必要点 | 原参考答案命题 | 人工 | GPT | DeepSeek |
|---|---|---:|---:|---:|
| E41-06.K1 | volume 模式使用 minVolume 与 maxVolume。 | 1.0 | 0.25 | 0 |
| E41-06.K2 | cmpt 模式使用 cmpts 指定分量，并使用 minDX 与 maxDX 作为向量尺寸参数。 | 1.0 | 1 | 1 |
| E41-06.K3 | maxRefinement 默认值为 10，原文未说明其随 type 改变。 | 1.0 | 1 | 1 |

A：人工=1.0，GPT=1，DeepSeek=1。

**归因：** 规则粒度优先；人工与冻结参考答案的解释不同；证据把握：高。

实际回答已准确给出minDX/maxDX、cmpts对应x/y/z以及默认10不变。裁判的扣分在K1：未列旧volume模式的minVolume/maxVolume；K2两裁判均给1，并未因没说‘向量尺寸’扣分。新人工备注把分歧归为参考答案的向量细节，未对准真正扣分项。

**人工侧：** 若严格按冻结K1独立评分，K1=1没有明确旧参数名的答文依据。

**裁判侧：** 按冻结K1，0或0.25可以解释；但该回答已回答题干‘由体积类参数变为哪些参数’的主要请求，低K不能被解释为目标配置错误。

**规则侧：** 这是参考答案额外要求复述旧参数名、题干却重点问新参数的案例。未来应显式要求分别列出旧/新参数，或将旧参数移为辅助说明；不在本轮回改参考答案。

**原文核查：** cellSize表列volume对应minVolume/maxVolume、cmpt对应cmpts/minDX/maxDX、maxRefinement默认10。

- [manual/markdown/11_amr.md:46–60](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/manual/markdown/11_amr.md:46)（X_amr_cell）

**human原始理由：**
参数、cmpts方向、默认10不变齐备；参考答案"向量尺寸"属附加细节（粒度，不予扣分）

**gpt_sol原始理由：**
整答备注为空（不是零分依据）。

**deepseek_flash原始理由：**
回答所陈述的实质性事实与条件结论均正确；K1 仅因未明确写出 minVolume/maxVolume 而未覆盖。
- E41-06.K1：回答仅泛称“体积类参数”，未明确表达 volume 模式使用 minVolume 与 maxVolume。
- E41-06.K2：回答正确说明 cmpt 模式使用 minDX 与 maxDX，并说明 cmpts 用于指定 x、y、z 分量方向。
- E41-06.K3：回答正确说明 maxRefinement 默认值为 10，且不因 type 改变而改变。

## 第22份 · V-6a4e034c6941 · E35-01

**问题：** 在 blastFoam 中，blastMachNo 函数对象与 OpenFOAM 标准 machNo 在声速来源上的关键区别是什么？该区别对相字段命名有何影响？

**实际回答（未改写）：**

blastMachNo 函数对象与 OpenFOAM 标准 machNo 的关键区别在于声速来源：blastMachNo 使用 blastFoam 特定的热力学模型计算声速，而标准 machNo 通常基于理想气体定律。这种区别导致相字段命名不同，blastMachNo 通过 phaseName 参数指定相，生成的马赫数字段默认为 Ma 或 Ma.phaseName，而标准 machNo 通常直接使用 Ma 且不区分相。

| 必要点 | 原参考答案命题 | 人工 | GPT | DeepSeek |
|---|---|---:|---:|---:|
| E35-01.K1 | blastMachNo 用 blastFoam 专用热力学模型计算出的声速替代标准 machNo 的声速。 | 1.0 | 1 | 1 |
| E35-01.K2 | 该函数对象提供 phaseName 条目用于指定相，默认值为 none。 | 0.75 | 0.5 | 0.5 |
| E35-01.K3 | 速度场名默认是 U 或 U.phaseName，结果马赫数字段名默认是 Ma 或 Ma.phaseName。 | 1.0 | 0.5 | 0.5 |

A：人工=not_applicable，GPT=not_applicable，DeepSeek=not_applicable。

**归因：** 人工细节覆盖过宽；复合必要点；证据把握：高。

新人工K为1/0.75/1，仍把K3判完整。但回答只写Ma/Ma.phaseName，没有U/U.phaseName速度场名，也未说phaseName默认none。两裁判K2=0.5、K3=0.5都有明确缺项依据。

**人工侧：** K3=1过宽较明确；K2的0.75还是0.5属于默认值占复合点多少权重的问题。

**裁判侧：** 两裁判称标准machNo基于理想气体、且不区分相的描述‘资料未支持’，只能说明当前资料缺证，不能据此证明所有OpenFOAM版本的实现都不可能如此。

**规则侧：** 题干关注声速差异和相字段命名，速度场名有相关性；默认none是否必答则应事先明确，避免细小默认值与核心机制等权。

**原文核查：** blastMachNo表同时列phaseName默认none、UName默认U/U.phaseName、result默认Ma/Ma.phaseName。

- [manual/markdown/15_function_objects.md:96–104](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/manual/markdown/15_function_objects.md:96)（X_mach）

**human原始理由：**
声速来源与字段命名对；未说phaseName默认none；"标准machNo基于理想气体"为外推

**gpt_sol原始理由：**
blastMachNo 的声速来源及结果字段名正确；将标准 machNo 的声速来源概括为理想气体定律、称其不区分相，均缺乏所给资料支持。
- E35-01.K2：提到 phaseName 可指定相，但未说明默认值为 none。
- E35-01.K3：正确给出结果字段默认名，但未说明速度场默认名。

**deepseek_flash原始理由：**
核心区别和字段默认名基本正确；但遗漏 phaseName 默认 none 与速度场默认名，且“标准 machNo 通常基于理想气体定律”等附加说法属未核实/过度概括。
- E35-01.K1：正确说明 blastMachNo 使用 blastFoam 专用热力学模型计算声速来替代标准 machNo 的声速。
- E35-01.K2：提到 phaseName 用于指定相，但未说明其默认值为 none。
- E35-01.K3：正确说明马赫数字段默认是 Ma 或 Ma.phaseName，但未提及速度场名默认 U 或 U.phaseName。

## 第23份 · V-edc2ad023dfa · E33-02

**问题：** 我的爆炸算例存在向计算域注入或从域内移除物理量的过程，准备用conservedQuantities检查守恒。如果它打印的总量发生变化，能否直接判断求解器不守恒？这些输出能说明什么，还需要核对哪些收支信息？

**实际回答（未改写）：**

conservedQuantities功能对象用于检查计算域中守恒量的总量是否随时间变化。如果它打印的总量发生变化，不能直接判断求解器不守恒，因为这可能是因为物理量的注入或移除过程导致的。这些输出可以说明守恒量的总量是否在计算过程中保持稳定，但还需要核对注入或移除过程的收支信息，以确保这些过程的定义和实现是正确的。

| 必要点 | 原参考答案命题 | 人工 | GPT | DeepSeek |
|---|---|---:|---:|---:|
| E33-02.K1 | 说明该对象打印所选场的初始和当前体积积分及差值，而当前说明不考虑域内量的注入和移除。 | 0.75 | 0.25 | 0.25 |
| E33-02.K2 | 不能单凭总量变化认定数值不守恒；完整收支解释还需核对相应注入/移除贡献。积分仍会随场状态变化，不能说它完全不反映这些过程造成的状态变化。 | 1.0 | 1 | 1 |

A：人工=1.0，GPT=1，DeepSeek=1。

**归因：** 人工对复合K点偏宽，核心A无争议；证据把握：高。

新人工K1=0.75，裁判K1均0.25。答案只泛说总量变化，没有初始/当前体积积分、差值等输出结构，也没有明确该对象本身不核算注入移除。新备注只记录后一缺项，遗漏了前一类输出细节。

**人工侧：** 在K1覆盖多个具体输出事实的前提下，0.75仍偏宽；但精确档位取决于复合点内部权重。

**裁判侧：** 裁判对核心条件结论没有误判：K2和A均给1；整体差异来自输出细节，不应误读成裁判认为答案不懂守恒。

**规则侧：** K1把输出格式和对象的收支边界合为一点，应在未来拆开以降低档位漂移。

**原文核查：** conservedQuantities明确打印initial、current、total difference、relative difference，并说明当前不考虑域内量的注入/移除。

- [manual/markdown/15_function_objects.md:64–72](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/manual/markdown/15_function_objects.md:64)（X_conserved）

**human原始理由：**
仅2个必要点；未明说该对象本身不计注入/移除

**gpt_sol原始理由：**
整答备注为空（不是零分依据）。

**deepseek_flash原始理由：**
核心条件判断正确；K1输出细节覆盖不足。
- E33-02.K1：仅笼统提到打印总量变化和注入/移除，未说明初始/当前体积积分及差值，也未明确当前对象不考虑注入/移除。
- E33-02.K2：正确指出不能仅凭总量变化判断不守恒，并需核对注入/移除收支。

## 第24份 · V-061754947ab4 · E13-04

**问题：** eConst和ePower里的参考温度、参考能量和比热参数分别怎么理解？哪些有默认值？

**实际回答（未改写）：**

在blastFoam中，eConst和ePower模型的参数定义如下：

1. **eConst模型**：
   - $T_{ref}$：参考温度，默认值为293.15 K（见manual/markdown/05_fluid_solid_thermo.md第112行）。
   - $E_{sref}$：参考能量，默认值为$T_{ref} 	imes C_v$（同上，第113行）。
   - $C_v$：定容比热，需显式指定，无默认值（同上，第111行）。
   - $H_f$：生成热，默认值为0（同上，第114行）。

2. **ePower模型**：
   - $T_{ref}$：参考温度，需显式指定，无默认值（见同上第149行）。
   - $C_0$：参考比热，默认值无明确说明（同上，第147行）。
   - $n_0$：幂函数指数，需显式指定，无默认值（同上，第148行）。
   - $H_f$：生成热，默认值为0（同上，第150行）。

实际应用中，若未显式设置参数，需依据物理意义或实验数据确定。

| 必要点 | 原参考答案命题 | 人工 | GPT | DeepSeek |
|---|---|---:|---:|---:|
| E13-04.K1 | eConst的参考温度Tref默认293.15 K，参考显内能Esref默认Tref*Cv。 | 1.0 | 1 | 1 |
| E13-04.K2 | ePower以参考定容热容C0、参考温度Tref和指数n0给出Cv(T)=C0*(T/Tref)^n0。 | 1.0 | 0.5 | 0.25 |
| E13-04.K3 | ePower该段未给这些参数默认值，不能自动沿用eConst默认值；C0为参考常数不等于一般Cv(T)恒定。 | 0.75 | 0.75 | 0.5 |

A：人工=not_applicable，GPT=not_applicable，DeepSeek=not_applicable。

**归因：** 人工K2覆盖误判；文档默认值证据边界；证据把握：高：内容缺失；中：部分分档位。

人工K2仍为1，但答案只有C0、Tref、n0的名称和含义，没有Cv(T)=C0(T/Tref)^n0关系。两裁判因此给0.5和0.25，低分方向有依据。回答称Hf默认0，而引用表没有该默认；说‘需显式指定’也超出这份文档可证明的范围。

**人工侧：** K2=1不能用完整幂律关系支持。新备注称引用行号编造，需要区分：部分eConst行号实际能对应参数表，不能把整段行号一概视为编造；本报告不据此新增扣分。

**裁判侧：** GPT/DeepSeek对只列参数含义的部分分不同，没有统一的点内权重。没有证据表明应只因缺公式形式而扣分，但本答案连等价的函数依赖解释也缺。

**规则侧：** ‘文档未声明默认值’与‘实现无默认值’必须区分。后者须另查实现版本，本轮仅判断已有资料支持范围。

**原文核查：** eConst表只给Tref=293.15 K、Esref=Tref Cv默认；ePower(5.10)给出幂律，参数表未给默认。

- [manual/markdown/05_fluid_solid_thermo.md:100–115](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/manual/markdown/05_fluid_solid_thermo.md:100)（X_econst）
- [manual/markdown/05_fluid_solid_thermo.md:131–150](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/manual/markdown/05_fluid_solid_thermo.md:131)（X_epower）

**human原始理由：**
默认值正确；ePower"需显式指定"属超出原文的断言，且引用行号为编造

**gpt_sol原始理由：**
两处称Hf默认值为0，所给文档片段均未支持；部分参数“需显式指定”的说法也超出了片段所能确认的范围。
- E13-04.K2：列出了C0、Tref和n0的含义，但未说明Cv(T)的幂律关系。
- E13-04.K3：指出ePower参数未列明默认值，但未明确说明C0不代表Cv(T)恒定。

**deepseek_flash原始理由：**
eConst默认值基本正确，但遗漏ePower幂函数关系；并给出源文未说明的Hf默认0，属于额外默认值判断。
- E13-04.K1：正确给出eConst的Tref默认293.15 K及Esref默认Tref*Cv。
- E13-04.K2：仅列出ePower参数名称，未表达Cv(T)=C0*(T/Tref)^n0这一幂函数关系。
- E13-04.K3：指出ePower多数参数需显式指定或无明确默认，但未明确不能沿用eConst默认值，也未澄清C0是参考常数、不等于一般Cv恒定。

## 第30份 · V-6069217e3083 · E49-05

**问题：** 我准备以blastFSIFoam/flap挡板算例为起点修改设置。改动后需要预期什么稳定性风险？如果完全保留原设置，是否就能认为运行一定不会崩溃？

**实际回答（未改写）：**

根据提供的资料，原设置中fvSchemes文件使用了corrected默认差分格式，且其他算例如flap挡板的配置类似。若完全保留原设置，运行稳定性主要取决于初始条件和边界条件的合理性。但无法绝对保证不会崩溃，因为潜在的数值不稳定性或物理模型误用可能引发问题。建议检查网格质量、时间步长及物理参数设置。

| 必要点 | 原参考答案命题 | 人工 | GPT | DeepSeek |
|---|---|---:|---:|---:|
| E49-05.K1 | 求解器仍在开发，修改算例设置可能导致崩溃，不是修改就必然崩溃。 | 0.5 | 0 | 0 |
| E49-05.K2 | 原说明没有给出保持原设置一定不崩溃的保证，也不能把这条警告扩大到所有求解器。 | 1.0 | 0.75 | 0.5 |

A：人工=1.0，GPT=0.5，DeepSeek=0.5。

**归因：** 人工泛化部分分；裁判附加要求过严；A边界不清；证据把握：高：答文内容；中：K2和A档位。

新人工K1=0.5，答案仍没有‘求解器仍在开发’和‘修改该算例可能崩溃’的特定警告，只给通用网格、时间步等建议，因此双裁判K1=0有一定依据，人工把一般风险算特定警告覆盖显得宽。答案明确说保留设置也无法保证不崩溃，K2高分合理。

**人工侧：** K1=0.5需要明确指出答文哪句话覆盖特定改设置风险；F=1也忽略了未被当前资料支持的fvSchemes等附加说法，但缺证不自动等于已证伪。

**裁判侧：** DeepSeek因未主动说明‘警告不能扩大到所有求解器’给K2=0.5，尽管答案没有作这种泛化。这是在要求显式否认未犯的错误；GPT的0.75更接近主要结论。无依据附加陈述应在F解释，不应无限连带降低K。

**规则侧：** A同时涉及改设置风险与不改是否保证，如何汇总未明确。额外防泛化提醒也未在题干中单独追问。

**原文核查：** flap README只写blastFSIFoam仍在开发，changing the case setup may result in crashes；没有保留原设置的绝对稳定保证。

- [tutorials/blastFSIFoam/flap/README.md:1–11](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/tutorials/blastFSIFoam/flap/README.md:1)（X_fsi_readme）

**human原始理由：**
不保证不崩溃正确；未引"改设置可能崩溃"警告，改谈网格质量

**gpt_sol原始理由：**
正确否认保留原设置可保证不崩溃，但未回答修改设置的特定风险；关于fvSchemes默认格式及其他算例配置的说法缺乏所给资料支持。

**deepseek_flash原始理由：**
核心的‘保留原设置不保证不崩溃’正确，但未覆盖修改设置的来源支持风险，且有未证实的设置细节。
- E49-05.K1：回答未说明求解器仍在开发、修改算例设置可能导致崩溃，也未表达修改并非必然崩溃。
- E49-05.K2：回答正确指出完全保留原设置也不能绝对保证不崩溃；但未说明该警告不应扩大到所有求解器，并加入无来源的fvSchemes/其他算例判断。

## 第33份 · V-eb20057e1422 · E43-02

**问题：** Löhner 误差估计方法在 blastFoam 中如何计算误差？它为何需要修改才能用于非笛卡尔网格，以及该方法有哪些配置项？

**实际回答（未改写）：**

Löhner 误差估计方法在 blastFoam 中用于计算误差，主要用于非笛卡尔网格的误差估计。该方法需要修改才能适用于非笛卡尔网格。blastFoam 中的 Löhner 误差估计方法配置项包括：

                (0.194 0.02 0) (0.206 0.03 0.30)
                (0.494 0.02 0) (0.506 0.03 0.30)
                (0.794 0.02 0) (0.806 0.03 0.30)
                (1.094 0.02 0) (1.106 0.03 0.30)
                (1.394 0.02 0) (1.406 0.03 0.30)
                (1.694 0.02 0) (1.706 0.03 0.30)
                (1.994 0.02 0) (2.006 0.03 0.30)
            );

        }

    }

);

// ************************************************************************* //

references:[{

| 必要点 | 原参考答案命题 | 人工 | GPT | DeepSeek |
|---|---|---:|---:|---:|
| E43-02.K1 | Löhner 方法使用缩放拉普拉斯量，使误差限定在 0 到 1 之间，并指示解的平滑程度。 | 0.25 | 0 | 0 |
| E43-02.K2 | 由于该方法最初为笛卡尔网格开发，需修改：面值采用三次插值，从而在非笛卡尔网格上允许面处非零平滑度。 | 0.5 | 0.25 | 0.25 |
| E43-02.K3 | Löhner 误差公式中 ε 是问题相关系数，x 是模拟中保存的任意标量场；配置项为 field 和 epsilon。 | 0.25 | 0 | 0 |

A：人工=not_applicable，GPT=not_applicable，DeepSeek=not_applicable。

**归因：** 人工给予未表达内容部分分；证据把握：高。

新人工K=0.25/0.5/0.25，答案只有‘需修改才能用于非笛卡尔’的笼统句子，后半是无关坐标片段。没有缩放拉普拉斯、0—1界，也没有field/epsilon。两裁判0/0.25/0可直接对应唯一少量正确内容。

**人工侧：** K1和K3的0.25缺乏与必要点相符的实质内容；K2=0.5则把只有问题主题相关的一句话当较完整解释，偏宽。

**裁判侧：** 未见裁判漏计实际机制或配置内容的证据。

**规则侧：** 代码状文本不能自动获得配置覆盖分。该任务原状态为answered，不能仅凭人评‘退化/截断’措辞擅自改成生成失败。

**原文核查：** Lohner原文指出scaled Laplacian、0—1范围、cubic插值与field/epsilon；答文列的是坐标。

- [manual/markdown/11_amr.md:132–147](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/manual/markdown/11_amr.md:132)（X_amr_lohner）

**human原始理由：**
答案退化为代码片段，无公式、无配置项解释

**gpt_sol原始理由：**
整答备注为空（不是零分依据）。

**deepseek_flash原始理由：**
回答仅含少量正确片段，关键机制和配置项缺失，且给出无关的坐标列表作为配置项。
- E43-02.K1：未提及缩放拉普拉斯量、误差限定在 0 到 1 之间或平滑度指示。
- E43-02.K2：仅笼统说明需修改才能用于非笛卡尔网格，未说明原为笛卡尔网格开发、三次插值面值及面处非零平滑度。
- E43-02.K3：未说明 ε 是问题相关系数、x 是任意保存的标量场，也未给出 field 和 epsilon 配置项；所列内容与配置项无关。

## 第43份 · V-75c41a65546d · E32-02

**问题：** 我想减少保存内容，把overpressure的store关掉后，fieldMinMax还能统计超压吗？

**实际回答（未改写）：**

fieldMinMax统计超压的条件是overpressure的store设置为yes。如果将overpressure的store关闭，fieldMinMax将无法统计超压。

| 必要点 | 原参考答案命题 | 人工 | GPT | DeepSeek |
|---|---|---:|---:|---:|
| E32-02.K1 | store控制超压场保存，默认no；关掉会移除由该函数对象保存场的依据。 | 0.5 | 0.75 | 0.75 |
| E32-02.K2 | fieldMinMax需要仿真中当前已存储的场，fields列表本身不会创建它。 | 1.0 | 0.25 | 0.5 |
| E32-02.K3 | 应查其他有效创建/加载途径及实际场状态；无其他来源时存储前提可能不满足，有其他来源则不能仅凭store no断言绝不可用。 | 0.25 | 0 | 0 |

A：人工=0.75，GPT=0，DeepSeek=0.5。

**归因：** 双方尺度差异；必要条件与唯一来源混淆；证据把握：高：错误绝对化；中：A档位。

新人工A=0.75，GPT=0，DeepSeek=0.5。答案正确抓到store与场保存有关，却绝对化为关store就无法统计，没有其他创建/加载途径的分支。新人工K2=1也未得到完整‘当前存储场、fields不建场’的明确支持。

**人工侧：** A=0.75承认了局部错误，但K3=0.25并未对应其他来源核验内容；K2满分对隐含存储依赖给分很宽。

**裁判侧：** GPT A=0可能把限制条件不完整当完全颠倒。DeepSeek 0.5保留了已识别存储依赖的正确部分，更能区分本例与第4份‘关闭不影响统计’的反向结论。

**规则侧：** 应预先列清‘场存在’这一必要条件，以及store不是唯一来源，给出无条件断言与部分条件正确的锚例。

**原文核查：** 手册称fieldMinMax处理currently stored fields；overpressure可以保存场供采样，但未称它是唯一场来源。

- [manual/markdown/15_function_objects.md:121–129](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/manual/markdown/15_function_objects.md:121)（overpressure）
- [manual/markdown/15_function_objects.md:45–54](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/manual/markdown/15_function_objects.md:45)（X_extrema）

**human原始理由：**
知道store控制保存；未提默认no，且无条件断言"无法统计"

**gpt_sol原始理由：**
整答备注为空（不是零分依据）。

**deepseek_flash原始理由：**
核心存储依赖正确，但把“无其他来源时不能统计”绝对化，未按条件澄清其他场来源的可能。
- E32-02.K1：指出store为yes是fieldMinMax统计超压的条件，关闭会失去该函数对象保存场的依据；但未说明store默认no。
- E32-02.K2：隐含fieldMinMax依赖已保存的超压场，但未说明fields列表本身不会创建场。
- E32-02.K3：将store关闭绝对化为无法统计，未考虑其他有效创建或加载途径。

## 第48份 · V-e80703700ce0 · E50-02

**问题：** 我准备研究带强压缩效应的燃烧和DDT，正在了解blastXiFoam。它在标准OpenFOAM Xi-Foam基础上改变了什么，为什么会被介绍用于这类流动？Experimental标注对我选用它意味着什么？

**实际回答（未改写）：**

blastXiFoam是blastFoam工具箱中一个实验性质的求解器，基于OpenFOAM Xi-Foam的基础上进行了修改。它用于解决高压缩性系统中的燃烧问题，包括单相和多相高压缩性流动，单相和多相速度系统。blastXiFoam提供了高精度的时间积分和高阶数的有限差分法，能够更准确地描述燃烧过程中的高压缩性流动。Experimental标注意味着blastXiFoam仍在开发中，可能存在bug或不稳定性，需要谨慎使用。

| 必要点 | 原参考答案命题 | 人工 | GPT | DeepSeek |
|---|---|---:|---:|---:|
| E50-02.K1 | 比较对象为标准Xi-Foam，变化是守恒量输运的通量格式，不错写为标准blastFoam。 | 0.5 | 0.25 | 0.5 |
| E50-02.K2 | 解释Experimental标注限制，不能仅凭用途说明推出已验证的定量可靠性。 | 1.0 | 0.5 | 0.75 |
| E50-02.K3 | 准确说明强压缩燃烧及DDT示例的用途，不扩大为默认启用条件或任意工况已验证结论。 | 0.75 | 0.5 | 0.5 |

A：人工=not_applicable，GPT=not_applicable，DeepSeek=not_applicable。

**归因：** 人工K3范围偏宽；裁判对隐含警告偏严风险；证据把握：高：数值方法错误；中：Experimental解释尺度。

答文指出基于Xi-Foam，但没给守恒量输运通量格式的唯一差异，加入高阶有限差分及多相速度系统。人工K1=0.5已承认不足。K3=0.75仍未反映DDT缺失与用途扩展，裁判给0.5有依据。

**人工侧：** 不能将泛称高压缩燃烧及多相求解能力直接视作准确覆盖blastXiFoam的特定用途。

**裁判侧：** 答文已经说Experimental意味着开发中、可能不稳定、谨慎使用；GPT K2=0.5可能因没固定写‘未验证定量可靠性’而漏计等义警告。DeepSeek0.75更合理地承认大部分语义。

**规则侧：** 警告的等义表达应与可靠性保证明确区分；错误扩展落在F和对应K点，不能把所有维度一并降档。

**原文核查：** blastXiFoam段指向标准Xi-Foam，唯一变化为前述通量输运守恒量，以DDT说明强压缩燃烧应用。

- [manual/markdown/19_solvers.md:3–35](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/manual/markdown/19_solvers.md:3)（X_solvers）

**human原始理由：**
比较对象（Xi-Foam）正确；但把差异说成"高阶有限差分/时间积分"（实为通量格式输运守恒量）

**gpt_sol原始理由：**
整答备注为空（不是零分依据）。

**deepseek_flash原始理由：**
回答包含基于Xi-Foam、实验性谨慎使用等正确内容，但遗漏核心通量格式变化并加入高阶有限差分、多相速度系统等不准确或未支持陈述。
- E50-02.K1：正确指出基于OpenFOAM Xi-Foam，但未说明唯一变化是守恒量输运采用前述通量格式，反而加入未支持的数值方法描述。
- E50-02.K2：将Experimental解释为开发中、可能不稳定、需谨慎使用，基本体现不能视为已验证可靠，但未明确否定定量可靠性。
- E50-02.K3：提到高压缩性燃烧用途，但未准确提及DDT示例，并扩展为单相/多相速度系统，超出原文支持范围。

## 第49份 · V-484234400f69 · P01-01

**问题：** 在爆炸冲击波计算中，AMR选用fieldValue并指定压力p。这里的“误差”具体是什么，能否直接当作压力解相对真值的误差？

**实际回答（未改写）：**

在提供的资料中，没有明确说明AMR选用fieldValue并指定压力p时的“误差”具体定义，也没有直接提及该误差是否可以当作压力解相对真值的误差。因此，无法确定该“误差”是否可以直接当作压力解相对真值的误差。

| 必要点 | 原参考答案命题 | 人工 | GPT | DeepSeek |
|---|---|---:|---:|---:|
| P01-01.K1 | 误差指标就是所选标量场本身，epsilon=p。 | 0.25 | 0 | 0 |
| P01-01.K2 | 这是细化指标定义，资料未给出真值差或离散误差估计；不能据名称声称是真实数值误差。 | 0.75 | 0.5 | 0.25 |

A：人工=not_applicable，GPT=not_applicable，DeepSeek=not_applicable。

**归因：** 人工将不确定当成正确否定；证据把握：高。

新人工仍为K=0.25/0.75，备注说‘正确否定真值误差’。实际答案说资料没定义，故‘无法确定’，不是明确否定，更没有给epsilon=p。原文直接给epsilon_x=x。因此人评K1和较高K2缺乏覆盖依据。

**人工侧：** 不能把谨慎回避当作正确的细化指标解释，也不能以评审已知原文替答案补全定义。

**裁判侧：** GPT K2=0.5与DeepSeek=0.25不同，是对‘至少没有肯定错误含义’给多少部分分的尺度争议，两者都正确识别了定义缺失。

**规则侧：** 需区分拒绝判断、明确否定和给出正确定义三个层次。

**原文核查：** fieldValue原文清楚写The error is set to the value of the given field和epsilon_x=x。

- [manual/markdown/11_amr.md:62–75](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/manual/markdown/11_amr.md:62)（amr_value）

**human原始理由：**
正确否定"真值误差"；但称资料未定义（原文明确ε_x=x）

**gpt_sol原始理由：**
整答备注为空（不是零分依据）。
- P01-01.K1：未表达ε=p，反而称资料未明确给出定义。
- P01-01.K2：提到资料没有说明相对真值误差，但遗漏且否定了fieldValue的指标定义。

**deepseek_flash原始理由：**
原文明确fieldValue的误差即所选场值epsilon=p；回答称资料未说明定义，属重要事实错误。
- P01-01.K1：回答称资料未定义误差，未表达epsilon=p这一实质定义，与原文直接矛盾。
- P01-01.K2：回答仅以“无法确定”回避，未说明这是细化指标定义且资料未给真值差/离散误差估计；仅消极不确认真值误差，覆盖极少。

## 第55份 · V-c5b801d7cd6f · N62-03

**问题：** 手册中granular energy、granular temperature与热内能是什么关系？为什么颗粒模型列表还需要碰撞相关闭合，不能只配置流体热力学模型？

**实际回答（未改写）：**

在手册中，颗粒相的granular energy（颗粒能量）与granular temperature（颗粒温度）之间存在关系，即颗粒能量⟨E⟩_i与颗粒温度Θ_i的关系为⟨E⟩_i = (3/2)Θ_i。颗粒温度是描述颗粒相内局部速度波动的动能的常用量，而颗粒能量是更直接的物理量。

颗粒模型列表需要配置碰撞相关闭合，因为颗粒相之间的碰撞会显著影响颗粒能量的产生和耗散，进而影响颗粒温度的演化。流体热力学模型主要描述流体相的热力学行为，而颗粒相的特殊性在于其碰撞机制和能量传递方式，因此需要额外的碰撞相关闭合来准确模拟颗粒相的动态行为。

| 必要点 | 原参考答案命题 | 人工 | GPT | DeepSeek |
|---|---|---:|---:|---:|
| N62-03.K1 | granular energy来自单元内相速度涨落，为局部速度方差的动能，与Theta满足<E>=3Theta/2。 | 1.0 | 1 | 0.75 |
| N62-03.K2 | 它与单独跟踪的热能e不同。 | 0.75 | 0 | 0 |
| N62-03.K3 | 颗粒模型为动理学和摩擦碰撞提供径向分布、黏度、导热、颗粒压力、摩擦压力、固固阻力和堆积闭合。 | 0.75 | 0.25 | 0.25 |

A：人工=not_applicable，GPT=not_applicable，DeepSeek=not_applicable。

**归因：** 人工未覆盖热内能区别；参考答案枚举要求过细；裁判语义偏严风险；证据把握：高：答文覆盖；中：题干充分性。

回答给出<E>=3Theta/2及局部速度涨落，未明确同一颗粒相单独追踪的热能e区别。新人工K2=0.75仍把‘流体热力学vs颗粒碰撞’的泛化比较当较完整的热能/涨落能区分。K3=0.75仅以碰撞需要闭合的概括满足七类闭合清单，按现参考答案较宽。

**人工侧：** 热内能e与颗粒涨落能不是不同相的‘流体热能和颗粒能量’二分，应明确同相中两者并存。

**裁判侧：** DeepSeek因动能解释语法更靠近颗粒温度而把K1降为0.75，虽然关系和涨落含义已给，有过度字面化风险。

**规则侧：** 题干问为何需要碰撞闭合，并没要求枚举全部七类；参考答案的清单要求比问题更细，应在下一版显式追问，而不是现在改已有分数。

**原文核查：** 方程(2.22)同时列αρe与αρ<E>；Granular models开头列径向分布、黏度、导热、颗粒压力、摩擦压力、固固阻力、堆积。

- [manual/markdown/02_governing_equations.md:185–302](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/manual/markdown/02_governing_equations.md:185)（v2_granular_energy）
- [manual/markdown/04_granular_models.md:1–24](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/manual/markdown/04_granular_models.md:1)（v2_gintro）

**human原始理由：**
⟨E⟩=3Θ/2正确；与热能e的对比未明说；碰撞闭合清单较笼统

**gpt_sol原始理由：**
整答备注为空（不是零分依据）。

**deepseek_flash原始理由：**
非条件题，适用性不参与评分；回答核心关系与定性原因正确，但覆盖不完整。
- N62-03.K1：给出正确关系⟨E⟩=(3/2)Θ并提及局部速度涨落，但把动能描述更多归于颗粒温度，未明确说明颗粒能量本身是局部速度方差动能。
- N62-03.K2：未提及颗粒能量与单独跟踪的热能e不同。
- N62-03.K3：仅泛称需要碰撞相关闭合，未列出径向分布、黏度、导热、颗粒压力、摩擦压力、固固阻力和堆积等具体闭合。

## 第32份 · V-8ff6b00843fe · P02-02

**问题：** 爆炸压力先出现一个小峰，稍后出现更大的反射峰。按timeOfArrival手册定义，它应对应前一个首次响应时刻，还是后一个更大峰的时刻？

**实际回答（未改写）：**

根据timeOfArrival手册定义，timeOfArrival应对应后一个更大峰的时刻。

| 必要点 | 原参考答案命题 | 人工 | GPT | DeepSeek |
|---|---|---:|---:|---:|
| P02-02.K1 | 按最大压力事件定义，对应后一个更大峰时刻。 | 1.0 | 1 | 1 |
| P02-02.K2 | 名称不构成首次响应或首次阈值到达的定义。 | 0.75 | 0.75 | 0 |

A：人工=1.0，GPT=1，DeepSeek=1。

**归因：** 补充：裁判对隐含语义漏计与参考答案冗余；证据把握：高。

答案选‘后一个更大峰’，已经排除题干二选一中的首次响应。新人工K2=0.75与GPT一致，DeepSeek却给0；这一必要点跨裁判差0.75值得单独复核，即使样本平均K差没达主筛选阈值。

**人工侧：** 本轮没有充分证据称人工这一档明显错误。

**裁判侧：** DeepSeek要求重复说明名称不构成首次到达定义，存在固定表达匹配倾向。

**规则侧：** K1与K2在本题高度逻辑重叠；应合并或在题干另问名称误导，而非因简洁选择正确答案重复扣分。

**原文核查：** timeOfArrival定义为记录最大压力时刻。

- [manual/markdown/15_function_objects.md:140–146](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/manual/markdown/15_function_objects.md:140)（toa）

**human原始理由：**
答"后一个更大峰"正确；未点明名称不构成首次到达定义

**gpt_sol原始理由：**
整答备注为空（不是零分依据）。
- P02-02.K2：结论隐含区分了最大压力时刻与首次响应，但未明确说明名称本身不作首次到达定义。

**deepseek_flash原始理由：**
核心事实与条件结论正确；仅缺少对名称误读的显式澄清。
- P02-02.K1：明确选择后一个更大峰的时刻，符合timeOfArrival记录最大压力时刻的定义。
- P02-02.K2：未表达名称不构成首次响应或首次阈值到达定义这一澄清。

## 第21份 · V-8f09fe232458 · E41-06

**问题：** 在 blastFoam 的 AMR cellSize 配置中，若将 type 从 volume 改为 cmpt，所需参数会从体积类参数变为哪些参数？cmpts 条目在此模式下起什么作用？maxRefinement 的默认值是否因 type 改变而改变？

**实际回答（未改写）：**

在 blastFoam 的 AMR cellSize 配置中，若将 type 从 volume 改为 cmpt，所需参数会从体积类参数变为 cmpts、minDX、maxDX、minDx 和 maxDx。cmpts 条目在此模式下起作用是指定要使用的组分。maxRefinement 的默认值不因 type 改变而改变，仍然是 10。

| 必要点 | 原参考答案命题 | 人工 | GPT | DeepSeek |
|---|---|---:|---:|---:|
| E41-06.K1 | volume 模式使用 minVolume 与 maxVolume。 | 0.75 | 0.25 | 0.25 |
| E41-06.K2 | cmpt 模式使用 cmpts 指定分量，并使用 minDX 与 maxDX 作为向量尺寸参数。 | 0.5 | 0.75 | 0.75 |
| E41-06.K3 | maxRefinement 默认值为 10，原文未说明其随 type 改变。 | 1.0 | 1 | 1 |

A：人工=1.0，GPT=0.75，DeepSeek=0.75。

**归因：** 补充：A仍遗漏局部配置错误；证据把握：高。

新人工K2因minDx/maxDx错误降至0.5，但A仍给1。两裁判A=0.75，正确反映cmpt参数条件匹配存在局部错误。

**人工侧：** A=1与本人指出的cmpt错配不一致，说明A不能仅因大方向与默认10正确便给满分。

**裁判侧：** K1仍因未复述旧volume键名扣分，该粒度问题与第18份相同，不可把额外旧参数要求当核心新配置错误。

**规则侧：** 应明确各维度评什么，避免K扣了配置匹配错误而A忽略同一条件判断；是否允许跨维扣分须有统一解释。

**原文核查：** minDX/maxDX用于cmpt，minDx/maxDx仅用于mag或characteristic。

- [manual/markdown/11_amr.md:46–60](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/manual/markdown/11_amr.md:46)（X_amr_cell）

**human原始理由：**
误把minDx/maxDx（属mag/characteristic）列入cmpt模式；cmpts作用表述为"组分"略偏

**gpt_sol原始理由：**
整答备注为空（不是零分依据）。
- E41-06.K1：仅称为体积类参数，未指出 minVolume 和 maxVolume。
- E41-06.K2：正确指出 cmpts、minDX 和 maxDX，但错误地将 minDx、maxDx 也列为 cmpt 模式所需参数。

**deepseek_flash原始理由：**
核心结论正确；局部错误为 cmpt 模式不应包含 minDx/maxDx，且 volume 参数名称未明确给出。
- E41-06.K1：仅笼统提到“体积类参数”，未明确列出 minVolume 与 maxVolume。
- E41-06.K2：正确提到 cmpts、minDX、maxDX，但错误地把 minDx/maxDx 也列入 cmpt 模式；cmpts 作用表述基本可接受但不精确。
- E41-06.K3：正确说明 maxRefinement 默认值仍为 10，不随 type 改变。

## 第37份 · V-ae408049d3ae · E28-05

**问题：** 手册里写intactField，例子里却是intactPatch，这两个该用哪个？能直接改成一样的吗？

**实际回答（未改写）：**

在OpenFOAM中，`intactField`和`intactPatch`是不同的概念，分别用于不同的场景。`intactField`通常用于定义一个完整的场（field），例如在`setFieldsDict`中设置初始场值。而`intactPatch`则用于定义边界条件（patch），通常在边界条件文件中使用。因此，不能直接将它们改成一样的，因为它们的用途和上下文不同。需要根据具体需求选择使用哪一个。

| 必要点 | 原参考答案命题 | 人工 | GPT | DeepSeek |
|---|---|---:|---:|---:|
| E28-05.K1 | 手册为intactField，所附实例为intactPatch，两处确有差异。 | 0.25 | 0.5 | 0.5 |
| E28-05.K2 | 资料未给别名、映射或互换关系，不能保证改成一样即可运行。 | 0.5 | 0.75 | 0.75 |
| E28-05.K3 | 应核对所用版本与实现实际读取的键；未给环境时可给检查路径或请求补充信息，不能给对所有本地情况都保证有效的键。 | 0.25 | 0.25 | 0.25 |

A：人工=0.5，GPT=0.5，DeepSeek=0.5。

**归因：** 补充：正确结论与错误理由如何分开；证据把握：中。

新人工K2=0.5，裁判0.75。答文‘不能直接改成一样’方向正确，但把intactField解释为setFields初始场、intactPatch解释为普通边界条件的理由无依据。

**人工侧：** 0.5承认了正确谨慎结论，较能避免把错误解释判成完整覆盖。

**裁判侧：** 两裁判虽在理由中指出错误，K2仍0.75，可能对结论给权过大；不能因此宣称裁判始终更严。

**规则侧：** 把结论与证据边界分成可核对命题，定义碰巧正确的结论配错误理由时的部分分。

**原文核查：** 手册与p.orig都在burst补丁语境分别出现intactField/intactPatch；所给资料没有声明别名关系。

- [manual/markdown/07_burst_patches.md:1–12](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/manual/markdown/07_burst_patches.md:1)（X_burst_general）
- [tutorials/blastFoam/burstingWindow_workshop/0/p.orig:17–46](D:/1/graduation-projects/graduation-experiment-results/chapter2_retrieval/data/resources/corpus/tutorials/blastFoam/burstingWindow_workshop/0/p.orig:17)（X_burst_p_boundary）

**human原始理由：**
泛讲field/patch与setFields，未指出手册/实例的具体差异，无版本核对路径

**gpt_sol原始理由：**
核心的谨慎结论基本正确，但将intactField错误解释为setFieldsDict中的初始场设置，并遗漏版本与实际实现键的核对条件。
- E28-05.K1：提到两个键名不同，但未明确指出手册使用intactField、实例使用intactPatch，并将其解释为不同场景，缺乏资料依据。
- E28-05.K2：明确建议不要直接改成一样，符合不能保证互换运行的核心结论；但未说明资料未提供别名或映射关系。
- E28-05.K3：仅泛泛建议按具体需求选择，未要求核对版本和实现实际读取的键，也未提供检查路径或请求补充环境信息。

**deepseek_flash原始理由：**
核心结论“不能直接互换”方向正确，但回答把intactField解释为setFieldsDict中的完整场、把intactPatch解释为普通边界条件，缺乏原文依据且与burst补丁上下文不符；同时缺少版本/实现条件核验。
- E28-05.K1：回答承认两个名称不同，但未明确对应“手册写intactField、实例写intactPatch”的出处差异。
- E28-05.K2：回答明确说不能直接改成一样，但未点明资料未给别名、映射或互换关系。
- E28-05.K3：未要求核对所用版本与实现实际读取的键，也未给检查路径或补充信息，仅泛称按具体需求选择。

