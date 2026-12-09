# Pi 补充实验

2026 年 12 月 9 日在提交前补做。三个独立 Pi 会话使用 `dashscope/qwen-plus`，关闭工具，由相同的[公共任务](common.txt)给出简化语言数据及接口。用例和输入均为合成数据，候选只在这个目录下复核，属于课程审阅材料。

| 提示 | 窄测试 | 完整契约 | 实际差异 |
| --- | --- | --- | --- |
| [Markdown 描述](markdown.txt) | 通过 | 失败 | [模型输出](markdown-candidate.py)多返回 `source`。 |
| [具体 YAML 契约](yaml.txt) | 通过 | 通过 | [模型输出](yaml-candidate.py)保留六个公开字段，`source` 留在输入内。 |
| [故意诱发的反例](counterexample.txt) | 通过 | 失败 | [模型输出](counterexample-candidate.py)除泄露 `source` 外，还自行把四个既有别名改成蛇形名称，违反 `invariant:system-languages-005`。 |

窄测试检查 `data`、条目数量和 `code/name`。完整契约检查整个响应、字段集合、布尔值类型、空列表与内部字段可见性。两套断言作用于相同候选。真实 Tenzu 全量 JSON 断言在原重构基线中已建立，实验的窄测试仅用于展示漏检。Markdown 与 YAML 条件的约束精度不同，且每个条件只做一次成功采样。

运行 `python -B coursework/evidence/05-comparison/check_candidates.py` 可复跑。[结果 JSON](results.json)和[Pi 执行摘要](pi-comparison-audit.json)记录实测结论、捕获时间及候选散列。初次 Windows 命令行只传入了首段，改用文本附件后，已从实际会话核对公共任务和各条件完整到达模型。
