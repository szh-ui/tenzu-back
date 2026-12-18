"""Validate against the actual installed pi-agent-codebase-workflows schemas."""
import json
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

schemas = Path(sys.argv[1])
docs = Path(__file__).resolve().parents[1] / "docs/agent/api"
common = json.loads((schemas / "common.schema.json").read_text())
registry = Registry().with_resource(common["$id"], Resource.from_contents(common))
assert len(list(docs.glob("*.yaml"))) >= 10
for path in sorted(docs.glob("*.yaml")):
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    spec = json.loads((schemas / (path.stem + ".schema.json")).read_text())
    Draft202012Validator(spec, registry=registry).validate(data)
    for item in data["evidence"]:
        assert (docs.parents[2] / item["path"]).exists()
    print("PASS", path.name, data["artifact_id"])
