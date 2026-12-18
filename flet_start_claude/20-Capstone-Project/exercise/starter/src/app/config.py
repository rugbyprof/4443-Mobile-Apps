"""
config.py - settings from the environment, read once at startup
================================================================
The defaults ARE the release (a phone has no environment variables):

    APP_STORAGE   "sqlite" (default) or "memory"
    APP_DB        the SQLite file (default: <data folder>/app.db)

Rename the variables after your app (Recall uses RECALL_STORAGE...).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

STORAGES = ("sqlite", "memory")


@dataclass(frozen=True)
class Config:
    storage: str
    db_path: Path


def data_dir(environ) -> Path:
    folder = environ.get("FLET_APP_STORAGE_DATA")
    return Path(folder) if folder else Path(__file__).resolve().parent.parent / ".flet" / "storage" / "data"


def load_config(environ=None) -> Config:
    env = os.environ if environ is None else environ
    storage = env.get("APP_STORAGE", "sqlite").strip().lower()
    if storage not in STORAGES:
        raise ValueError(f"APP_STORAGE must be one of {', '.join(STORAGES)}, not {storage!r}")
    db_path = Path(env["APP_DB"]) if env.get("APP_DB") else data_dir(env) / "app.db"
    return Config(storage, db_path)
