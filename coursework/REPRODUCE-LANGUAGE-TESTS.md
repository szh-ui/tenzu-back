# 复现语言列表验证

## 下载交付包后直接复核

进入 `tenzu-back` 源码目录，用 Python 3 运行下列两条命令。它们不会启动 Django 或 Docker。

```powershell
python -B coursework/compare-language-api.py coursework/evidence/02-baseline/runs/20261207T031852Z-aa5145ff/http coursework/evidence/03-refactor/post-runs/20261207T041601Z-16f82eb7/http
python -B coursework/evidence/05-comparison/check_candidates.py
```

第一条期望报告 5 组场景、0 差异。重构前后的真实 HTTP、OpenAPI 和 JUnit 报告也在上述前后运行目录中。第二条复查个人反思引用的教学对照。`results.json` 保存了原来的逐项判定。

## 从 GitHub 复跑接口测试

从 PR 的三个提交中分别取基线和最终版本到两个干净的工作目录。基线版本运行时，可从最终版复制单独新增的 `coursework/check-language-openapi.py`，只用于采集 OpenAPI。两边分别使用独立 Compose 项目，将以下 `PROJECT` 分别替换为例如 `tenzu-replay-before` 和 `tenzu-replay-after`。

```powershell
.\coursework\Initialize-TestEnvironment.ps1
New-Item -ItemType Directory coursework/replay-http
docker compose -f coursework/compose.test.ecr.yaml -p PROJECT build test
docker compose -f coursework/compose.test.ecr.yaml -p PROJECT run --rm test sh -ec 'cd scripts && npm ci && cd .. && python manage.py compilemessages --settings=tests.settings_test'
docker compose -f coursework/compose.test.ecr.yaml -p PROJECT run --rm test pytest -n 0 tests/system/test_api.py tests/system/test_services.py
docker compose -f coursework/compose.test.ecr.yaml -p PROJECT run --rm -e TENZU_COURSEWORK_SNAPSHOT_DIR=/repo/coursework/replay-http test pytest -n 0 tests/system/test_languages_contract.py
docker compose -f coursework/compose.test.ecr.yaml -p PROJECT run --rm test python ../coursework/check-language-http.py
docker compose -f coursework/compose.test.ecr.yaml -p PROJECT run --rm test python ../coursework/check-language-openapi.py
```

每次采集需使用新的空目录，测试用独占创建方式保护已有快照。把两边的 `coursework/replay-http` 传给 `compare-language-api.py`。Compose 使用独立 PostgreSQL，回环探测不会对宿主机发布端口。重跑前记录实际镜像 ID。默认全量套件可在同一容器环境下运行 `pytest -n 4 -o cache_dir=/tmp/tenzu-pytest-cache .`。历史默认套件两侧均有 8 项相同失败。`tests/unit` 和 `tests/integration` 默认排除，单独收集的错误另有记录。

原始 `run-language-post-refactor.ps1` 是历史采集脚本，绑定原来的本地基线提交号和已存在的镜像。公开提交或新环境使用上面的容器命令。公开版 Compose 从当前 PowerShell 进程取得一次性测试配置。历史镜像摘要及 UV 固定过程见 [UV 固定记录](evidence/02-baseline/UV-PIN-PROVENANCE.json)。
