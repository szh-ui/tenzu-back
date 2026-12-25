"""Compare complete test outcomes, language HTTP fixtures and Story observations."""
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree as ET


def cases(path):
    root = ET.parse(path)
    return sorted((c.get("classname"), c.get("name"),
                   next((x for x in ("error", "failure", "skipped") if c.find(x) is not None), "passed"))
                  for c in root.iter("testcase"))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    outcomes = {}
    for target in ("default", "focus"):
        a, b = [cases(path / f"{target}.xml") for path in (args.before, args.after)]
        assert a == b and a and all(c[2] == "passed" for c in a), target
        write(args.evidence / f"{target}-cases.json", a)
        outcomes[target] = len(a)
    for subdir, count in (("http", 5), ("story", 11)):
        contents = [{p.name: json.loads(p.read_text(encoding="utf-8"))
                     for p in (path / subdir).glob("*.json")} for path in (args.before, args.after)]
        assert contents[0] == contents[1] and len(contents[0]) == count, subdir
        outcomes[subdir] = {"matched": count}
    for name, path in (("before", args.before), ("after", args.after)):
        coverage = json.loads((path / "coverage.json").read_text())
        outcomes[name] = coverage["totals"]
        write(args.evidence / f"{name}-coverage.json", {"totals": coverage["totals"],
            "files": {p: v for p, v in coverage["files"].items() if p.startswith(("system/", "stories/"))}})
    write(args.evidence / "comparison.json", outcomes)
    print(json.dumps(outcomes, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
