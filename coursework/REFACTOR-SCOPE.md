# Tenzu 语言列表 API 的服务层与序列化层解耦重构

| 项目 | 内容 |
| --- | --- |
| 基准业务版本 | `97e8d271e4787b156a30fd674a5b1052c57a1d7e` |
| 入口及拟修改范围 | `GET /api/v1/system/languages`，涉及 `src/system/api.py`、`src/system/services.py`、`src/system/serializers.py`，必要时增加同包简单数据类型。 |
| 契约 ID | `contract:system-languages-get`（原 ep-001）、`contract:system-languages-post`（原 ep-002）、`contract:system-languages-admin-choice`（新增）。 |
| 不变量和依赖 | `invariant:system-languages-001` 至 `008`（原 inv-001 至 inv-008），局部拟议约束 `dr-002`。 |

## 选题调整和待确认决策

原计划仅移动分类函数。重构前服务在第 49 行已经主动按通用代码分类，但该函数仍定义在序列化模块第 41 行。服务在第 25–29 行导入序列化模块，在第 53 行构造 `LanguageSerializer`。只移动分类函数仍会留下对输出 schema 的依赖。

建议服务返回轻量具名数据对象，类型留在同一功能范围内。API 使用现有 `LanguageSerializer` 和 `BaseDataSchema` 完成 HTTP 输出，分类与排序留在服务侧。Auth、Users 的服务也构造序列化对象，因此只为此接口提出这个约束。其价值是让同一份数据同时服务于 HTTP 和 Django Admin，便于各自独立验证。

Django Admin 已在 `src/users/admin.py:131–132` 用 `lang.code` 和 `lang.english_name` 构建选项。拟议类型必须保留这两个属性及其值和顺序，Admin 文件不纳入业务修改。是否以具名数据类替换内部返回类型，以及是否让现有 schema 通过 `from_attributes=True` 读取它，等基线通过后提交用户确认。在仓库 `src` 下已检索调用方，仓库外调用情况未知。

## 保留的行为

- GET 公开可访问，成功响应只有一个顶层 `data` 字段。每项字段为 `code`、`name`、`englishName`、`scriptType`、`textDirection`、`isDefault`，全部必填且非 null。前五项为字符串，最后一项为布尔值。普通名称未设最小长度。
- 先按原 `ScriptType` 顺序，再用本地名称的 Python `.title()` 比较，并列保持来源顺序。默认标记比较完整语言代码。分类读取通用语言代码，未匹配时使用 `other`。方向由 `bidi` 决定。空语言表返回 `{"data":[]}`。
- POST 拒绝行为按框架源码和现有断言预期为 405、`Allow: GET` 和固定正文，待实际运行确认。
- 保持 i18n 目录读取、缓存及异常行为。存储、迁移、认证、前端、其他端点和排序算法均排除。文件系统读异常属于残余风险。

## 验证及回滚

在业务基准代码上获取有退出码和 JUnit 数量的原有测试及新测试结果，实测五份 HTTP 快照。新增第六个非 HTTP 用例验证 Admin 所需属性及并列排序。通过后将基线材料独立提交 Git 并请用户确认设计。实施后使用相同测试，比较全部快照并运行完整套件。若业务改动已提交，使用 `git revert` 回退只包含业务变化的提交，再运行相同测试。


## 实施与验收状态（2026-12-07）

已按确认的方案 A 在本地实施。新增 src/system/language_info.py，现有服务与序列化分别使用中立类型，API 仅调整返回注解。Admin、通用 Schema、i18n 以及测试均未修改。上述原代码行号指重构前历史基线；当前实现与证据行号见 docs/agent/api。

实测：重构前后原有 2 项与契约/Admin 6 项通过。五份 Django 客户端快照、真实回环 GET/POST 和 OpenAPI 字节一致。默认测试前后各 1561 通过、同样 8 失败；主动尝试的旧 unit / integration 前后同样分别有 10 / 2 项收集错误。这些异常未改断言或安装额外依赖来掩盖，详见 post-runs 的定向与全量对照。

实现尚未建立新提交，没有推送或创建 MR；待课程材料与最终提交授权确认。
