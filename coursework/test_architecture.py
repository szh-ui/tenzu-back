import ast
from importlib.util import resolve_name
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
RULES = yaml.safe_load((ROOT / "docs/agent/api/dependency-rules.yaml").read_text())["rules"]


def dependencies(module):
    path = ROOT / "src" / (module.replace(".", "/") + ".py")
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = resolve_name("." * node.level + (node.module or ""), module.rpartition(".")[0])
            yield base
            yield from (base + "." + alias.name for alias in node.names)


@pytest.mark.parametrize("rule", RULES, ids=lambda rule: rule["id"])
def test_imports(rule):
    violations = {dep for dep in dependencies(rule["source"]) for name in rule["forbid"]
                  if dep == name or dep.startswith(name + ".")}
    assert not violations, sorted(violations)
