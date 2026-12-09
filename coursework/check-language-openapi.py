"""Capture the exact languages operation and its reachable OpenAPI components.

Run from /repo/src in the isolated Compose test service. No host port is
published. The ephemeral loopback address is omitted, not used as a schema input.
"""

import http.client
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile


SMOKE_HELPERS = runpy.run_path(str(Path(__file__).with_name("check-language-http.py")))
await_port = SMOKE_HELPERS["await_port"]
require = SMOKE_HELPERS["require"]
ENDPOINT = "/api/v1/system/languages"
SPEC_PATH = "/api/v1/openapi.json"


def capture_spec():
    env = os.environ.copy()
    env.update(DJANGO_SETTINGS_MODULE="tests.settings_test", PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory(prefix="tenzu-language-openapi-") as temp:
        log = Path(temp) / "asgi.log"
        with log.open("wb") as stream:
            with subprocess.Popen(
                [
                    sys.executable, "-m", "uvicorn", "configurations.asgi:application",
                    "--host", "127.0.0.1", "--port", "0",
                    "--lifespan", "off", "--no-use-colors",
                ],
                env=env, stdout=stream, stderr=subprocess.STDOUT,
            ) as process:
                try:
                    port = await_port(process, log)
                    client = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
                    try:
                        client.request("GET", SPEC_PATH, headers={"Host": "localhost"})
                        response = client.getresponse()
                        payload = response.read()
                        require(response.status == 200, f"OpenAPI HTTP {response.status}: {payload[:160]!r}")
                        require(
                            (response.getheader("Content-Type") or "").split(";", 1)[0] == "application/json",
                            "OpenAPI should be delivered as application/json.",
                        )
                    finally:
                        client.close()
                    return json.loads(payload)
                except Exception:
                    print(log.read_text(encoding="utf-8", errors="replace")[-12000:], file=sys.stderr)
                    raise
                finally:
                    if process.poll() is None:
                        process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=5)


def references(value):
    if isinstance(value, dict):
        ref = value.get("$ref")
        if isinstance(ref, str):
            yield ref
        for child in value.values():
            yield from references(child)
    elif isinstance(value, list):
        for child in value:
            yield from references(child)


def language_spec(spec):
    path_item = spec["paths"][ENDPOINT]
    require("get" in path_item and "post" not in path_item, "Unexpected documented HTTP methods.")
    require("200" in path_item["get"]["responses"], "Expected GET 200 response schema is absent.")
    pending = list(references(path_item))
    components = {}
    seen_components = set()
    while pending:
        ref = pending.pop()
        require(ref.startswith("#/components/"), f"Unexpected reference outside OpenAPI components: {ref}")
        tokens = [token.replace("~1", "/").replace("~0", "~") for token in ref[2:].split("/")]
        require(len(tokens) >= 3, f"Invalid component reference: {ref}")
        category, name = tokens[1:3]
        if (category, name) in seen_components:
            continue
        seen_components.add((category, name))
        definition = spec["components"][category][name]
        components.setdefault(category, {})[name] = definition
        pending.extend(references(definition))
    require(bool(components), "No related OpenAPI components were captured.")
    return {
        "kind": "language-openapi-loopback",
        "spec_path": SPEC_PATH,
        "openapi": spec["openapi"],
        "path": ENDPOINT,
        "path_item": path_item,
        "components": components,
        "root_security": spec.get("security"),
    }


if __name__ == "__main__":
    print(json.dumps(language_spec(capture_spec()), sort_keys=True, indent=2, ensure_ascii=True))
