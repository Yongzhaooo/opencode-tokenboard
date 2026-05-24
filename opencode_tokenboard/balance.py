"""DeepSeek authentication and balance API."""
import json
import os
import urllib.request
from pathlib import Path
from typing import Optional


BALANCE_URL = "https://api.deepseek.com/user/balance"


def load_deepseek_key(auth_path: Optional[Path] = None) -> str:
    """Read DeepSeek API key from auth.json or DEEPSEEK_API_KEY env var."""
    env_key = os.environ.get("DEEPSEEK_API_KEY", "")
    if env_key:
        return env_key

    if auth_path and auth_path.is_file():
        try:
            data = json.loads(auth_path.read_text(encoding="utf-8"))
            ds = data.get("deepseek", {})
            if ds.get("type") == "api" and ds.get("key"):
                return ds["key"]
        except (json.JSONDecodeError, KeyError):
            pass

    return ""


def fetch_balance(api_key: str) -> Optional[float]:
    """Fetch DeepSeek balance from API. Returns None on failure."""
    if not api_key:
        return None
    try:
        req = urllib.request.Request(
            BALANCE_URL,
            headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
        if data.get("is_available"):
            return float(data["balance_infos"][0]["total_balance"])
    except Exception:
        pass
    return None
