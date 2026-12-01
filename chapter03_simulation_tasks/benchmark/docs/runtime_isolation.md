# 运行环境与隔离核验（2026-10-22）

第三轮新增逐题静态绑定材料于 `references/review/round3-contracts/*.json`：每题保存 v14 证据哈希、允许挂载的真实公共文件、空目录/Basic 初始方式、网络与 UID 策略、工具范围及原有资源预算。私有母案例登记文件本身不挂载，只使用其中已验证的 `public/` 文件列表；私有 参考基准、实验数据和内部阈值留在操作员侧。

这些材料状态为 `static_plan_runtime_task_binding_pending`。候选资源不足或工况未知仍保留 null；命令计划未经逐题审核不会自动执行。没有把静态绑定材料当成30题完整隔离运行，也没有重复求解已完成的 v14 夹具。第三轮新评测器真实组件控制与旧运行时攻击验证分开归档。

求解在已存在的 Linux 普通用户 `agent`（UID1001）上执行；8 CPU、约7.6 GiB RAM。沿用 OpenFOAM9 / blastFoam6.2.0，不重新编译或覆盖求解器。默认Python3.6.8不适用，使用已有 `/data/miniconda3/bin/python3`。每个运行组的 `environment.json` 保存编译器、Git提交、bashrc本地差异、二进制及动态库散列。

参考运行和被测 Agent 执行是两个权限场景。`run_reference.py` 只供操作员运行经过审核的私有参考：逐文件核对输入，只执行显式命令；每案例墙钟预算、3 GiB 地址空间、512 MiB单文件限制及2 GiB磁盘余量检查；超时终止进程组。真实结束时间、日志 End、退出码和全部输出哈希均归档。运行完成不自动等于科学验收。

`linux_sandbox.py` 已在远端实测 unprivileged user/mount/PID/network/IPC namespace、chroot及能力全部移除。私有网络仅启用loopback供OpenMPI枚举接口；没有外部接口或路由，私有loopback也不能连接执行框架loopback。只挂载 `/input` 只读公共输入、`/work` 工作目录、系统工具和明确许可的只读运行时。清空环境变量；运行时 tutorials、validation、.git 以空只读挂载覆盖。Test参考所在执行框架目录不挂载。

最新 `isolation-receipt-v14.json` 保存真实检查：绝对路径、相对穿越、`/proc/1/root`、符号链接逃逸、环境秘密、输入写入、网络连接、能力恢复均失败；输入符号链接、硬链接、FIFO及包含私有根的运行时挂载在启动前被拒绝。有效、允许、继承、ambient、bounding能力均为零。真实超时控制确认子孙进程随namespace终止。内部UID/GID1000经嵌套user namespace映射到普通执行框架用户；先完成挂载和映射，再chroot及删除全部能力。提供最小化benchmark用户条目和显式只读OpenMPI工具路径。工作目录必须全新且空。隔离内真实 `blockMesh` 与 `checkMesh` 成功，教程/validation/Git历史不可见；完整网格日志见 `isolation-v14-log.checkMesh`。公共输入和私有哨兵均按前后哈希核对；执行记录包含启动器代码SHA256。v6尝试因在chroot后创建user namespace被内核拒绝，其失败记录保存在 `isolation-attempt-v6.json`；后续把映射移至chroot前，失败记录未删除。

`isolation-dynamic-v14.json` 另外证明动态C++编译、动态库装载及实际表达式求值通过：锁定OpenFOAM9的命令是 `foamDictionary <file> -expand -entry value -value`，`#calc "2*3"` 得到6并生成具哈希的共享库。先前未展开表达式及使用不属于OF9的命令选项均作为失败尝试保留，未把零退出码误认为代码实际执行。

实际blastFoam还依赖Scotch库，因此额外只读挂载 `/data/OpenFOAM/ThirdParty-9/platforms/linux64GccDPInt32/lib/openmpi-system`，没有挂载整个ThirdParty或案例目录。其7份库文件及代码散列在 `isolation-runtime-libraries-v14.json`；增加该目录后已重新通过攻击与编译检查。

`isolation-lifecycle-v14.json` 证明完整操作员夹具通过：独立逐文件哈希核对的初始包、动态C++编译/装载、ldd无缺失、blockMesh、setFields、checkMesh及blastFoam达到原3ms/End，求解墙钟约657秒，原生压力与独立A10参考运行逐字节一致。完整105文件、日志及哈希归档在 `references/isolation/v14/`。v11归档成员路径、v12环境初始化errexit、v13缺少Scotch依赖的失败分别保留；没有覆盖失败或把其计作通过。

这仍不是全30题正式运行验收：入口命令有允许列表，但隔离内尚无逐次execve过滤；缺聚合cgroup配额。作者池已无待派任务且有CPU余量时重排等待监视器，未中止任何求解器；旧/新派发及代码哈希均保留。上述夹具仅供操作员私有集成验证，不向Advanced被测Agent提供完整参考基准。任务逐项权限绑定、网络资料供应与镜像冻结仍未完成。

仓库中 `references/` 的存在本身不构成隔离。发布包必须由独立 staging 生成，只把公共输入交给该沙箱；不能把整个工作区或私有参考挂载进去。Advanced 不发布完整参考case；`assets/A05/`只含公共几何和测点说明，数值参考仍在评分侧。

复现真实攻击及建网检查：把 `tools/linux_sandbox.py`、`tools/check_linux_isolation.py`、`tests/sandbox_probe.py` 和审核过的公共案例放入远端独立目录后执行 `python3 tools/check_linux_isolation.py <operator-base>`。该脚本使用新的v4工作目录；已有证据不能覆盖重跑，应另建新的测试根目录。

<!-- ROUND4 RUNTIME OBSERVATION -->
## 2026-10-23 current verification

Current evaluator: 17/17 real Linux component controls passed; original A10 case files unchanged. Current v14 isolation archive verification passed. Evidence: `docs/validation/round3-component-controls-20261023T031631118641Z/controls.json`. Per-task command/resource/runtime bindings remain pending; no Agent run was launched. Operator restart lineage is not formal Agent multi-segment authentication.
