# 语言列表服务与 HTTP 序列化解耦

## 变更及关联规则

语言列表服务返回中立的 `LanguageInfo`，枚举及分类逻辑从 HTTP Schema 模块移入中立模块。API 保留原 Schema 和字段别名，序列化模块保留兼容导出。Admin 按原顺序读取 `code` 和 `english_name`。

- 架构 `repo:architecture`、`flow:system-languages-get`、`component:system-language-info`
- 契约 `contract:system-languages-get`、`contract:system-languages-post`、`contract:system-languages-admin-choice`
- 依赖规则 `dr-002`，不变量 `invariant:system-languages-001` 至 `008`

## 按范围核对验证结果

| 验收项 | 结果 |
| --- | --- |
| 先建立可执行基线 | 原有语言测试 `2/2`、课程新增测试 `6/6`。两组在基线和实施版本都通过，实施提交未改测试。 |
| 响应结构、字段、类型、顺序和边界输入 | 5 组客户端快照逐字段一致，含完整列表、空列表、默认代码不匹配、其他文字体系和不支持的方法。 |
| 真实请求和声明契约 | 回环 GET `200` 和 POST `405`、`Allow: GET` 及正文一致，GET 路由和 4 个 OpenAPI 组件字节一致。 |
| Admin 与依赖规则 | Admin 属性和并列顺序测试通过。静态检查确认 service 不再直接依赖 `system.serializers`，8 条不变量的约束保持。 |
| 默认套件 | 前后均 `1561` 通过、相同 `8` 项失败。默认排除的旧 unit 和 integration 单独检查，前后分别出现相同 `10` 项和 `2` 项收集错误。 |
| 结构化制品 | 八份 YAML 的最终归档版本通过安装包 Schema 与路径复核。历史 Pi 读取结果和本次复核记录见证据目录。 |

Pi 提供侦察和设计线索，实施调用未生成补丁。实际补丁由 Codex 按经确认的方案实施。当前范围内未出现需要执行 `/risk-fix` 的产品失败。反思中的隔离反例属于单独的教学实验。

12 月 9 日使用公开版临时配置和原镜像重跑定向项目，前后测试各 `2 + 6` 通过，7 份响应及 OpenAPI 记录一致。结果见 [Docker 复跑摘要](evidence/04-delivery/docker-targeted-replay.json)。

详细入口见 [coursework/README.md](README.md)。历史前后差异、JUnit 和失败摘要见[历史测试证据](evidence/03-refactor/post-runs/20261207T041601Z-16f82eb7/)，复跑命令见[测试说明](REPRODUCE-LANGUAGE-TESTS.md)。
