from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


APP_NAME = "SCIMLexiconBridge"
APP_SUPPORT_DIR = Path.home() / "Library/Application Support" / APP_NAME
CONFIG_PATH = APP_SUPPORT_DIR / "config.json"


@dataclass
class AppConfig:
    backup_dir: str | None = None

    @property
    def backup_path(self) -> Path | None:
        return Path(self.backup_dir).expanduser() if self.backup_dir else None


def load_config() -> AppConfig:
    if not CONFIG_PATH.exists():
        return AppConfig()
    data = json.loads(CONFIG_PATH.read_text("utf-8"))
    return AppConfig(backup_dir=data.get("backup_dir"))


def save_config(config: AppConfig) -> None:
    APP_SUPPORT_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(
        json.dumps({"backup_dir": config.backup_dir}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
