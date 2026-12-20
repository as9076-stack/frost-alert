"""Local dev/demo server for Frost Alert (zero AWS credentials required).

Serves:
  - Static frontend from ./frontend/
  - Exact same AWS Lambda handler functions under /api/* using LOCAL_MODE=true
    (stores alerts, subscriptions, and feedback in backend/.local_store.json).

Usage:
  python local_server.py
  Then open http://localhost:8000
"""

from __future__ import annotations

import json
import mimetypes
import os
import sys
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT / "frontend"
sys.path.insert(0, str(ROOT / "backend"))

# Default to local mode unless the caller explicitly turned it off
os.environ.setdefault("LOCAL_MODE", "true")
os.environ.setdefault("LOCAL_DATA_FILE", str(ROOT / "backend" / ".local_store.json"))

from src.handlers import (  # noqa: E402
    check_risk_handler,
    daily_check_handler,
    generate_audio_handler,
    get_config_handler,
    get_history_handler,
    save_subscription_handler,
    submit_feedback_handler,
)

GET_ROUTES = {
    "/api/config": get_config_handler,
    "/api/history": get_history_handler,
}

POST_ROUTES = {
    "/api/check-risk": check_risk_handler,
    "/api/audio": generate_audio_handler,
    "/api/feedback": submit_feedback_handler,
    "/api/subscriptions": save_subscription_handler,
}


class FrostAlertRequestHandler(BaseHTTPRequestHandler):
    def _send_lambda_response(self, resp: dict) -> None:
        status = int(resp.get("statusCode", 200))
        headers = resp.get("headers") or {}
        body_bytes = str(resp.get("body", "")).encode("utf-8")
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, str(v))
        self.send_header("Content-Length", str(len(body_bytes)))
        self.end_headers()
        self.wfile.write(body_bytes)

    def _serve_static(self, raw_path: str) -> None:
        rel = raw_path.lstrip("/") or "index.html"
        file_path = (FRONTEND_DIR / rel).resolve()
        if not str(file_path).startswith(str(FRONTEND_DIR.resolve())) or not file_path.is_file():
            file_path = FRONTEND_DIR / "index.html"
        if not file_path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Frontend file not found")
            return
        mime, _ = mimetypes.guess_type(str(file_path))
        content = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._send_lambda_response(
            {
                "statusCode": 200,
                "headers": {
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
                    "Access-Control-Allow-Headers": "Content-Type,Authorization",
                },
                "body": json.dumps({"ok": True}),
            }
        )

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        handler = GET_ROUTES.get(parsed.path)
        if handler:
            query_params = {k: v[0] for k, v in urllib.parse.parse_qs(parsed.query).items()}
            event = {
                "requestContext": {"http": {"method": "GET"}},
                "queryStringParameters": query_params,
            }
            self._send_lambda_response(handler(event))
            return
        self._serve_static(parsed.path)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        body_text = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"

        if parsed.path == "/api/daily-check":
            result = daily_check_handler({"source": "manual-local"})
            self._send_lambda_response(
                {
                    "statusCode": 200,
                    "headers": {"Content-Type": "application/json; charset=utf-8"},
                    "body": json.dumps(result, ensure_ascii=False),
                }
            )
            return

        handler = POST_ROUTES.get(parsed.path)
        if not handler:
            self._send_lambda_response(
                {
                    "statusCode": 404,
                    "headers": {"Content-Type": "application/json; charset=utf-8"},
                    "body": json.dumps({"error": f"Unknown endpoint {parsed.path}"}),
                }
            )
            return

        event = {
            "requestContext": {"http": {"method": "POST"}},
            "body": body_text,
        }
        self._send_lambda_response(handler(event))

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        print(f"[FrostAlert] {self.address_string()} - {format % args}")


def main() -> None:
    port = int(os.getenv("PORT", "8000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), FrostAlertRequestHandler)
    print(f"Frost Alert local server running at http://localhost:{port}")
    print(f"LOCAL_MODE={os.environ['LOCAL_MODE']} | data={os.environ['LOCAL_DATA_FILE']}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
