# Tenzu 语言列表接口重构范围

## 选题与仓库定位

本次选择单个 API 端点的依赖边界重构，范围是 `GET /api/v1/system/languages`。基准业务版本为 `97e8d271e4787b156a30fd674a5b1052c57a1d7e`。

- [repo-inventory.yaml](../docs/agent/api/repo-inventory.yaml) 的 `repo:repo-inventory`，查找 `src/system` 和入口 `src/system/api.py`。
- [architecture.yaml](../docs/agent/api/architecture.yaml) 的 `repo:architecture`，查找 `flow:system-languages-get` 和组件 `component:system-languages-service`。
- [dependency-rules.yaml](../docs/agent/api/dependency-rules.yaml) 的 `dr-002` 只约束语言列表调用链。适用契约为 `contract:system-languages-get`、`contract:system-languages-post` 和 `contract:system-languages-admin-choice`。维持 `invariant:system-languages-001` 至 `008`。

## 变更边界

服务原来通过 `system.serializers` 获取枚举及分类函数，并直接构造 `LanguageSerializer`。方案 A 新增 `src/system/language_info.py`，将数据对象、原枚举和分类逻辑放入同一个中立模块。服务构造 `LanguageInfo`，API 沿用已有 Schema 的属性映射。业务源码范围限 `api.py`、`services.py`、`serializers.py` 和新文件 `language_info.py`。

认证、存储、迁移、i18n、通用 Schema、其他端点、前端及 Django Admin 源码排除在变更范围外。保留原接口的公开访问、状态码与响应字段、空列表行为、排序与并列顺序、默认语言标记、文字方向、缓存和语言目录读取方式。Admin 仍按原顺序读取 `code` 和 `english_name`。文件系统异常和仓库外调用方属于残余风险。

## 验收策略

1. 在业务代码改动前建立基线。先运行原有语言测试和新增契约测试，保存 5 种场景的 HTTP 快照。记录真实回环 GET 与 POST 响应，以及该路由的 OpenAPI 路径与 Schema。
2. 实施后用同一组断言和请求复测。逐项比较状态码、`Allow`、JSON 字段、类型与顺序。GET 响应只包含 `data`，条目保留六个公开字段。POST 保留 `405`、`Allow: GET` 和固定正文。定向测试验证 Admin 属性访问。
3. 审查服务到序列化模块的直接依赖、4 个业务文件的修改范围和测试文件差异。独立校验 YAML，并用默认套件的前后一致性记录排查新增失败。

先看[重构前基线](evidence/02-baseline/VERIFIED-BASELINE.md)，再看[设计评审](evidence/03-refactor/DESIGN-REVIEW.md)和[验收结果](MR-DESCRIPTION.md)。如需回滚，单独撤销实施提交中的业务改动，保留已经建立的基线和测试。
