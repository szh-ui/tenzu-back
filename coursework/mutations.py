"""Run one targeted pytest invocation per isolated source mutation."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
LANG = "src/system/services.py"
STORY = "src/stories/stories/services/__init__.py"
OCC = "src/base/occ/repositories.py"
PAYLOAD = "tests/system/test_languages_contract.py::test_list_languages_full_payload"
TRANSITION = "tests/stories/stories/test_transition_contract.py::test_transition_contract"
CASES = [
    ("M01", "L1", "src/system/serializers.py", "    code: str", "    internal: str = 'fixture'\n    code: str", PAYLOAD),
    ("M02", "L2", LANG, "x.name.title()", "x.name", PAYLOAD),
    ("M03", "L3", LANG, "loc.code == settings", "loc.generic_lang_code == settings", PAYLOAD),
    ("M04", "L5", LANG, "if loc.bidi else", "if not loc.bidi else", PAYLOAD),
    ("M05", "L4", LANG, "@functools.lru_cache", "@functools.lru_cache(maxsize=0)", "tests/system/test_language_depth.py::test_cache_and_read_failure"),
    ("M06", "dr-002", LANG, "import functools", "import functools\nfrom system import serializers", "coursework/test_architecture.py::test_imports[dr-002]"),
    ("M07", "S2", STORY, 'status_id=status_id, filters={"workflow_id": story.workflow_id}', 'status_id=status_id, filters={}', TRANSITION + "[foreign_status-400]"),
    ("M08", "S3", STORY, 'filters={"project_id": story.project_id, "id": workflow_id}', 'filters={"id": workflow_id}', TRANSITION + "[foreign_workflow-400]"),
    ("M09", "S5", OCC, "filter(id=id, version=current_version)", "filter(id=id)", TRANSITION + "[stale_title-400]"),
    ("M10", "S6", STORY, 'elif "status" in update_values:', 'elif "status" not in update_values:', TRANSITION + "[move-200]"),
    ("M11", "S5", OCC, "filter(id=id)", "filter(id=id, version=current_version)", TRANSITION + "[stale_status-200]"),
]


def run_case(base, case):
    name, rule, filename, original, replacement, node = case
    path = base / filename
    content = path.read_text()
    assert content.count(original) == 1, name
    report = base / (name + ".xml")
    arguments = [sys.executable, "-B", "-m", "pytest", "--tb=short", "--junitxml", str(report)]
    cwd = base
    if not node.startswith("coursework/"):
        cwd = base / "src"
        arguments.extend(["-n", "0", "--reuse-db", "-o", "addopts=--ds=tests.settings_test"])
    env = os.environ.copy()
    env.pop("DJANGO_SETTINGS_MODULE", None)
    try:
        path.write_text(content.replace(original, replacement))
        result = subprocess.run(arguments + [node], cwd=cwd, env=env, capture_output=True, text=True)
    finally:
        path.write_text(content)
    verdict = "error"
    reason = ""
    if report.exists():
        suite = ElementTree.parse(report).find("testsuite")
        failure = suite.find(".//failure")
        if result.returncode == 0 and suite.get("tests") == "1" and suite.get("skipped") == "0":
            verdict = "survived"
        elif result.returncode == 1 and failure is not None and suite.get("errors") == "0":
            reason = failure.get("message", "").splitlines()[0]
            if "assert" in reason.lower() or "expected" in reason.lower():
                verdict = "detected"
    if verdict == "error":
        print(result.stdout[-1200:], result.stderr[-300:])
    return dict(id=name, rule=rule, test=node, outcome=verdict, reason=("AssertionError: unexpected successful Story update" if "projectId" in reason else reason[:160]))


def main():
    (ROOT / "coursework/results").mkdir(exist_ok=True)
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        shutil.copytree(ROOT / "src", base / "src", ignore=shutil.ignore_patterns("node_modules", "__pycache__", ".pytest_cache"))
        shutil.copytree(ROOT / "docs/agent", base / "docs/agent")
        (base / "coursework").mkdir()
        shutil.copy(ROOT / "coursework/test_architecture.py", base / "coursework")
        for case in CASES:
            record = run_case(base, case)
            results.append(record)
            print(record, flush=True)
    (ROOT / "coursework/results/mutations.json").write_text(json.dumps(results, indent=2) + "\n")
    return int(any(row["outcome"] != "detected" for row in results))


if __name__ == "__main__":
    raise SystemExit(main())
