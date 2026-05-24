"""Integration test: spawn server, hit both /api endpoints, verify JSON shape."""
import json
import os
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

# Ensure package directory is importable
sys.path.insert(0, str(Path(__file__).parent.parent))

FIXTURES = Path(__file__).parent / "fixtures"
FIXTURE_DB = FIXTURES / "fixture.db"
FIXTURE_JSONC = FIXTURES / "fixture_opencode.jsonc"


def test_server_runs():
    """Spawn server on random port, hit /api/board and /api/ds, verify JSON contracts."""
    # Set env vars so server uses fixtures
    os.environ["OPENCODE_DB"] = str(FIXTURE_DB)
    os.environ["OPENCODE_CONFIG"] = str(FIXTURE_JSONC)
    os.environ["OPENCODE_AUTH"] = str(FIXTURES / "nonexistent_auth.json")
    os.environ["TOKENBOARD_PORT"] = "18932"

    from opencode_tokenboard.server import TokenBoardHandler
    from http.server import HTTPServer
    import threading

    port = 18932
    server = HTTPServer(("127.0.0.1", port), TokenBoardHandler)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    time.sleep(0.3)

    errors = []

    try:
        # Test /api/board
        resp = urllib.request.urlopen(f"http://127.0.0.1:{port}/api/board", timeout=5)
        data = json.loads(resp.read())
        assert "providers" in data, "board missing providers"
        assert "agents" in data, "board missing agents"
        assert "models" in data, "board missing models"
        assert "totals" in data, "board missing totals"
        assert len(data["providers"]) >= 3, f"Expected >=3 providers, got {len(data['providers'])}"
        assert data["totals"]["sessions"] == 13, f"Expected 13 sessions, got {data['totals']['sessions']}"
        # Provider IDs should include deepseek, openai, github-copilot
        pids = {p["id"] for p in data["providers"]}
        assert "deepseek" in pids, f"deepseek missing from providers: {pids}"
        assert "openai" in pids, f"openai missing from providers: {pids}"
        assert "github-copilot" in pids, f"github-copilot missing: {pids}"
        print("  [PASS] /api/board")

        # Test /api/ds
        resp = urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ds", timeout=5)
        data = json.loads(resp.read())
        assert "sessions" in data, "ds missing sessions"
        assert "models" in data, "ds missing models"
        assert "totals" in data, "ds missing totals"
        # Only DeepSeek sessions should appear
        for s in data["sessions"]:
            assert "v4" in s["model"].lower() or "flash" in s["model"].lower(), \
                f"Non-DeepSeek model in DS panel: {s['model']}"
        print("  [PASS] /api/ds")

        # Test static UI
        resp = urllib.request.urlopen(f"http://127.0.0.1:{port}/ds", timeout=5)
        assert resp.status == 200
        html = resp.read().decode("utf-8")
        assert "<html" in html.lower(), "/ds should return HTML"
        print("  [PASS] /ds returns HTML")

    finally:
        server.shutdown()

    if errors:
        raise AssertionError("\n".join(errors))


if __name__ == "__main__":
    test_server_runs()
    print("\nAll server integration tests passed")
