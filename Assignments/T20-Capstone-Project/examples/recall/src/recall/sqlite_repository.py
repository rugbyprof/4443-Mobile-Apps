"""
sqlite_repository.py - the Repository contract, kept in a SQLite file
=====================================================================
All the SQL in Recall is in this file (Modules 14 and 15). It:

  * MIGRATES: PRAGMA user_version says which MIGRATIONS have run; a new
    version of the app adds one at the end and never edits an old one,
    so a phone with last month's database upgrades itself on start.
  * TRANSLATES ERRORS: sqlite3 errors become StorageError (or
    DuplicateName for a deck name that's taken).
  * KEEPS RULES ALL-OR-NOTHING: `with self._conn:` is one transaction.
    An answer updates the card AND adds the review, or does neither.
  * TURNS ROWS INTO OBJECTS: dates are ISO text inside, date/datetime outside.
"""

from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from .errors import DuplicateName, NotFound, StorageError
from .models import Card, Deck, Review, Settings

MIGRATIONS = [
    # 1: the first release
    """
    CREATE TABLE decks (
        id          INTEGER PRIMARY KEY,
        name        TEXT NOT NULL UNIQUE COLLATE NOCASE,
        description TEXT NOT NULL DEFAULT '',
        source      TEXT NOT NULL DEFAULT ''
    );
    CREATE TABLE cards (
        id       INTEGER PRIMARY KEY,
        deck_id  INTEGER NOT NULL REFERENCES decks(id) ON DELETE CASCADE,
        front    TEXT NOT NULL,
        back     TEXT NOT NULL,
        due      TEXT,                                   -- 'YYYY-MM-DD'; NULL = new
        interval INTEGER NOT NULL DEFAULT 0 CHECK (interval >= 0),
        ease     REAL NOT NULL DEFAULT 2.5,
        reps     INTEGER NOT NULL DEFAULT 0,
        lapses   INTEGER NOT NULL DEFAULT 0
    );
    CREATE INDEX idx_cards_deck ON cards(deck_id);
    CREATE TABLE reviews (
        id       INTEGER PRIMARY KEY,
        card_id  INTEGER NOT NULL REFERENCES cards(id) ON DELETE CASCADE,
        deck_id  INTEGER NOT NULL REFERENCES decks(id) ON DELETE CASCADE,
        rating   INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 4),
        at       TEXT NOT NULL,                          -- 'YYYY-MM-DD HH:MM:SS'
        interval INTEGER NOT NULL,
        was_new  INTEGER NOT NULL DEFAULT 0
    );
    CREATE INDEX idx_reviews_at ON reviews(at);
    """,
    # 2: settings (added in 1.1.0: a phone with a 1.0.0 database gets this table on its first start)
    """
    CREATE TABLE settings (
        key   TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );
    """,
]


def _deck(row) -> Deck:
    return Deck(row["name"], row["description"], row["source"], row["id"])


def _card(row) -> Card:
    return Card(row["deck_id"], row["front"], row["back"],
                date.fromisoformat(row["due"]) if row["due"] else None,
                row["interval"], row["ease"], row["reps"], row["lapses"], row["id"])


def _review(row) -> Review:
    return Review(row["card_id"], row["deck_id"], row["rating"], datetime.fromisoformat(row["at"]),
                  row["interval"], bool(row["was_new"]), row["id"])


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

    @property
    def schema_version(self) -> int:
        with self._lock:
            return self._conn.execute("PRAGMA user_version").fetchone()[0]

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # --- decks ---------------------------------------------------------------
    def decks(self) -> list[Deck]:
        with self._lock, _translated("read"):
            rows = self._conn.execute("SELECT * FROM decks ORDER BY name COLLATE NOCASE, id").fetchall()
        return [_deck(r) for r in rows]

    def deck(self, deck_id: int) -> Deck:
        with self._lock, _translated("read"):
            row = self._conn.execute("SELECT * FROM decks WHERE id = ?", (deck_id,)).fetchone()
        if row is None:
            raise NotFound(f"There's no deck {deck_id}")
        return _deck(row)

    def add_deck(self, deck: Deck) -> Deck:
        with self._lock, _named(deck.name), self._conn:
            return self._insert_deck(deck)

    def _insert_deck(self, deck: Deck) -> Deck:
        cursor = self._conn.execute("INSERT INTO decks (name, description, source) VALUES (?, ?, ?)",
                                    (deck.name, deck.description, deck.source))
        return Deck(deck.name, deck.description, deck.source, cursor.lastrowid)

    def update_deck(self, deck: Deck) -> Deck:
        with self._lock, _named(deck.name), self._conn:
            cursor = self._conn.execute("UPDATE decks SET name = ?, description = ?, source = ? WHERE id = ?",
                                        (deck.name, deck.description, deck.source, deck.id))
        if cursor.rowcount == 0:
            raise NotFound(f"There's no deck {deck.id}")
        return deck

    def delete_deck(self, deck_id: int) -> None:
        with self._lock, _translated("delete"), self._conn:
            cursor = self._conn.execute("DELETE FROM decks WHERE id = ?", (deck_id,))   # cards, reviews: CASCADE
        if cursor.rowcount == 0:
            raise NotFound(f"There's no deck {deck_id}")

    # --- cards ---------------------------------------------------------------
    def cards(self, deck_id: int) -> list[Card]:
        self.deck(deck_id)
        with self._lock, _translated("read"):
            rows = self._conn.execute("SELECT * FROM cards WHERE deck_id = ? ORDER BY id", (deck_id,)).fetchall()
        return [_card(r) for r in rows]

    def all_cards(self) -> list[Card]:
        with self._lock, _translated("read"):
            rows = self._conn.execute("SELECT * FROM cards ORDER BY id").fetchall()
        return [_card(r) for r in rows]

    def card(self, card_id: int) -> Card:
        with self._lock, _translated("read"):
            row = self._conn.execute("SELECT * FROM cards WHERE id = ?", (card_id,)).fetchone()
        if row is None:
            raise NotFound(f"There's no card {card_id}")
        return _card(row)

    def add_card(self, card: Card) -> Card:
        self.deck(card.deck_id)
        with self._lock, _translated("save"), self._conn:
            return self._insert_card(card)

    def _insert_card(self, c: Card) -> Card:
        cursor = self._conn.execute(
            "INSERT INTO cards (deck_id, front, back, due, interval, ease, reps, lapses) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (c.deck_id, c.front, c.back, c.due.isoformat() if c.due else None, c.interval, c.ease, c.reps, c.lapses))
        return Card(c.deck_id, c.front, c.back, c.due, c.interval, c.ease, c.reps, c.lapses, cursor.lastrowid)

    def update_card(self, card: Card) -> Card:
        with self._lock, _translated("save"), self._conn:
            self._update_card(card)
        return card

    def _update_card(self, c: Card):
        cursor = self._conn.execute(
            "UPDATE cards SET front = ?, back = ?, due = ?, interval = ?, ease = ?, reps = ?, lapses = ? WHERE id = ?",
            (c.front, c.back, c.due.isoformat() if c.due else None, c.interval, c.ease, c.reps, c.lapses, c.id))
        if cursor.rowcount == 0:
            raise NotFound(f"There's no card {c.id}")

    def delete_card(self, card_id: int) -> None:
        with self._lock, _translated("delete"), self._conn:
            cursor = self._conn.execute("DELETE FROM cards WHERE id = ?", (card_id,))
        if cursor.rowcount == 0:
            raise NotFound(f"There's no card {card_id}")

    # --- reviews ---------------------------------------------------------------
    def record_answer(self, card: Card, review: Review) -> Card:
        with self._lock, _translated("save"), self._conn:       # one transaction: both or neither
            self._update_card(card)
            self._conn.execute(
                "INSERT INTO reviews (card_id, deck_id, rating, at, interval, was_new) VALUES (?, ?, ?, ?, ?, ?)",
                (review.card_id, review.deck_id, review.rating, review.at.isoformat(sep=" ", timespec="seconds"),
                 review.interval, int(review.was_new)))
        return card

    def reviews(self, since: datetime) -> list[Review]:
        with self._lock, _translated("read"):
            rows = self._conn.execute("SELECT * FROM reviews WHERE at >= ? ORDER BY at, id",
                                      (since.isoformat(sep=" ", timespec="seconds"),)).fetchall()
        return [_review(r) for r in rows]

    def import_deck(self, deck: Deck, cards: list[tuple[str, str]]) -> Deck:
        with self._lock, _named(deck.name), self._conn:          # the deck and ALL its cards, or nothing
            saved = self._insert_deck(deck)
            for front, back in cards:
                self._insert_card(Card(saved.id, front, back))
        return saved

    # --- settings ----------------------------------------------------------------
    def settings(self) -> Settings:
        with self._lock, _translated("read"):
            stored = dict(self._conn.execute("SELECT key, value FROM settings").fetchall())
        defaults = Settings()
        try:
            new_per_day = int(stored.get("new_per_day", defaults.new_per_day))
        except ValueError:
            new_per_day = defaults.new_per_day
        return Settings(new_per_day, stored.get("theme", defaults.theme), stored.get("library_url", defaults.library_url))

    def save_settings(self, settings: Settings) -> Settings:
        with self._lock, _translated("save"), self._conn:
            self._conn.executemany(
                "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                [("new_per_day", str(settings.new_per_day)), ("theme", settings.theme),
                 ("library_url", settings.library_url)])
        return settings


@contextmanager
def _translated(action: str):
    """`with _translated("save"):` turns any sqlite3.Error into StorageError."""
    try:
        yield
    except sqlite3.Error as e:
        raise StorageError(f"Couldn't {action} your decks ({e})") from e


@contextmanager
def _named(name: str):
    """Like _translated, but a taken deck name becomes DuplicateName."""
    try:
        yield
    except sqlite3.IntegrityError as e:
        if "decks.name" in str(e):
            raise DuplicateName(f"You already have a deck called {name}") from e
        raise StorageError(f"Couldn't save your decks ({e})") from e
    except sqlite3.Error as e:
        raise StorageError(f"Couldn't save your decks ({e})") from e
