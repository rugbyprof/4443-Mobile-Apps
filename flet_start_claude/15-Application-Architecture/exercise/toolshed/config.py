"""
config.py - settings, read once, at startup
===========================================
    TOOLSHED_STORAGE      "json" (default) or "memory"
    TOOLSHED_FILE         the JSON file (default: toolshed.json in the app's data folder)
    TOOLSHED_DEMO         "1" (default) adds the sample tools to an empty shed; "0" doesn't
    TOOLSHED_DEMO_CLOCK   "1" (default) gives the app a "+1 day" button; "0" uses the real time only

load_config() takes the environment as an argument, so a check can pass
a plain dict instead of changing os.environ.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

STORAGES = ("json", "memory")


@dataclass(frozen=True)
class Config:
    storage: str
    path: Path
    demo_data: bool
    demo_clock: bool


def data_dir(environ) -> Path:
    """The app's data folder (Module 14): FLET_APP_STORAGE_DATA, or .flet/storage/data next to toolshed/."""
    folder = environ.get("FLET_APP_STORAGE_DATA")
    return Path(folder) if folder else Path(__file__).resolve().parent.parent / ".flet" / "storage" / "data"


def load_config(environ=None) -> Config:
    env = os.environ if environ is None else environ
    storage = env.get("TOOLSHED_STORAGE", "json").strip().lower()
    if storage not in STORAGES:
        raise ValueError(f"TOOLSHED_STORAGE must be one of {', '.join(STORAGES)}, not {storage!r}")
    path = Path(env["TOOLSHED_FILE"]) if env.get("TOOLSHED_FILE") else data_dir(env) / "toolshed.json"
    return Config(storage=storage, path=path, demo_data=env.get("TOOLSHED_DEMO", "1") != "0",
                  demo_clock=env.get("TOOLSHED_DEMO_CLOCK", "1") != "0")
