#!/usr/bin/env bash
set -eu
label=${1:?choose before or after}
out="$PWD/coursework/results/$label"
mkdir -p "$out/http"
cd src
python manage.py check
python manage.py migrate --noinput >"$out/migrate.log"
python manage.py compilemessages >"$out/messages.log"
python ../coursework/check-language-http.py >"$out/socket.json"
python ../coursework/check-language-openapi.py >"$out/openapi.json"
export TENZU_COURSEWORK_SNAPSHOT_DIR="$out/http"
python -m pytest -n 0 --tb=short tests/system tests/stories/stories --cov=system --cov=stories.stories.services --cov-branch --cov-report=term-missing --cov-report=json:"$out/coverage.json" --junitxml="$out/focus.xml" >"$out/focus.log" 2>&1
unset TENZU_COURSEWORK_SNAPSHOT_DIR
python -m pytest -n 4 --tb=short --junitxml="$out/default.xml" . >"$out/default.log" 2>&1
