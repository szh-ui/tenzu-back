# 第三版复现

在 Linux 或 WSL 中执行，使用隔离的 PostgreSQL 18、en_US.UTF-8 区域设置和 Python 3.12 独立虚拟环境。环境启动与安装依赖见 [REPRODUCE.md](REPRODUCE.md)。第三版叠加证据与测试，五个业务文件与第二版一致。

解压工具可能忽略 Unix 执行权限。若文件不可执行，在两个源码副本根目录运行：

    chmod +x src/manage.py src/mjml/copy.sh

第二版是在正式业务重构前冻结测试并运行基线，再提交业务实现。第三版从 PR #2 继续，先冻结本轮新增契约和测试，随后把同一套测试叠加到恢复了原业务文件的基线副本和正式候选上分别补测。第三版的冻结、并发测试和独立 JUnit 是后续复验材料。

## 双侧回归

1. 从交付包复制两份 source 目录。候选保持原样。只在基线副本运行 git apply -R ../业务变更.patch，路径按补丁实际位置调整。
2. 每侧在仓库根目录执行 source coursework/environment.sh，生成专用测试配置。按第二版说明运行 Django check、migrate、compilemessages。运行 bash coursework/checks-v3.sh before 或 bash coursework/checks-v3.sh after，分别写入 coursework/results/v3-before 和 v3-after。若已存在输出目录，使用新副本以保留原证据。
3. 运行 python coursework/compare-v3.py BASE_RESULTS CANDIDATE_RESULTS OUTPUT_DIR。OUTPUT_DIR 须先建立。比较两份 JUnit 的逐例结果、五组语言响应和十一组 Story HTTP 与数据库观察值。
4. 复核候选执行 python coursework/v3_gate.py --lock coursework/contract-lock.json，再执行 env -u DJANGO_SETTINGS_MODULE python -m pytest -q coursework/test_architecture.py coursework/test_v3_gate.py。基线将报告原有依赖违例及新模块不存在。
5. 从教师独立保管的 Git 预验证提交取出 contract-lock.json，再传给 --lock。这样可以检测候选同时修改规则、测试与随包清单的行为。包内清单用于复现及传输核对。审查候选还应比对预验证提交中的门禁程序，门禁程序自身属于受控文件。
6. 需要复跑 11 个源码变异时执行 python coursework/mutations.py。旧 Taiga 测试探测按第二版说明独立执行，已有记录位于 evidence/before-legacy.log 与 evidence/after-legacy.log。

## Python 3.14 对照

使用 python3.14 建立独立 venv，安装 [3.14 固定依赖](evidence/v3/requirements-314.txt)，必要时补 Python 开发头文件。沿用同一个本地 PostgreSQL 18 集群，在两个副本 source coursework/environment.sh 之后执行 unset PYTHONPATH，确认未加载课程 sitecustomize。为两侧统一设置一个专用数据库名并创建空库。分别执行 Django check、migrate、回环 HTTP，以及 python -m pytest -n 0 tests/system tests/stories/stories。对照结果见 evidence/v3。教师通知的 PostgreSQL 16 组合另待验证。

## 证据

- [正式 YAML](../docs/agent/api/) 继续采用安装版本 0.6.1 的官方 Schema。运行第二版的 validate_schemas.py 可重验。
- [规则、测试与源码矩阵](case-trace.yaml) 关联判断依据、约束和用例。
- [验收及局限](evidence/v3/acceptance.md) 汇总方向、状态、并发、部分失败、两解释器、变异和 Agent 候选结论。
- [Pi 工具摘要及候选](evidence/v3/agent/) 记录工具名、路径、执行结果、返回长度和摘要。含本机路径的原 JSONL 保存在课程本地工作区，公开制品采用去路径摘要。
