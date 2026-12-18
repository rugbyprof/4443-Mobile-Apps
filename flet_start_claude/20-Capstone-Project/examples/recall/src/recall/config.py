"""
config.py - how this run of Recall is set up, read once at startup
==================================================================
On a phone there are no environment variables to set, so the defaults
ARE the release: SQLite in the app's data folder, sample decks on the
first start. The variables are for you and your tests:

    RECALL_STORAGE   "sqlite" (default) or "memory"
    RECALL_DB        the SQLite file (default: <data folder>/recall.db)
    RECALL_SAMPLES   "1" (default): add the sample decks when there are none; "0": don't
    RECALL_LIBRARY   a library address to use until one is saved in Settings

    RECALL_STORAGE=memory flet run src/main.py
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
    samples: bool
    library_url: str


def data_dir(environ) -> Path:
    """The app's data folder (Module 14): FLET_APP_STORAGE_DATA, or src/.flet/storage/data."""
    folder = environ.get("FLET_APP_STORAGE_DATA")
    return Path(folder) if folder else Path(__file__).resolve().parent.parent / ".flet" / "storage" / "data"


def load_config(environ=None) -> Config:
    env = os.environ if environ is None else environ
    storage = env.get("RECALL_STORAGE", "sqlite").strip().lower()
    if storage not in STORAGES:
        raise ValueError(f"RECALL_STORAGE must be one of {', '.join(STORAGES)}, not {storage!r}")
    db_path = Path(env["RECALL_DB"]) if env.get("RECALL_DB") else data_dir(env) / "recall.db"
    return Config(storage, db_path, env.get("RECALL_SAMPLES", "1") != "0", env.get("RECALL_LIBRARY", "").strip())
