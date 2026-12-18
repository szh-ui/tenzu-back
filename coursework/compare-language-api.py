import argparse
import difflib
import json
from pathlib import Path
import sys


ENDPOINT = "/api/v1/system/languages"
SCENARIOS = {
    "list-languages": "GET",
    "no-languages": "GET",
    "unmatched-default": "GET",
    "other-scripts": "GET",
    "unsupported-method": "POST",
}


def normalized_lines(directory: Path, case: str, method: str) -> list[str]:
    snapshot = directory / f"{case}.json"
    payload = json.loads(snapshot.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or set(payload) != {"request", "response"}:
        raise ValueError(f"{snapshot} 缺少请求或响应")
    if payload["request"] != {"method": method, "path": ENDPOINT}:
        raise ValueError(f"{snapshot} 的请求与该场景不符")
    response = payload["response"]
    if not isinstance(response, dict) or set(response) != {"status", "content_type", "allow", "body"}:
        raise ValueError(f"{snapshot} 的响应字段不完整")
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False).splitlines()


def main() -> int:
    parser = argparse.ArgumentParser(description="逐字段比较语言接口的重构前后快照。")
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()

    if args.baseline.resolve() == args.candidate.resolve():
        parser.error("前后快照必须来自不同目录")

    differences = 0
    for case, method in SCENARIOS.items():
        try:
            before = normalized_lines(args.baseline, case, method)
            after = normalized_lines(args.candidate, case, method)
        except (OSError, ValueError) as exc:
            print(f"{case} 快照读取失败，{exc}", file=sys.stderr)
            return 2

        if before != after:
            differences += 1
            for line in difflib.unified_diff(
                before, after, f"baseline/{case}", f"candidate/{case}", lineterm=""
            ):
                print(line)

    print(f"已比较 {len(SCENARIOS)} 个场景，存在差异的场景共 {differences} 个。")
    return int(differences > 0)


if __name__ == "__main__":
    sys.exit(main())
