"""Replay the isolated language response examples without Django or Pi."""

import ast
from copy import deepcopy
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
FIXTURE = [
    {
        "code": "en-us", "name": "English", "english_name": "English (US)",
        "script_type": "latin", "text_direction": "ltr", "is_default": True,
        "source": "fixture-en",
    },
    {
        "code": "ar", "name": "العربية", "english_name": "Arabic",
        "script_type": "arabic", "text_direction": "rtl", "is_default": False,
        "source": "fixture-ar",
    },
]
FIELDS = {
    "code": "code", "name": "name", "englishName": "english_name",
    "scriptType": "script_type", "textDirection": "text_direction", "isDefault": "is_default",
}
EXPRESSION_SYNTAX = (
    ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Return, ast.Assign,
    ast.Name, ast.Load, ast.Store, ast.Dict, ast.List, ast.ListComp, ast.DictComp,
    ast.comprehension, ast.Subscript, ast.Constant, ast.Tuple, ast.For, ast.If,
    ast.UnaryOp, ast.Not, ast.Expr, ast.Call, ast.Attribute,
)


def run_candidate(path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=path.name)
    if (
        len(tree.body) != 1
        or not isinstance(tree.body[0], ast.FunctionDef)
        or tree.body[0].name != "language_payload"
        or tree.body[0].decorator_list
        or any(not isinstance(node, EXPRESSION_SYNTAX) for node in ast.walk(tree))
    ):
        raise ValueError(f"{path.name} is outside the reviewed fixture subset")

    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and not (
            isinstance(node.value, ast.Name) and node.value.id == "data" and node.attr == "append"
        ):
            raise ValueError(f"Unexpected attribute in {path.name}")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id not in {"str", "bool"}:
            raise ValueError(f"Unexpected function call in {path.name}")

    namespace = {"__builtins__": {"str": str, "bool": bool}}
    exec(compile(tree, path.name, "exec"), namespace)
    candidate = namespace["language_payload"]
    original = deepcopy(FIXTURE)
    payload = deepcopy(FIXTURE)
    result = candidate(payload)
    empty = candidate([])
    expected = {"data": [{public: row[internal] for public, internal in FIELDS.items()} for row in original]}
    sample = result["data"]
    weak_assertions = {
        "data_exists": "data" in result,
        "item_count": len(sample) == len(original),
        "code_and_name": [(item["code"], item["name"]) for item in sample]
        == [(item["code"], item["name"]) for item in original],
    }
    full_assertions = {
        "exact_payload": result == expected,
        "exact_field_set_and_bool_type": all(
            set(item) == set(FIELDS) and type(item["isDefault"]) is bool for item in sample
        ),
        "empty_payload": empty == {"data": []},
        "diagnostic_source_private": payload == original and all("source" not in item for item in sample),
    }
    return {
        "weak_pass": all(weak_assertions.values()),
        "full_pass": all(full_assertions.values()),
        "weak_assertions": weak_assertions,
        "full_assertions": full_assertions,
        "unexpected_item_fields": sorted(set().union(*(set(item) for item in sample)) - FIELDS.keys()),
        "missing_item_fields": sorted(FIELDS.keys() - set.intersection(*(set(item) for item in sample))),
    }


def main():
    results = {name: run_candidate(HERE / f"{name}-candidate.py") for name in ("markdown", "yaml", "counterexample")}
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return int(not (
        all(result["weak_pass"] for result in results.values())
        and results["yaml"]["full_pass"]
        and not results["counterexample"]["full_pass"]
    ))


if __name__ == "__main__":
    raise SystemExit(main())
