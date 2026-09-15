from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


DATA_FILE = Path(os.getenv("APP_DATA_FILE", "/data/value.json"))
RELEASE = os.getenv("APP_RELEASE", "disposable-v1")
FORCE_UNHEALTHY = os.getenv("FORCE_UNHEALTHY", "0") == "1"
FAIL_ROUTED_HEALTH = os.getenv("FAIL_ROUTED_HEALTH", "0") == "1"


def read_value() -> dict[str, str]:
    return json.loads(DATA_FILE.read_text(encoding="utf-8")) if DATA_FILE.exists() else {"value": ""}


def write_value(value: str) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary = DATA_FILE.with_suffix(f"{DATA_FILE.suffix}.tmp")
    temporary.write_text(json.dumps({"value": value}), encoding="utf-8")
    temporary.replace(DATA_FILE)


def health_is_unhealthy(host: str) -> bool:
    routed_failure = FAIL_ROUTED_HEALTH and host not in {"127.0.0.1:8000", "localhost:8000"}
    return FORCE_UNHEALTHY or routed_failure


class Handler(BaseHTTPRequestHandler):
    def _json(self, status: HTTPStatus, payload: dict[str, object]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/health":
            unhealthy = health_is_unhealthy(self.headers.get("Host", ""))
            self._json(
                HTTPStatus.SERVICE_UNAVAILABLE if unhealthy else HTTPStatus.OK,
                {"status": "unhealthy" if unhealthy else "ok", "release": RELEASE},
            )
            return
        if path == "/value":
            self._json(HTTPStatus.OK, {**read_value(), "release": RELEASE})
            return
        self._json(HTTPStatus.NOT_FOUND, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        if urlparse(self.path).path != "/value":
            self._json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
            return
        length = min(int(self.headers.get("Content-Length", "0") or 0), 4096)
        try:
            payload = json.loads(self.rfile.read(length))
            value = str(payload["value"])
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            self._json(HTTPStatus.BAD_REQUEST, {"error": "invalid_value"})
            return
        write_value(value)
        self._json(HTTPStatus.OK, {"value": value, "release": RELEASE})

    def log_message(self, format: str, *args: object) -> None:
        return


def main() -> None:
    port = int(os.getenv("PORT", "8000"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
