"""Offline acceptance checks. Supply the frozen lock from the pre-implementation commit."""
import argparse
import ast
from hashlib import sha256
from importlib.util import resolve_name
import json
from pathlib import Path

import yaml


DOC = "docs/agent/api/"
MODULES = {
    name: f"src/{name.replace('.', '/')}.py"
    for name in ("system.api", "system.serializers", "system.services", "system.language_info")
}


def canonical_bytes(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def lock_files(root, lock):
    violations = []
    for path, digest in lock.items():
        file = root / path
        if not file.is_file() or sha256(canonical_bytes(file)).hexdigest() != digest:
            violations.append(f"lock: {path}")
    return violations


def imports(root, name, file):
    tree = ast.parse((root / file).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (item.name for item in node.names)
        if isinstance(node, ast.ImportFrom):
            base = resolve_name("." * node.level + (node.module or ""), name.rpartition(".")[0])
            yield base
            yield from (f"{base}.{item.name}" for item in node.names)


def architecture(root):
    dependency_file = root / (DOC + "dependency-rules.yaml")
    rules = yaml.safe_load(dependency_file.read_text(encoding="utf-8"))["rules"]
    present = {name: path for name, path in MODULES.items() if (root / path).is_file()}
    graph = {name: set(imports(root, name, path)) for name, path in present.items()}
    for owner in graph:
        graph[owner] |= {name for name in present if any(
            dep.startswith(name + ".") for dep in graph[owner]
        )}
    issues = []
    for rule in rules:
        source = rule["source"]
        if source not in graph:
            issues.append(f"missing module: {source}")
            continue
        pending = [(dep, [source]) for dep in sorted(graph[source])]
        seen = set()
        while pending:
            dep, path = pending.pop()
            if dep == source:
                issues.append("cycle: " + " -> ".join(path + [dep]))
            if dep in seen:
                continue
            seen.add(dep)
            if any(dep == banned or dep.startswith(banned + ".") for banned in rule["forbid"]):
                issues.append(f"{rule['id']}: " + " -> ".join(path + [dep]))
            pending.extend((child, path + [dep]) for child in sorted(graph.get(dep, ())))
    return sorted(set(issues))


def references(root, trace):
    issues = []
    for record in trace["rules"]:
        for key in ("source", "test"):
            file, _, symbol = record[key].partition("::")
            path = root / file
            if not path.is_file():
                issues.append(f"reference: {record['id']} {record[key]}")
                continue
            if symbol:
                tree = ast.parse(path.read_text(encoding="utf-8"))
                names = {n.name for n in ast.walk(tree)
                         if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))}
                if symbol not in names:
                    issues.append(f"symbol: {record['id']} {record[key]}")
    return issues


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--lock", type=Path, required=True)
    args = parser.parse_args()
    lock = json.loads(args.lock.read_text(encoding="utf-8"))
    root = args.root
    findings = lock_files(root, lock)
    trace = yaml.safe_load((root / "coursework/case-trace.yaml").read_text(encoding="utf-8"))
    findings.extend(references(root, trace))
    findings.extend(architecture(root))
    for finding in findings:
        print(finding)
    print(f"{len(lock)} frozen paths; {len(trace['rules'])} rule mappings; {len(findings)} findings")
    return int(bool(findings))


if __name__ == "__main__":
    raise SystemExit(main())
