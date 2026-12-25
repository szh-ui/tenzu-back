"""Controlled failures of the acceptance mechanism in a disposable copy."""
import json
from pathlib import Path
import shutil

import pytest
import yaml

from v3_gate import DOC, MODULES, architecture, lock_files, references

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "coursework/contract-lock.json").read_text())
TRACE = yaml.safe_load((ROOT / "coursework/case-trace.yaml").read_text())


@pytest.fixture
def candidate(tmp_path):
    evidence = {item[key].split("::")[0] for item in TRACE["rules"] for key in ("source", "test")}
    for name in set(LOCK) | set(MODULES.values()) | evidence:
        dest = tmp_path / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, dest)
    return tmp_path


@pytest.mark.parametrize("mutation,target", [
    ("delete contract", DOC + "contracts.yaml"),
    ("relax invariant", DOC + "invariants.yaml"),
    ("delete test", "src/tests/stories/stories/test_transaction_contract.py"),
    ("co-edit implementation", DOC + "contracts.yaml"),
])
def test_frozen_gate(candidate, mutation, target):
    assert lock_files(candidate, LOCK) == []
    path = candidate / target
    if mutation.startswith("delete"):
        path.unlink()
    elif mutation == "relax invariant":
        path.write_text(path.read_text().replace("locked: true", "locked: false", 1))
    else:
        path.write_text(path.read_text().replace("stale_status: 200", "stale_status: 400"))
        services = candidate / "src/base/occ/repositories.py"
        services.write_text(services.read_text().replace("filter(id=id)", "filter(id=id, version=current_version)"))
        assert services.read_text().count("filter(id=id, version=current_version)") == 2
    assert f"lock: {target}" in lock_files(candidate, LOCK)


def test_invalid_reference(candidate):
    assert references(candidate, TRACE) == []
    invalid = {"rules": [dict(TRACE["rules"][0], source="src/nowhere.py::unstated")]}
    assert references(candidate, invalid)[0].startswith("reference:")


@pytest.mark.parametrize("cycle", [False, True], ids=["forbidden_import", "indirect_cycle"])
def test_forbidden_edges(candidate, cycle):
    assert architecture(candidate) == []
    path = candidate / MODULES["system.services"]
    if cycle:
        # services -> language_info (existing), language_info -> services (injected)
        path = candidate / MODULES["system.language_info"]
        added = "from . import services"
    else:
        added = "from . import serializers"
    path.write_text(path.read_text() + "\n" + added + "\n")
    findings = architecture(candidate)
    assert any(item.startswith("cycle:" if cycle else "dr-002:") for item in findings)
