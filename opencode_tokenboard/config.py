"""Path resolution with environment variable overrides."""
import os
from pathlib import Path


def _home() -> Path:
    return Path(os.environ.get("USERPROFILE", os.path.expanduser("~")))


def opencode_db_path() -> Path:
    return Path(os.environ.get("OPENCODE_DB",
        _home() / ".local" / "share" / "opencode" / "opencode.db"))


def opencode_auth_path() -> Path:
    return Path(os.environ.get("OPENCODE_AUTH",
        _home() / ".local" / "share" / "opencode" / "auth.json"))


def opencode_config_path() -> Path:
    return Path(os.environ.get("OPENCODE_CONFIG",
        _home() / ".config" / "opencode" / "opencode.jsonc"))


def server_port() -> int:
    return int(os.environ.get("TOKENBOARD_PORT", "18931"))
