"""
app_files.py - Where an app keeps its files (shared by this module's examples)
==============================================================================
    data_dir()                  the folder for files that must survive restarts
    read_json(path, default)    load a JSON file; `default` if it's missing
    write_json_safely(path, d)  save a JSON file so a crash can't leave half a file

WHERE IS "THE APP'S FOLDER"?
  * A built app (Module 19) on a phone or desktop gets its own private
    folder from the operating system. Flet puts its path in the
    environment variable FLET_APP_STORAGE_DATA.
  * `flet run` imitates that: FLET_APP_STORAGE_DATA is
    <the script's folder>/.flet/storage/data, and it's also the working
    directory, so sqlite3.connect("notes.db") lands there.
  * `python some_app.py` doesn't set it, so data_dir() falls back to that
    same .flet/storage/data folder next to this file.
Never write next to your code in a real app: on a phone, the app's own
files are read-only.
"""

import json
import os
from pathlib import Path


def data_dir() -> Path:
    """The folder for files that must survive restarts (created if needed)."""
    folder = os.environ.get("FLET_APP_STORAGE_DATA")
    path = Path(folder) if folder else Path(__file__).resolve().parent / ".flet" / "storage" / "data"
    path.mkdir(parents=True, exist_ok=True)
    return path


def read_json(path: Path, default):
    """The file's contents, or `default` when there's no file yet.
    A file that isn't valid JSON raises ValueError: the caller decides."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def write_json_safely(path: Path, data) -> None:
    """Write to a temporary file first, then swap it into place.

    os.replace() swaps in one step: anyone reading the file sees either the
    whole old version or the whole new one, never half of each. If the app
    dies while writing, only the temporary file is damaged."""
    temporary = path.with_name(path.name + ".tmp")
    with open(temporary, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())          # make sure it's really on the disk, not just in a buffer
    os.replace(temporary, path)
