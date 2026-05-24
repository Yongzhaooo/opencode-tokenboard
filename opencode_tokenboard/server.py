"""HTTP server providing dashboard JSON APIs and static UI."""
import json
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from datetime import datetime, timezone, timedelta

from .config import opencode_db_path, opencode_auth_path, opencode_config_path, server_port
from .db import query_sessions
from .pricing import load_pricing
from .balance import load_deepseek_key, fetch_balance
from .aggregator import build_board_payload, build_ds_payload

CST = timezone(timedelta(hours=8))
UI_DIR = Path(__file__).parent / "ui"


class TokenBoardHandler(BaseHTTPRequestHandler):
    """HTTP handler for token dashboard APIs and static UI."""

    def do_GET(self):
        try:
            if self.path == "/" or self.path == "":
                self._redirect("/board")
            elif self.path.startswith("/api/board"):
                self._serve_json(self._get_board())
            elif self.path.startswith("/api/ds"):
                self._serve_json(self._get_ds())
            elif self.path in ("/board", "/ds"):
                self._serve_html(self.path.lstrip("/"))
            else:
                self._error(404, "Not Found")
        except FileNotFoundError as e:
            self._error(503, f"Data source missing: {e}")
        except Exception as e:
            self._error(500, f"Internal error: {e}")

    def _get_board(self) -> dict:
        sessions = query_sessions(opencode_db_path())
        pricing = load_pricing(opencode_config_path())
        return build_board_payload(sessions, pricing)

    def _get_ds(self) -> dict:
        sessions = query_sessions(opencode_db_path())
        pricing = load_pricing(opencode_config_path())
        key = load_deepseek_key(opencode_auth_path())
        balance = fetch_balance(key)
        return build_ds_payload(sessions, pricing, balance)

    def _serve_json(self, data: dict):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_html(self, page: str):
        fname = f"{page}.html"
        path = UI_DIR / fname
        if not path.is_file():
            self._error(404, f"UI file not found: {fname}")
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _redirect(self, location: str):
        self.send_response(302)
        self.send_header("Location", location)
        self.end_headers()

    def _error(self, code: int, message: str):
        body = json.dumps({"error": message}).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        """Log to stderr for visibility."""
        sys.stderr.write(f"[tokenboard] {args[0]}\n")


def run_server(port: int = 18931):
    """Start the HTTP server. Runs until KeyboardInterrupt."""
    server = HTTPServer(("127.0.0.1", port), TokenBoardHandler)
    print(f"opencode-tokenboard listening on http://127.0.0.1:{port}")
    print(f"  Board: http://127.0.0.1:{port}/board")
    print(f"  DS Panel: http://127.0.0.1:{port}/ds")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        server.shutdown()
