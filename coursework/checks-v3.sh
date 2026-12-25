#!/usr/bin/env bash
set -eu
phase=$1
out="$PWD/coursework/results/v3-$phase"
mkdir -p "$out"
mkdir "$out/story" "$out/http"
cd src
export TENZU_STORY_SNAPSHOTS="$out/story" TENZU_COURSEWORK_SNAPSHOT_DIR="$out/http"
python -m pytest -n 0 --tb=short tests/system tests/stories/stories \
    --cov=system --cov=stories.stories.services --cov-branch \
    --cov-report=json:"$out/coverage.json" --junitxml="$out/focus.xml"
unset TENZU_STORY_SNAPSHOTS TENZU_COURSEWORK_SNAPSHOT_DIR
python -m pytest -n 4 --tb=short --junitxml="$out/default.xml" .
