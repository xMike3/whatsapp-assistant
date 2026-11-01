"""Settings: secrets come from .env / the environment, everything else from config/settings.yaml."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SETTINGS_FILE = PROJECT_ROOT / "config" / "settings.yaml"
DEFAULT_ENV_FILE = PROJECT_ROOT / ".env"

# Secrets the webhook server cannot run without.
SERVER_SECRETS = ("WHATSAPP_VERIFY_TOKEN", "WHATSAPP_APP_SECRET")


@dataclass(frozen=True)
class Settings:
    db_path: Path
    host: str = "127.0.0.1"
    port: int = 8000
    # repr=False keeps secrets out of logs and tracebacks.
    verify_token: str = field(default="", repr=False)
    app_secret: str = field(default="", repr=False)

    def missing_server_secrets(self) -> list[str]:
        values = {
            "WHATSAPP_VERIFY_TOKEN": self.verify_token,
            "WHATSAPP_APP_SECRET": self.app_secret,
        }
        return [name for name in SERVER_SECRETS if not values[name]]


def load_settings(
    settings_file: Path = DEFAULT_SETTINGS_FILE,
    env_file: Path | None = DEFAULT_ENV_FILE,
) -> Settings:
    """Read settings.yaml and the secrets. Real environment variables win over .env."""
    if env_file is not None and env_file.exists():
        load_dotenv(env_file, override=False)

    data = yaml.safe_load(settings_file.read_text(encoding="utf-8")) or {}
    server = data.get("server") or {}
    storage = data.get("storage") or {}

    db_path = Path(storage.get("db_path", "data/assistant.db"))
    if not db_path.is_absolute():
        db_path = PROJECT_ROOT / db_path

    return Settings(
        db_path=db_path,
        host=str(server.get("host", "127.0.0.1")),
        port=int(server.get("port", 8000)),
        verify_token=os.environ.get("WHATSAPP_VERIFY_TOKEN", "").strip(),
        app_secret=os.environ.get("WHATSAPP_APP_SECRET", "").strip(),
    )
