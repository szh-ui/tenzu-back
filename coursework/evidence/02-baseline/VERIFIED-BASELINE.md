# 语言列表接口重构前验证基线

- 已验证代码：97e8d271e4787b156a30fd674a5b1052c57a1d7e（分支 coursework/contract-driven-refactor）。
- 运行：2026-12-07 UTC，证据目录 [20261207T031852Z-aa5145ff](runs/20261207T031852Z-aa5145ff/)；原始运行记录的最终标记为 BASELINE_READY。
- 契约：contract:system-languages-get、contract:system-languages-post、contract:system-languages-admin-choice；对应重构范围为 dr-002。
- 本阶段仅运行两组定向 pytest 用例和独立回环 HTTP 检查，未运行项目全量测试。

| 验证 | 结果 | 证据 |
| --- | --- | --- |
| 原项目已有系统测试 | 2 通过，0 失败，0 错误，0 跳过 | [upstream.xml](runs/20261207T031852Z-aa5145ff/upstream.xml) |
| 课程新增行为契约测试 | 6 通过，0 失败，0 错误，0 跳过；包含 Django Admin 所依赖的返回属性检查 | [contract.xml](runs/20261207T031852Z-aa5145ff/contract.xml) |
| Django 测试客户端 | 5 份快照：完整、空列表、默认代码不匹配、其他文字系统及不支持的方法 | [JSON 快照](runs/20261207T031852Z-aa5145ff/http/) |
| 容器内真实 HTTP | Uvicorn 绑定随机本地回环端口，无宿主机端口映射；GET 返回 200，包含 3 个真实语言条目；POST 返回 405 且 Allow: GET | [socket-http.json](runs/20261207T031852Z-aa5145ff/socket-http.json) 与 [执行信息](runs/20261207T031852Z-aa5145ff/socket-http-run.txt) |

## 复现

在上述重构前提交对应的工作树中，使用 Windows PowerShell 7，确认 Docker Desktop 使用本机 desktop-linux 且 docker.exe 在当前 PowerShell 会话的 PATH 中，从仓库根目录执行：

    .\coursework\run-language-baseline-ecr.ps1

脚本构建开发镜像，建立独立 Compose 测试项目，使用隔离 PostgreSQL，并把 JUnit 与五份 Django 测试客户端快照写入新运行目录。全新运行可能需要可用的官方镜像和锁定依赖下载路径。记录运行摘要中的 Compose project 值；下列命令用同一运行创建的测试镜像和项目复现回环 HTTP 验证（用实际值替换 PROJECT）：

    docker --context desktop-linux compose -f coursework/compose.test.ecr.yaml -p PROJECT run --rm --no-deps -T -e PYTHONDONTWRITEBYTECODE=1 test python ../coursework/check-language-http.py

Docker Hub 认证端点连接超时的两次原始尝试保留在本地 runs 目录的 20261207T031144Z-d13058bd、20261207T031557Z-05ba2651。未更改 Docker 或 Windows 全局设置。备用入口仅切换三个镜像来源到 AWS ECR Public 的 Docker Official Images，并在索引和 linux/amd64 镜像摘要两级核对与 Docker Hub 一致；断言、测试和构建指令保持原样。固定摘要和原始/备用文件 SHA-256 见 [镜像来源记录](ecr-image-provenance.json)。

- 实际开发用镜像 ID：sha256:d6af96b573d067ef8107c25fecdb995848ce5cc957205a184fa54f2b05144d9c（linux/amd64）。
- 实际 PostgreSQL 镜像 ID：sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9（linux/amd64）。
- 构建时解析的 GHCR uv 索引摘要：sha256:b22461f453ec935bce4a4c3f81f6a0b108868936a28d19ba268187a561bb27af。
- 环境：Docker Engine 29.10.1、Python 3.14.10、Django 6.1.2、Node 25.9.0、npm 11.12.1。
- pytest 的静态文件目录警告未导致失败；npm 安装锁定依赖时报告 22 条依赖安全警告（5 中等、17 高），未执行超出本次重构范围的依赖升级。
