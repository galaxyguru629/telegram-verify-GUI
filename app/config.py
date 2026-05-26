import json
import os
import sys
from pathlib import Path


def _app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


APP_DIR = _app_dir()
CONFIG_PATH = APP_DIR / "config.json"
SESSION_DIR = APP_DIR / "data"
SESSION_NAME = "telegram_checker"


def ensure_dirs() -> None:
    SESSION_DIR.mkdir(parents=True, exist_ok=True)


def session_path() -> str:
    ensure_dirs()
    return str(SESSION_DIR / SESSION_NAME)


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        return {"api_id": "", "api_hash": ""}
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            data = json.load(f)
        return {
            "api_id": str(data.get("api_id", "")).strip(),
            "api_hash": str(data.get("api_hash", "")).strip(),
        }
    except (json.JSONDecodeError, OSError):
        return {"api_id": "", "api_hash": ""}


def save_config(api_id: str, api_hash: str) -> None:
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {"api_id": api_id.strip(), "api_hash": api_hash.strip()},
            f,
            indent=2,
        )


def credentials_configured() -> bool:
    cfg = load_config()
    return bool(cfg["api_id"] and cfg["api_hash"])


def get_api_credentials() -> tuple[int, str]:
    cfg = load_config()
    if not cfg["api_id"] or not cfg["api_hash"]:
        raise ValueError("API ID and API Hash are not configured.")
    return int(cfg["api_id"]), cfg["api_hash"]


def clear_session() -> None:
    """Remove saved Telegram login (e.g. after API keys change)."""
    ensure_dirs()
    for path in SESSION_DIR.glob(f"{SESSION_NAME}*"):
        try:
            path.unlink()
        except OSError:
            pass
