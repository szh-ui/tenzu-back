# 两条调用链的契约驱动重构

选取 production 的语言列表与 Story 更新。仓库定位见 [repo-inventory.yaml](../docs/agent/api/repo-inventory.yaml)，架构定位见 [architecture.yaml](../docs/agent/api/architecture.yaml) 的 flow:system-languages-get 和 flow:story-update。

语言服务提取中立数据对象、枚举和分类器，保留 HTTP 别名及 Admin 属性。Story 将状态与工作流目标解析从通用更新处理中分离，保留校验顺序、错误类型、排序、版本检查、事件及通知。排除新业务审核状态、权限变更、数据库迁移及通用并发策略调整。

先在原始业务文件上跑行为测试和默认套件，保存 HTTP、OpenAPI、覆盖率和逐项结果。再应用补丁，复跑同一集合。独立评估依赖方向、真实数据库拒绝路径及变异检出率。验收以未放宽的规则、无新增失败和架构目标达成为准。回滚只撤销业务补丁。

执行环境单独处理 Python 3.12 缺少 uuid7、类型注解求值和 Pydantic 对 methodcaller 签名的识别。运行时兼容层只在课程环境启用，基线与候选保持相同。禁止为通过测试而调整版本谓词、项目或工作流过滤条件；仓库默认排除的 Taiga 测试另行运行和记录。
