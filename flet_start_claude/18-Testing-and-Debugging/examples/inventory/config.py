"""
config.py - settings, read once, at startup
===========================================
Things that change between runs (where the data goes, which storage,
whether to add demo data) come from environment variables, never from
constants scattered through the code:

    INVENTORY_STORAGE   "sqlite" (default) or "memory"
    INVENTORY_DB        path of the SQLite file (default: the app's data folder)
    INVENTORY_DEMO      "1" (default) adds the sample items to an empty inventory; "0" doesn't

Try:
    INVENTORY_STORAGE=memory flet run examples/07_inventory_manager.py

load_config() takes the environment as an argument, so a test can pass
a plain dict instead of changing os.environ.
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
    demo_data: bool


def data_dir(environ) -> Path:
    """The app's data folder (Module 14): FLET_APP_STORAGE_DATA, or .flet/storage/data in examples/."""
    folder = environ.get("FLET_APP_STORAGE_DATA")
    return Path(folder) if folder else Path(__file__).resolve().parent.parent / ".flet" / "storage" / "data"


def load_config(environ=None) -> Config:
    env = os.environ if environ is None else environ
    storage = env.get("INVENTORY_STORAGE", "sqlite").strip().lower()
    if storage not in STORAGES:
        raise ValueError(f"INVENTORY_STORAGE must be one of {', '.join(STORAGES)}, not {storage!r}")
    db_path = Path(env["INVENTORY_DB"]) if env.get("INVENTORY_DB") else data_dir(env) / "inventory.db"
    return Config(storage=storage, db_path=db_path, demo_data=env.get("INVENTORY_DEMO", "1") != "0")
