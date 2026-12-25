# 从 production 源码复跑

> 此文保留第二版历史。第三版从 [REPRODUCE-v3.md](REPRODUCE-v3.md) 开始。Python 3.12 默认套件前后各 1,588 项，聚焦各 113 项。第三版双侧测试及证据见 [验收记录](evidence/v3/acceptance.md)。

使用 Linux 或 WSL Ubuntu 的普通用户。下列步骤在全新目录执行。需要 Python 3.12（含头文件和 venv）、PostgreSQL 18、Node.js、npm、gettext、en_US.UTF-8、C 编译工具、pkg-config、libpq-dev、libldap2-dev、libsasl2-dev、libxmlsec1-dev。安装后用 locale -a 确认 en_US.utf8。课程包的源码目录已经包含候选实现。复测基线应使用 PR 中 test 提交的全新副本，候选使用 refactor 提交或 ZIP 源码，分别运行。建议路径不含空格。

## 建立本机隔离环境

在源码根目录执行，只初始化一次。新建私有目录，数据库仅开放 Unix 套接字。已有 55440 端口的集群请勿复用。

```bash
export LAB="$(mktemp -d)"
export PATH=/usr/lib/postgresql/18/bin:$PATH
mkdir -m 700 "$LAB/socket"
export TENZU_TEST_SOCKET="$LAB/socket"
initdb -D "$LAB/db" --locale=en_US.UTF-8 --encoding=UTF8 -A trust
pg_ctl -D "$LAB/db" -o "-k $LAB/socket -h '' -p 55440" -l "$LAB/db.log" start
createdb -h "$LAB/socket" -p 55440 tenzu_v2
python3.12 -m venv "$LAB/runtime"
source "$LAB/runtime/bin/activate"
python -m pip install -r coursework/requirements-312.txt
python -m pip check
python -m pytest --version
```

依赖源为 buildrun/docker/tenzu/requirements/devel.in 引入的 commons.in 和测试依赖，按同目录 devel.txt 固定版本。实测使用 uv pip 安装、pip check 复核，额外加入 uuid6、PyYAML 与 jsonschema 等。requirements-312.txt 由实际环境 pip list --format=freeze 导出。上述 pip 命令为等价安装入口。构建脚本未调用容器。

## 验证两个版本

保持同一终端和虚拟环境，在两个源码目录各执行一次。基线令 phase=before，重构后令 phase=after。重复运行请换新目录，测试使用排他写入防止快照覆盖。先完成一侧再运行另一侧，测试会重建专用测试库。

```bash
phase=before
(cd src/scripts && npm ci)
source coursework/environment.sh
bash coursework/checks.sh "$phase"
python coursework/summarize.py "$phase"
env -u DJANGO_SETTINGS_MODULE python -m pytest -q coursework/test_architecture.py
```

checks.sh 依次执行 Django check、migrate、compilemessages，在回环随机端口启动 ASGI 并读取 HTTP 与 OpenAPI，然后用 pytest 执行聚焦集和仓库默认集。使用 tests.settings_test、真实 PostgreSQL、本地文件存储、进程内事件后端。若需手动查看，可在 src 下运行 python manage.py runserver 127.0.0.1:8000 --noreload。请勿将课程配置暴露到公网。

初始架构检查预期 dr-002 违规，dr-006 的新模块尚不存在。将基线生成的 coursework/evidence/before 复制到候选的同一位置，保留候选自己的 after。在候选根目录执行下列命令。若用压缩包直接核对证据，可跳过重新生成和复制。

```bash
python coursework/mutations.py
cp coursework/results/mutations.json coursework/evidence/
python coursework/verify.py
python coursework/evidence/05-comparison/check_candidates.py
python coursework/validate_schemas.py "$HOME/.pi/agent/npm/node_modules/pi-agent-codebase-workflows/skills/_shared/references/schemas"
pg_ctl -D "$LAB/db" stop
```

最后一项 Python 校验需要先运行 pi install npm:pi-agent-codebase-workflows，实测版本 0.6.1。若 Pi 安装位置不同，将参数改成实际 schemas 目录。课程测试只读取 docs/agent/api 中对应 YAML。禁止修改锁定规则来适应候选输出。

## 兼容边界及附加探测

Python 3.12 导入部分 production 文件时会提前解析 TYPE_CHECKING 下的类型、Generator 和字典联合注解。coursework/py312/sitecustomize.py 在导入时对匹配源码延迟求值，给邮件验证器的 lower 调用显式提供一元签名，并通过 uuid6.uuid7 和路径 MIME 类型适配补齐接口。变更仅在课程环境生效。两侧使用同一脚本，不涉及数据表迁移文件、状态或权限分支。未验证所有未来 Python 版本与此兼容层等价。

src/pytest.ini 排除两个旧目录。以下探测清除忽略选项，允许收集出错后继续执行其余能加载的测试。该命令独立计数，必须在关闭数据库前执行。

```bash
(cd src && TENZU_DB__NAME=tenzu_legacy_probe python -m pytest -o addopts='--ds=tests.settings_test' --continue-on-collection-errors --tb=line -q tests/unit tests/integration)
```
