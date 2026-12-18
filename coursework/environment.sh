# Source from the project root. Requires an isolated PostgreSQL socket.
export TENZU_DB__NAME=tenzu_v2 TENZU_DB__USER="$(id -un)"
export TENZU_DB__PORT=55440 TENZU_DB__HOST="${TENZU_TEST_SOCKET:?set TENZU_TEST_SOCKET}"
export TENZU_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export TENZU_TOKENS__SIGNING_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export TENZU_STORAGE__AWS_STORAGE_BUCKET_NAME=tenzu-local-fixture
export TENZU_EVENTS__REDIS_HOST=localhost
export DJANGO_SETTINGS_MODULE=tests.settings_test
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/coursework/py312"
export PYTHONPYCACHEPREFIX="$PWD/coursework/results/pycache"
