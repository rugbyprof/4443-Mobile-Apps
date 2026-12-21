"""
sqlite_repository.py - the ItemRepository contract, kept in a SQLite file
=========================================================================
Everything you learned in Module 14 lives here and ONLY here: the SQL,
the migrations, the transactions, the lock. Nothing else in the app
imports sqlite3.

Two jobs a repository does that are easy to forget:

  1. TRANSLATE ERRORS. sqlite3.IntegrityError on a duplicate primary key
     becomes DuplicateSku; any other sqlite3.Error becomes StorageError.
     The layers above never see a sqlite3 exception, so swapping storage
     never means changing an `except` somewhere in the UI.

  2. TURN ROWS INTO OBJECTS. The service gets Item and Movement, never a
     sqlite3.Row. Dates are text in the file and datetimes outside it.
"""

from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from .errors import DuplicateSku, StorageError
from .models import Item, Movement

MIGRATIONS = [
    """
    CREATE TABLE items (
        sku             TEXT PRIMARY KEY,
        name            TEXT NOT NULL,
        category        TEXT NOT NULL,
        quantity        INTEGER NOT NULL CHECK (quantity >= 0),
        reorder_level   INTEGER NOT NULL DEFAULT 0,
        unit_cost_cents INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE movements (
        id     INTEGER PRIMARY KEY,
        sku    TEXT NOT NULL REFERENCES items(sku) ON DELETE CASCADE,
        change INTEGER NOT NULL,
        kind   TEXT NOT NULL,
        note   TEXT NOT NULL DEFAULT '',
        at     TEXT NOT NULL
    );
    CREATE INDEX idx_movements_sku ON movements(sku);
    """,
]


def _item(row) -> Item:
    return Item(row["sku"], row["name"], row["category"], row["quantity"],
                row["reorder_level"], row["unit_cost_cents"])


def _movement(row) -> Movement:
    return Movement(row["sku"], row["change"], row["kind"], row["note"],
                    datetime.fromisoformat(row["at"]), row["id"])


class SqliteRepository:
    def __init__(self, path: str | Path):
        self._lock = threading.RLock()
        try:
            self._conn = sqlite3.connect(path, check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA foreign_keys = ON")
            self._migrate()
        except sqlite3.Error as e:
            raise StorageError(f"Couldn't open the inventory file ({e})") from e

    def _migrate(self):
        version = self._conn.execute("PRAGMA user_version").fetchone()[0]
        for number, sql in enumerate(MIGRATIONS, start=1):
            if number > version:
                try:
                    self._conn.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {number};\nCOMMIT;")
                except sqlite3.Error:
                    self._conn.rollback()
                    raise

    def close(self):
        with self._lock:
            self._conn.close()

    # --- the contract ------------------------------------------------------
    def get(self, sku: str) -> Item | None:
        with self._lock, _translated("read"):
            row = self._conn.execute("SELECT * FROM items WHERE sku = ?", (sku,)).fetchone()
        return _item(row) if row else None

    def all(self) -> list[Item]:
        with self._lock, _translated("read"):
            rows = self._conn.execute("SELECT * FROM items ORDER BY name COLLATE NOCASE").fetchall()
        return [_item(r) for r in rows]

    def add(self, item: Item, movement: Movement | None = None) -> None:
        try:
            with self._lock, _translated("save"), self._conn:
                self._conn.execute(
                    "INSERT INTO items (sku, name, category, quantity, reorder_level, unit_cost_cents) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (item.sku, item.name, item.category, item.quantity, item.reorder_level, item.unit_cost_cents),
                )
                if movement:
                    self._insert_movement(movement)
        except StorageError as e:
            if isinstance(e.__cause__, sqlite3.IntegrityError) and "items.sku" in str(e.__cause__):
                raise DuplicateSku(item.sku) from e.__cause__
            raise

    def update(self, item: Item) -> None:
        with self._lock, _translated("save"), self._conn:
            self._conn.execute(
                "UPDATE items SET name = ?, category = ?, reorder_level = ?, unit_cost_cents = ? WHERE sku = ?",
                (item.name, item.category, item.reorder_level, item.unit_cost_cents, item.sku),
            )

    def record(self, item: Item, movement: Movement) -> None:
        with self._lock, _translated("save"), self._conn:       # one transaction: both or neither
            self._conn.execute("UPDATE items SET quantity = ? WHERE sku = ?", (item.quantity, item.sku))
            self._insert_movement(movement)

    def delete(self, sku: str) -> None:
        with self._lock, _translated("delete"), self._conn:
            self._conn.execute("DELETE FROM items WHERE sku = ?", (sku,))   # movements: ON DELETE CASCADE

    def movements(self, sku: str) -> list[Movement]:
        with self._lock, _translated("read"):
            rows = self._conn.execute(
                "SELECT * FROM movements WHERE sku = ? ORDER BY id DESC", (sku,)
            ).fetchall()
        return [_movement(r) for r in rows]

    def _insert_movement(self, m: Movement):
        self._conn.execute(
            "INSERT INTO movements (sku, change, kind, note, at) VALUES (?, ?, ?, ?, ?)",
            (m.sku, m.change, m.kind, m.note, m.at.isoformat(sep=" ", timespec="seconds")),
        )


@contextmanager
def _translated(action: str):
    """`with _translated("save"):` turns any sqlite3.Error into StorageError."""
    try:
        yield
    except sqlite3.Error as e:
        raise StorageError(f"Couldn't {action} the inventory ({e})") from e
