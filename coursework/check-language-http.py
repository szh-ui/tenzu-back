"""Run in the isolated Linux Compose test service, from /repo/src.

Examples (use the actual baseline project name; do not publish service ports):
  docker compose -f coursework/compose.test.yaml -p PROJECT run --rm --no-deps \
    -e PYTHONDONTWRITEBYTECODE=1 test python ../coursework/check-language-http.py

Stdout is canonical JSON suitable for before/after comparison. Logs and errors
go to stderr. These are real loopback HTTP requests using actual local locales;
this smoke test does not replace the five fixture-driven Django client cases.
"""

import http.client
import json
import os
import re
import subprocess
import sys
import tempfile
import time

ENDPOINT = "/api/v1/system/languages"
STARTUP_TIMEOUT = 30
FIELDS = {"code", "name", "englishName", "scriptType", "textDirection", "isDefault"}
SCRIPT_TYPES = (
    "latin", "cyrillic", "greek", "hebrew", "arabic", "chinese_and_devs", "other"
)
LISTEN = re.compile(rb"Uvicorn running on http://127\.0\.0\.1:(\d+)\b")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def await_port(process, log):
    deadline = time.monotonic() + STARTUP_TIMEOUT
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"ASGI server exited during startup: {process.returncode}")
        with open(log, "rb") as stream:
            match = LISTEN.search(stream.read())
        if match:
            return int(match[1])
        time.sleep(0.1)
    raise RuntimeError(f"ASGI server did not start within {STARTUP_TIMEOUT} seconds")


def request(port, method):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request(method, ENDPOINT, headers={"Host": "localhost"})
        response = connection.getresponse()
        return response.status, response.getheader("Content-Type"), response.getheader("Allow"), response.read()
    finally:
        connection.close()


def validate_get(status, content_type, allow, data):
    require(status == 200, f"GET expected 200, got {status}")
    require(media_type(content_type) == "application/json", f"Unexpected GET Content-Type: {content_type!r}")
    require(allow is None, f"Unexpected GET Allow header: {allow!r}")
    require(type(data) is dict and set(data) == {"data"}, "GET expected exactly a data field")
    languages = data["data"]
    require(type(languages) is list, "GET data must be an array")
    for index, item in enumerate(languages):
        require(type(item) is dict and set(item) == FIELDS, f"Unexpected language fields at index {index}")
        for field in FIELDS - {"isDefault"}:
            require(type(item[field]) is str, f"Language {index}.{field} is not a string")
        require(type(item["isDefault"]) is bool, f"Language {index}.isDefault is not a boolean")
        require(item["scriptType"] in SCRIPT_TYPES, f"Language {index} has an invalid scriptType")
        require(item["textDirection"] in {"ltr", "rtl"}, f"Language {index} has an invalid textDirection")
    keys = [(SCRIPT_TYPES.index(item["scriptType"]), item["name"].title()) for item in languages]
    require(keys == sorted(keys), "GET languages are not ordered by script group and language name")


def media_type(value):
    return (value or "").split(";", 1)[0].strip().lower()


def validate_post(status, content_type, allow, body):
    require(status == 405, f"POST expected 405, got {status}")
    require(allow == "GET", f"POST expected Allow: GET, got {allow!r}")
    require(media_type(content_type) == "text/html", f"Unexpected POST Content-Type: {content_type!r}")
    require(body == b"Method not allowed", f"Unexpected POST response body: {body[:200]!r}")


def snapshot(method, status, content_type, allow, body):
    return {
        "request": {"method": method, "path": ENDPOINT},
        "response": {
            "status": status,
            "content_type": content_type,
            "allow": allow,
            "body": body,
        },
    }


def capture():
    env = os.environ.copy()
    env.update(DJANGO_SETTINGS_MODULE="tests.settings_test", PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory(prefix="tenzu-language-http-") as temp:
        log = os.path.join(temp, "asgi.log")
        with open(log, "wb") as stream:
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
                    status, content_type, allow, raw = request(port, "GET")
                    require(status == 200, f"GET expected 200, got {status}: {raw[:200]!r}")
                    body = json.loads(raw)
                    validate_get(status, content_type, allow, body)
                    get = snapshot("GET", status, content_type, allow, body)
                    status, content_type, allow, raw = request(port, "POST")
                    validate_post(status, content_type, allow, raw)
                    post = snapshot("POST", status, content_type, allow, raw.decode("utf-8"))
                    return {"kind": "socket-http-smoke", "cases": [get, post]}
                except Exception:
                    with open(log, "rb") as server_log:
                        print(server_log.read().decode("utf-8", errors="replace")[-12000:], file=sys.stderr)
                    raise
                finally:
                    if process.poll() is None:
                        process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=5)


if __name__ == "__main__":
    print(json.dumps(capture(), sort_keys=True, indent=2, ensure_ascii=True))
