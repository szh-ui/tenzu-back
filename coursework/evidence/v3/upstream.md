# 教师源码与冻结基线对照

教师 GitLab 的 HEAD 指向 production，实际读取提交 7a04f09c4bf2c172db714ccc08de035332cdf359。对照原始 production f7e8371，仅规范化 CRLF。教师分支保留在本地单独目录。

| 路径 | 对照 |
|---|---|
| \`src/system/api.py\` | 相同 |
| \`src/system/services.py\` | 相同 |
| \`src/system/serializers.py\` | 相同 |
| \`src/users/admin.py\` | 相同 |
| \`src/stories/stories/api/__init__.py\` | 相同 |
| \`src/stories/stories/api/validators.py\` | 相同 |
| \`src/stories/stories/services/__init__.py\` | 相同 |
| \`src/stories/stories/repositories.py\` | 相同 |
| \`src/base/occ/repositories.py\` | 相同 |
| \`src/base/db/models/__init__.py\` | 相同 |
| \`src/auth/api/__init__.py\` | 相同 |
| \`src/configurations/settings.py\` | 相同 |
| \`src/configurations/urls.py\` | 相同 |
| \`buildrun/docker/tenzu/Dockerfile\` | 相同 |
| \`buildrun/docker/tenzu/requirements/commons.in\` | 相同 |
| \`buildrun/docker/tenzu/requirements/devel.txt\` | 相同 |

教师通知的部署环境为 Ubuntu 22.04、PostgreSQL 16。读取的教师仓库开发容器模板使用 PostgreSQL 17，镜像定义为 Python 3.14。作业复验采用已安装的 PostgreSQL 18；实际运行信息与通知分开记录。未访问教师部署实例。
