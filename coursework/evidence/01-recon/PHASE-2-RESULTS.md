# 阶段 2：Pi 工作流执行与人工复核

Pi 1.7.0，工作流包 0.6.1，模型 dashscope/qwen-plus。正式分支 coursework/contract-driven-refactor，基线提交 566b4d99ebb58a51aaaf7615443d98b1bb3fe139。所有 Pi 命令在只读、限范围模式执行，没有让模型写入已有制品或业务代码；进程成功退出不等于制品合格。

| 请求命令 | 实际执行与复核 |
| --- | --- |
| /recon-01-inventory | 初次长时间重复读取，中止并保留不完整记录；后续模型先误报原有库存文件不存在，精确路径复核后改正，但最终仍未交付三份候选 YAML，不计成果通过。 |
| /recon-02-architecture | 返回草稿，捕获文本无法通过 YAML 解析，且对并发模型的断言未得到充分源码证据。已有 architecture.yaml 保留。 |
| /recon-03-data-invariants | data-model 草稿能解析并过 Schema，但误称 Locale 不可变、服务结果每次请求重建，且无保留期限依据；invariants 草稿不能解析，且擅自改 ID 并引用不存在证据。未采用。 |
| /recon-04-dependency-rules | 确认 dr-002 对应已有 service→serializer 依赖，但 dependency-rules 和 design-issues 草稿均不能解析。已有规则保留。 |
| /recon-10-risk-tests | 找到实际基线 2+6、五份客户端快照和两个回环 HTTP 案例；草稿不能解析且沿用过期阻塞。已有策略仅由独立复核修正基线事实。 |
| /validate-structured-docs | 初轮虽标 PASS，却只查 Schema 定义；精确范围重试虽声称已读八份，但工具结果显示八份实例读取均因多拼一层目录而失败，错误判定缺包络字段。两轮均不算完成实例审查。 |

- 正常启动及每条模板事件：目录 recon-live/20261207T035636Z-033980f6。早期捕获有中文编码噪声，保留原始证据，不将其混同于源码事实；不得采用不可解析草稿。
- 首次中止证据：目录 recon-live/20261207T034631Z-0e3c464c。
- 第一次有最终响应但无库存制品：目录 recon-live/20261207T035425Z-2c067574。
- 第二次验证器输出及后续设计证据：目录 recon-live/20261207T040426Z-6ae4ffb4。
- 独立使用安装包 JSON Schema 2020-12 验证八份实际 YAML，8/8 通过。选定字段共定位 82 处本地证据引用、30 处类型化交叉引用和 76 处证据相对路径，未找到缺失项。该程序检查不证明所有文义、覆盖或源码因果声明。
- 新增 validation-baseline.yaml 与 project-intent.yaml 根据已验证基线、README 和课程范围独立整理，不能算 Pi Pass 1 的产出。独立修正 repo-inventory.yaml 与 testing-strategy.yaml 的过时基线事实；保留原字节文件、前后 SHA-256 和统一 diff。现有架构、契约、不变量与依赖规则均未被候选覆盖。

设计仅提案，不含业务实现。用户需要决定服务对象和 HTTP 边界映射做法后再继续。
