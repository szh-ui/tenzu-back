# Tenzu 契约驱动重构课程交付

作业选题是语言列表 API 的服务层与 HTTP 序列化解耦。业务范围、规则和可复核证据如下。

| 阶段 | 交付物 | 证据 |
| --- | --- | --- |
| 第 1 周 | [重构范围](REFACTOR-SCOPE.md) | [Pi 侦察与人工复核](evidence/01-recon/PHASE-2-RESULTS.md)、[结构化制品](../docs/agent/api/) |
| 第 2 周 | [重构前验证基线](evidence/02-baseline/VERIFIED-BASELINE.md) | [阶段 YAML diff](evidence/01-recon/structured-docs-before-after.diff)、[基线运行工件](evidence/02-baseline/runs/20261207T031852Z-aa5145ff/) |
| 第 3 周 | [MR 验收说明](MR-DESCRIPTION.md) | [设计审查](evidence/03-refactor/DESIGN-REVIEW.md)、[重构前后对照](evidence/03-refactor/post-runs/20261207T041601Z-16f82eb7/)、[工作流记录](evidence/WORKFLOW-FINAL-STATEMENT.md)、[最终证据核查](evidence/04-delivery/) |
| 第 4 周 | 个人报告随课程提交包交付 | [反思所用补充实验](evidence/05-comparison/)、[历史 Pi 执行记录](evidence/pi-workflow-audit.json) |

复现说明见 [REPRODUCE-LANGUAGE-TESTS.md](REPRODUCE-LANGUAGE-TESTS.md)。历史实验先建立基线，再实施重构。公开分支保留业务源码、契约测试与阶段顺序。提交身份已脱敏，Compose 使用运行期临时值。历史实验记录里的本地提交号仍用于定位采集时点。
