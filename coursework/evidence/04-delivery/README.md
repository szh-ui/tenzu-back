# 最终交付核查

2026 年 12 月 9 日，独立程序用 `pi-agent-codebase-workflows 0.6.1` 安装包的 Schema 验证八份实际 YAML。证据路径和本制品内的 `ev:` 引用通过检查。八条不变量与实施版本相同，4 个业务文件 SHA-256 与已验证源码一致，契约测试在基线与实施版本的 Git blob 相同。归档的五组客户端快照、实际 HTTP 和 OpenAPI 也已做离线对照。[机器复核](final-verification.json)

同日，使用已安装的 `/validate-structured-docs` 模板向 Pi 提供八份 YAML 的实际文本和上述机器报告。已从扩展后的用户事件逐份核对输入。Pi 进程没有工具调用。模型声称另行读取 Schema 文件，事件记录与该说法不符。它判断 `architecture.yaml` 必须把每个证据文件加入 `components`，但安装包 Schema 无此约束，该 YAML 已通过机器校验。它还同时声称有一项失败和八项通过。最终结论以可复核的机器结果和源码核查为准。[执行摘要](pi-final-review-audit.json) · [模型回复](pi-final-review-output.md)

使用原测试镜像和公开版的运行期临时配置，在两个新的隔离 Compose 项目中复跑了前后版本。定向套件两边均为 `2 + 6` 项通过，五份客户端快照、回环 HTTP 和 OpenAPI 共 7 项逐字节相同。首次补跑因快照目录未预建而中断，随后在空目录中重跑，测试断言保持原样。[Docker 复跑摘要](docker-targeted-replay.json)

默认全量测试和旧目录收集错误见[历史运行记录](../03-refactor/post-runs/20261207T041601Z-16f82eb7/)。`/risk-fix` 的实施门槛是注册风险或对应失败测试，本次没有需要修复的范围内产品失败。个人反思中的故意反例在独立的合成用例中复核。
