# dr-002 语言服务解耦：设计评审稿

这是实施前保留的设计评审记录（当时只评审、不实施）。真实 Pi 设计命令为 /refactor-design src/system，范围受限的十次文件读取全部成功；设计输出和状态在 ../01-recon/recon-live/20261207T040426Z-6ae4ffb4。下述独立复核修正了 Pi 没有处理枚举依赖的问题，不应视为尚未运行的代码或测试结果。

## 当前源码证明的事实

- src/system/api.py:33–42 的 GET 入口用 BaseDataSchema[list[LanguageSerializer]]、auth=None 和 by_alias=True，调用 get_available_languages_info()。
- src/system/services.py:25–33、47–64 导入 HTTP Schema 与枚举分类，构造每个对象，并缓存、比较完整默认语言代码、按 ScriptType 顺序与名称 title() 排序。
- src/system/serializers.py:26–63 同时定义两个枚举、分类函数和对外 Schema。只把分类函数移出，而服务继续导入此处枚举，仍然违反所提 dr-002。
- src/users/admin.py:131–132 依赖返回项的 code、english_name 属性与原排列；原有测试还调用服务的 cache_clear。
- src/base/serializers/__init__.py:28–49 已支持 from_attributes=True、camelCase 别名、按字段名校验及原列表包装。无需全局修改。
- 仓库内没有 serializer 模块之外的直接枚举或分类函数导入（服务除外）。仓库外消费者无法核实，保留旧模块符号再导出可低成本兼容。

## 方案 A（推荐）：中立具名对象，沿用既有 HTTP 属性映射

1. 新建 src/system/language_info.py：普通具名 dataclass LanguageInfo，声明既有六个蛇形字段；同时放置现有 ScriptType、TextDirection 和纯 get_script_type 分类器。不得改变枚举值、顺序、归类集合或 other fallback。
2. src/system/services.py 改为只依赖中立模块，构造 list[LanguageInfo]。保留 lru_cache、cache_clear、外层 list、默认语言比较、RTL 与排序；不要无理由冻结条目或把外层改成 tuple。
3. src/system/serializers.py 继续定义 LanguageSerializer，字段、类型、别名与响应模型不变；从中立模块导入枚举，并保留已有枚举/分类函数的旧模块导入路径。
4. src/system/api.py 保留 Ninja 响应声明、公开身份、路由及调用；在需要更新类型标注时仅标注实际返回类型。先验证已有 from_attributes 属性映射，不改 global Schema。Admin 文件不改。
5. Pydantic 校验将只属于 API 边界；源对象从类型已知的 Locale 与设置生成。对非预期错误输入的校验时机可能变化，须显式复核，不新增吞异常或改变 locale 读取。

## 方案 B：同一中立具名对象，API 显式组装 Schema

在 API 内对每项调用 LanguageSerializer.model_validate，或用受控映射显式传入既有六字段；其余边界同 A。优点是转换点更直观；缺点是新增转换代码并在每次 HTTP 请求重复生成 Schema 实例。若 A 的属性映射未能通过实际兼容验证，可优先采用 B。不要改成 dict：现有 Admin 访问属性，而非映射键。

## 验收与回滚

- 当时的实施前门槛是补存该 GET 路径的 OpenAPI 结构证据；该证据随后在实际改代码之前已录得，见包内 evidence/before/openapi.json。
- 同一验证环境复跑 2 个上游相关测试、6 个既有契约/属性测试、5 份客户端响应快照，以及独立回环 GET 200／POST 405。逐项比较字段、类型、异写/文字方向、排序、空列表、状态码、Allow 和响应体。OpenAPI 对比公开路由、认证、Schema 字段及类型。
- 新增兼容断言时，不削弱已有测试。核对 Admin 选项属性与原顺序、服务缓存命中及 cache_clear、服务不再导入 system.serializers。重构后另跑项目默认完整套件，并说明其 pytest.ini 默认排除项。
- 在独立本地实现提交中只改上述范围；需要回滚时只回滚该实现提交，不动基线提交或已有证据。远程推送和提交课程平台另须确认。
