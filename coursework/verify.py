"""Check the course YAML profile and cross-check independently collected evidence."""
from pathlib import Path
import json
import subprocess
import sys

import yaml

course = Path(__file__).resolve().parent
root = course.parent
docs = {p.stem: yaml.safe_load(p.read_text()) for p in (root / "docs/agent/api").glob("*.yaml")}
contract = docs["contracts"]
inventory = docs["repo-inventory"]
assert inventory["commit"] == contract["baseline"]
assert all((root / path).exists() for path in inventory["paths"])
rules = docs["invariants"]
assert rules["policy"] == "locked"
entries = rules["invariants"] + docs["dependency-rules"]["rules"]
ids = {entry.get("key",entry["id"]) for entry in entries}
assert len(ids) == len(entries)
for entry in entries + [contract["languages"], contract["story"]]:
    if "evidence" in entry:
        assert (root / entry["evidence"]).is_file()
for entity in docs["data-model"]["entities"]:
    assert (root / entity["source"]).is_file()
for flow in docs["architecture"]["execution_flows"]:
    for name in flow["chain"]:
        path = root / "src" / name.replace(".", "/")
        assert path.with_suffix(".py").exists() or (path / "__init__.py").exists(), name
a, b = [course / "evidence" / x for x in ("before", "after")]
subprocess.run([sys.executable, course / "compare-language-api.py", a, b], check=True)
for file in ("socket.json", "openapi.json", "cases.json"):
    assert (a / file).read_bytes() == (b / file).read_bytes(), file
before, after = [json.loads((p / "summary.json").read_text()) for p in (a, b)]
for target in ("focus", "default"):
    assert before[target]["outcome_digest"] == after[target]["outcome_digest"]
    assert int(after[target]["failures"]) == int(after[target]["errors"]) == 0
assert after["totals"]["covered_lines"] and after["totals"]["covered_branches"]
cases = json.loads((a / "cases.json").read_text())
passed = [row[1] for row in cases if row[-1] == "passed"]
for key, value in contract["story"]["cases"].items():
    assert f"test_transition_contract[{key}-{value}]" in passed
for risk in docs["risk-register"]["risks"]:
    assert risk["rule"] in ids
    assert risk["test"] == "test_imports" or any(risk["test"] in name for name in passed)
mutants = json.loads((course / "evidence/mutations.json").read_text())
assert {m["id"] for m in mutants} == {f"M{i:02}" for i in range(1, 12)}
assert all(m["rule"] in ids and m["outcome"] == "detected" for m in mutants)
print(len(docs), "YAML files loaded,", len(ids), "rules,", len(mutants), "mutations detected")
