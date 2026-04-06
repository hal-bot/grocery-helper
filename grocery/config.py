"""Configuration loader – reads .env and validates required values."""

import json
import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from the project root (parent of this file's directory)
_ROOT = Path(__file__).parent.parent
load_dotenv(_ROOT / ".env")


def _require(key: str) -> str:
    """Return the value of *key* from the environment, raising if missing."""
    value = os.getenv(key, "").strip()
    if not value:
        raise EnvironmentError(
            f"Required environment variable '{key}' is not set. "
            f"Copy .env.example to .env and fill in the value."
        )
    return value


class Config:
    """All runtime configuration, loaded from environment variables."""

    # ── Google Sheets ────────────────────────────────────────────────────────
    credentials_file: str
    sheet_id: str
    sheet_range: str

    # ── Grocery store ────────────────────────────────────────────────────────
    store_url: str
    store_username: str
    store_password: str

    # ── Files ────────────────────────────────────────────────────────────────
    ingredient_log_file: str
    store_config_file: str

    # ── Optional notifications ───────────────────────────────────────────────
    notify_email: str
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_pass: str

    def __init__(self) -> None:
        self.credentials_file = _require("GOOGLE_CREDENTIALS_FILE")
        self.sheet_id = _require("GOOGLE_SHEET_ID")
        self.sheet_range = os.getenv("GOOGLE_SHEET_RANGE", "Sheet1!A:A")

        self.store_url = _require("STORE_URL")
        self.store_username = _require("STORE_USERNAME")
        self.store_password = _require("STORE_PASSWORD")

        self.ingredient_log_file = os.getenv(
            "INGREDIENT_LOG_FILE", "ingredient_log.json"
        )
        self.store_config_file = os.getenv("STORE_CONFIG_FILE", "store_config.json")

        self.notify_email = os.getenv("NOTIFY_EMAIL", "")
        self.smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_user = os.getenv("SMTP_USER", "")
        self.smtp_pass = os.getenv("SMTP_PASS", "")

    def load_store_config(self) -> dict:
        """Load and return the store-selector config JSON."""
        path = Path(self.store_config_file)
        if not path.exists():
            raise FileNotFoundError(
                f"Store config file '{self.store_config_file}' not found. "
                "Copy store_config.json.example to store_config.json and fill "
                "in the CSS selectors for your grocery store."
            )
        with path.open(encoding="utf-8") as fh:
            data = json.load(fh)
        # Strip the helper comment key if present
        data.pop("_comment", None)
        return data
