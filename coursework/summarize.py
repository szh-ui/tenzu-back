"""Export test evidence without developer paths, secrets or raw tracebacks."""
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree

root = Path(__file__).resolve().parent
phase = sys.argv[1]
raw = root / "results" / phase
dest = root / "evidence" / phase
dest.mkdir(parents=True, exist_ok=True)


def save(name, data):
    (dest / name).write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


summary = {}
for target in ("focus", "default"):
    suite = ElementTree.parse(raw / f"{target}.xml").find("testsuite")
    rows = []
    for case in suite.iter("testcase"):
        status = next((s for s in ("skipped", "error", "failure") if case.find(s) is not None), "passed")
        rows.append([case.get("classname"), case.get("name"), status])
    assert len(rows) == int(suite.get("tests")) > 0
    summary[target] = {key: suite.get(key) for key in ("tests", "errors", "failures", "skipped", "time")}
    summary[target]["passed"] = sum(row[-1] == "passed" for row in rows)
    summary[target]["non_passes"] = [row for row in sorted(rows) if row[-1] != "passed"]
    summary[target]["outcome_digest"] = hashlib.sha256(json.dumps(sorted(rows)).encode()).hexdigest()
    if target == "focus":
        save("cases.json", sorted(rows))
coverage = json.loads((raw / "coverage.json").read_text())
summary["coverage"] = {path: {k: item[k] for k in ("summary", "missing_lines", "missing_branches")}
                       for path, item in coverage["files"].items()}
summary["totals"] = coverage["totals"]
for p in [raw / "socket.json", raw / "openapi.json", *sorted((raw / "http").glob("*.json"))]:
    save(p.name, json.loads(p.read_text()))
save("summary.json", summary)
print(phase, summary["focus"]["passed"], summary["default"]["passed"], summary["totals"])
