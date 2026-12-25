# Tenzu 第二版 · 语言接口与 Story 状态转换

> 此文保留第二版历史。第三版从 [REPRODUCE-v3.md](REPRODUCE-v3.md) 开始。Python 3.12 默认套件前后各 1,588 项，聚焦各 113 项。第三版双侧测试及证据见 [验收记录](evidence/v3/acceptance.md)。

本次验证回答两个问题。把语言对象从 HTTP 序列化层移出后，客户端和 Admin 还能否按原方式读取？把 Story 目标解析从更新流程中抽出后，哪些请求仍应被接受，哪些必须在写库前拒绝？

## 第 1 周 · 选定改变的边界

[范围](REFACTOR-SCOPE.md) ／ [环境及复现](REPRODUCE.md) ／ [十份 YAML](../docs/agent/api/) ／ [Pi 工作流摘录](evidence/pi-review.json)

上游 production 固定在 f7e8371。以实际分支为准，构建时使用 Python 3.12.16 venv、Django 6.1.2、PostgreSQL 18.7、Node 22.22.1，单独安装 pytest 及其插件。Docker 路径只用于查阅依赖。设计与测试的提交顺序为 [规则与运行环境](https://github.com/szh-ui/tenzu-back/commit/b66fcfe77aa45d3b7b6510b427bcdaeab675081f) → [锁定测试](https://github.com/szh-ui/tenzu-back/commit/cc299ffbdfd514fb4b2720df61bb205c9c606f0f) → [五个业务文件](https://github.com/szh-ui/tenzu-back/commit/e81a05f92de3e1758872ab08f1a1514282109d57)。按课程四阶段组织，实际提交时间以 Git 记录为准。

语言服务原本构造 LanguageSerializer，Admin 也调用该服务。直接改成字典会破坏属性读取。现在值对象、分类函数和枚举放到 language_info，HTTP 仍用 LanguageSerializer。Story 的状态由项目配置，固定状态名会误伤自定义流程。保留原有双重校验，在服务层分出 _resolve_transition 和 _resolve_workflow_move，后者只在当前项目查询，前者限定当前工作流，二者都不直接写库。

## 第 2 周 · 验证先于实现

[契约增量](evidence/contracts.diff) ／ [基线](evidence/before/summary.json) ／ [重构后](evidence/after/summary.json) ／ [逐例清单](evidence/after/cases.json)

原始环境首次完整探测为 1,573 通过、8 失败。两个用户排序用例将 Storm 排在 Él 前面，另六个失败位于 Taiga 导入与附件处理链。先固定数据库区域设置并补齐 3.12 缺少的接口，业务源码不动。首轮聚焦 106 项，依据覆盖报告补入重复工作流与过期描述两例，同时加强顺序、事件参数和拒绝路径回读。最终基线与候选都运行同一组测试。

| 复核对象 | 基线 | 候选 | 判断 |
|---|---:|---:|---|
| 默认 pytest | 1583 通过 | 1583 通过 | 两次均无失败、错误和跳过，逐项结果摘要一致 |
| 聚焦 pytest | 108 通过 | 108 通过 | 属于上行子集，不累加 |
| 语句覆盖 | 269/292 | 288/311 | 限 system 和 stories.stories.services |
| 分支覆盖 | 71/78 | 71/78 | 仍有 7 个分支未覆盖 |
| 架构目标 | 1 通过、2 未满足 | 3 通过 | dr-002 存在反向依赖，dr-006 基线尚无目标文件 |
| 语言接口 | 5 份受控请求、回环 GET/POST、OpenAPI | 同左 | 五个场景逐字段零差异，另两份规范化记录相同 |

聚焦覆盖率使用 pytest-cov 的分支模式。Story 服务主文件候选覆盖 156/159 条语句、50/52 个分支。未覆盖行见 summary.json；不能从这个数字推导整个项目的覆盖率。HTTP 快照使用独立的完整期望值，YAML 另行检查精确键集合和类型。记录用例名和结论时排序，避免并行完成次序导致误报。

## 第 3 周 · 反例与审查

[状态用例](../src/tests/stories/stories/test_transition_contract.py) ／ [变异源码](mutations.py) ／ [逐项结果](evidence/mutations.json) ／ [校验](evidence/validation.log) ／ [Schema 校验](evidence/schema.log)

| 输入 | 观察 | 对应规则 |
|---|---|---|
| 两个有效目标同时提交 | HTTP 422，版本和业务字段不变 | S1 |
| 同项目其他工作流的状态、其他项目工作流 | 400，分别为 invalid-status-error 和 invalid-workflow-error | S2、S3 |
| 工作流无状态 | 直接调用服务，抛出 WorkflowHasNotStatusesError | S4 |
| 重复当前状态或工作流 | 400，返回版本错误详情。仓储层发现无字段可写，提前返回 False | S5 相关边界 |
| 旧版本更新标题或描述，同时移列 | 400，整个更新被拒绝 | S5 |
| 旧版本只移列 | 200，基于数据库现值递增版本 | S5 |
| 有效移列、切换工作流 | 已有顺序 350 后写入 450；新流程落到首状态。各一次更新事件，通知类型互斥 | S2、S3、S6 |
| 无权限 | 403，检查持久化字段未变且不发更新事件和通知 | S6 |

事件与通知使用 mock，数据库和请求校验实际执行。并发分配位置、消息最终送达和故障后的事务补偿不在本次证明范围。S1 允许两个目标均缺省，例如单独修改标题。模型使用的 XOR 表述应按“至多一个”理解。

Pi 在 0.6.1 提示模板下只读运行。侦察使用公开源码节选，后续设计、实施建议、risk-fix 和 validate-structured-docs 增加八份 YAML。data-model 和 design-issues 另由程序校验。摘录保留模型误读，未将候选输出当作执行日志。十份制品均通过插件官方 Schema，跨文件校验见 verify.py。

1. 初次设计建议扩大版本谓词，加入 S5 后改为保留条件更新。risk-fix 又误称现有实现无条件校验版本，拒绝该补丁。M09 去掉受保护字段过滤，旧标题被接受。M11 把过滤扩至状态，旧版本移列被误拒。两种相反错误由不同断言捕获。
2. 实施建议中关于分离语言数据类型的部分可采用。实际代码保留 Admin 属性和序列化模块的旧导入入口。M01 至 M05 分别注入多余字段、大小写排序、默认语言、方向、缓存错误。M06 重新引入服务对序列化层的导入。
3. M07 和 M08 分别移除工作流与项目限制；M10 反转状态通知分支。所有修改均在临时副本执行。首轮 M01、M06 的换行转义导致语法错误，按实验错误处理，修正脚本后完整重跑，11 项均由断言检出。该比例只描述这 11 个定向反例。

默认套件有 1247 条警告，聚焦套件有 96 条。额外强制运行 pytest.ini 排除的旧目录，允许收集错误后继续。两侧均为 36 通过、37 失败、1 跳过、12 个收集错误。缺失 FastAPI、旧模块和已删除的服务方法等原因可在[基线](evidence/before-legacy.log)与[候选](evidence/after-legacy.log)核对。未改写这些测试，未将旧接口迁回当前业务。

## 第 4 周 · 个人复盘依据

[第一版提示对照与第二版复跑入口](evidence/05-comparison/) 记录三个合成候选。弱断言均通过，完整断言仅精确 YAML 条件通过。样本小且提示精度不同，结论限于本实验。个人反思文件随课程压缩包单独提供，不进入公开仓库。
