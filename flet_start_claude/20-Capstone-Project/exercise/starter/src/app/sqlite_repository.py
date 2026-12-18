"""
sqlite_repository.py - the Repository contract in a SQLite file (Modules 14 and 15)
==================================================================================
ALL of your app's SQL goes in this file. Keep the four habits:

  * migrations: add a new entry at the END of MIGRATIONS for every change
    to the tables; never edit one that has shipped (a phone has run it)
  * ? placeholders for every value
  * `with self._conn:` around every write: all or nothing
  * sqlite3 errors become StorageError; rows become dataclasses
"""

from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from .errors import NotFound, StorageError
from .models import Note

MIGRATIONS = [
    """
    CREATE TABLE notes (
        id      INTEGER PRIMARY KEY,
        title   TEXT NOT NULL,
        body    TEXT NOT NULL DEFAULT '',
        created TEXT NOT NULL                       -- 'YYYY-MM-DD HH:MM:SS'
    );
    """,
]


def _note(row) -> Note:
    return Note(row["title"], row["body"], datetime.fromisoformat(row["created"]), row["id"])


class SqliteRepository:
    def __init__(self, path: str | Path):
        self._lock = threading.RLock()
        try:
            self._conn = sqlite3.connect(path, check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA foreign_keys = ON")
            self._migrate()
        except sqlite3.Error as e:
            raise StorageError(f"Couldn't open the database ({e})") from e

    def _migrate(self):
        version = self._conn.execute("PRAGMA user_version").fetchone()[0]
        for number, sql in enumerate(MIGRATIONS, start=1):
            if number > version:
                try:
                    self._conn.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {number};\nCOMMIT;")
                except sqlite3.Error:
                    self._conn.rollback()
                    raise

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def notes(self) -> list[Note]:
        with self._lock, _translated("read"):
            rows = self._conn.execute("SELECT * FROM notes ORDER BY created DESC, id DESC").fetchall()
        return [_note(r) for r in rows]

    def note(self, note_id: int) -> Note:
        with self._lock, _translated("read"):
            row = self._conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        if row is None:
            raise NotFound(f"There's no note {note_id}")
        return _note(row)

    def add(self, note: Note) -> Note:
        with self._lock, _translated("save"), self._conn:
            cursor = self._conn.execute("INSERT INTO notes (title, body, created) VALUES (?, ?, ?)",
                                        (note.title, note.body, note.created.isoformat(sep=" ", timespec="seconds")))
        return Note(note.title, note.body, note.created, cursor.lastrowid)

    def update(self, note: Note) -> Note:
        with self._lock, _translated("save"), self._conn:
            cursor = self._conn.execute("UPDATE notes SET title = ?, body = ? WHERE id = ?",
                                        (note.title, note.body, note.id))
        if cursor.rowcount == 0:
            raise NotFound(f"There's no note {note.id}")
        return note

    def delete(self, note_id: int) -> None:
        with self._lock, _translated("delete"), self._conn:
            cursor = self._conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        if cursor.rowcount == 0:
            raise NotFound(f"There's no note {note_id}")


@contextmanager
def _translated(action: str):
    try:
        yield
    except sqlite3.Error as e:
        raise StorageError(f"Couldn't {action} your notes ({e})") from e
