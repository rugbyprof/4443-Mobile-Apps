"""
journal_store.py - The field journal's data (the Module 14 way)
===============================================================
    store = JournalStore(data_dir())         opens journal.db, migrates, keeps photos in photos/
    entry = store.add(note, fix, photo)      fix: a device.Fix or None; photo: JPEG bytes or None
    store.all()                              -> list[Entry], newest first
    store.get(id), store.photo_bytes(entry)
    gone = store.delete(id)                  -> the Entry (its photo file stays, for Undo)
    store.restore(gone)                      same id as before
    store.tidy()                             delete photo files no entry uses any more
    store.add_samples(around=(lat, lon))     a few entries near a point, without photos

Where things live:
    <data folder>/journal.db          one row per entry
    <data folder>/photos/<name>.jpg   the photo, if there is one (a random name)

A photo is a FILE and the database keeps only its name. Databases can
hold bytes (BLOB), but big blobs make every query that touches the
table slower, and files are easy to share and back up.

Run it to check it, without a screen:
    python examples/journal_store.py
"""

import os
import sqlite3
import threading
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path

from device import Fix, offset

MIGRATIONS = [
    # 1
    """
    CREATE TABLE entries (
        id          INTEGER PRIMARY KEY,
        created_at  TEXT NOT NULL,                          -- '2026-12-17 14:05:09', local time
        note        TEXT NOT NULL DEFAULT '',
        lat         REAL CHECK (lat IS NULL OR lat BETWEEN -90 AND 90),
        lon         REAL CHECK (lon IS NULL OR lon BETWEEN -180 AND 180),
        accuracy    REAL CHECK (accuracy IS NULL OR accuracy >= 0),
        photo       TEXT,                                   -- file name in photos/, or NULL
        CHECK (note <> '' OR photo IS NOT NULL),            -- an entry needs SOMETHING in it
        CHECK ((lat IS NULL) = (lon IS NULL))               -- both or neither
    );
    CREATE INDEX idx_entries_created ON entries(created_at);
    """,
]


@dataclass(frozen=True)
class Entry:
    id: int
    created_at: datetime
    note: str
    lat: float | None
    lon: float | None
    accuracy: float | None
    photo: str | None

    @property
    def has_location(self) -> bool:
        return self.lat is not None


class JournalError(Exception):
    """Something the user can fix, e.g. an empty entry."""


class JournalStore:
    def __init__(self, folder: Path, db_name: str = "journal.db"):
        self.folder = Path(folder)
        self.photos = self.folder / "photos"
        self.photos.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self.folder / db_name, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._migrate()

    def close(self) -> None:
        self._conn.close()

    def _migrate(self) -> None:
        version = self._conn.execute("PRAGMA user_version").fetchone()[0]
        for number, sql in enumerate(MIGRATIONS, start=1):
            if number > version:
                try:
                    self._conn.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {number};\nCOMMIT;")
                except sqlite3.Error:
                    self._conn.rollback()
                    raise

    @staticmethod
    def _entry(row: sqlite3.Row) -> Entry:
        return Entry(row["id"], datetime.fromisoformat(row["created_at"]), row["note"],
                     row["lat"], row["lon"], row["accuracy"], row["photo"])

    # --- reading ---

    def all(self) -> list[Entry]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM entries ORDER BY created_at DESC, id DESC").fetchall()
        return [self._entry(r) for r in rows]

    def get(self, entry_id: int) -> Entry | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM entries WHERE id = ?", (entry_id,)).fetchone()
        return self._entry(row) if row else None

    def photo_path(self, entry: Entry) -> Path | None:
        return self.photos / entry.photo if entry.photo else None

    def photo_bytes(self, entry: Entry) -> bytes | None:
        path = self.photo_path(entry)
        return _read_cached(str(path), path.stat().st_mtime) if path and path.exists() else None

    # --- writing ---

    def add(self, note: str, fix: Fix | None = None, photo: bytes | None = None,
            when: datetime | None = None) -> Entry:
        note = note.strip()
        if not note and not photo:
            raise JournalError("Add a photo or write a note.")
        created = (when or datetime.now()).replace(microsecond=0)
        name = None
        if photo:                                             # the file first, then the row that names it
            name = f"{uuid.uuid4().hex[:12]}.jpg"
            _write_safely(self.photos / name, photo)
        try:
            with self._lock, self._conn:
                cur = self._conn.execute(
                    "INSERT INTO entries (created_at, note, lat, lon, accuracy, photo) VALUES (?, ?, ?, ?, ?, ?)",
                    (created.isoformat(sep=" "), note,
                     fix.lat if fix else None, fix.lon if fix else None, fix.accuracy if fix else None, name),
                )
        except sqlite3.Error:
            if name:
                (self.photos / name).unlink(missing_ok=True)  # no row, so no file either
            raise
        return self.get(cur.lastrowid)

    def update_note(self, entry_id: int, note: str) -> Entry:
        note = note.strip()
        entry = self.get(entry_id)
        if entry is None:
            raise JournalError("That entry is gone.")
        if not note and not entry.photo:
            raise JournalError("An entry without a photo needs a note.")
        with self._lock, self._conn:
            self._conn.execute("UPDATE entries SET note = ? WHERE id = ?", (note, entry_id))
        return self.get(entry_id)

    def delete(self, entry_id: int) -> Entry | None:
        entry = self.get(entry_id)
        if entry:
            with self._lock, self._conn:
                self._conn.execute("DELETE FROM entries WHERE id = ?", (entry_id,))
        return entry

    def restore(self, entry: Entry) -> None:
        photo = entry.photo if entry.photo and (self.photos / entry.photo).exists() else None
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO entries (id, created_at, note, lat, lon, accuracy, photo) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (entry.id, entry.created_at.isoformat(sep=" "), entry.note, entry.lat, entry.lon,
                 entry.accuracy, photo),
            )

    def tidy(self) -> int:
        """Delete photo files that no entry points to (left behind by deletes). Returns how many."""
        with self._lock:
            used = {r[0] for r in self._conn.execute("SELECT photo FROM entries WHERE photo IS NOT NULL")}
        removed = 0
        for path in self.photos.glob("*.jpg"):
            if path.name not in used:
                path.unlink(missing_ok=True)
                removed += 1
        return removed

    def delete_all(self) -> None:
        with self._lock, self._conn:
            self._conn.execute("DELETE FROM entries")
        self.tidy()

    def add_samples(self, around: tuple[float, float]) -> int:
        """Five notes within a few hundred metres of `around`, over the last week."""
        now = datetime.now()
        samples = [
            ("Bench under the big oak. Shady all afternoon.", 120, -40, 9, 2),
            ("Bike rack is full by 9 am. Use the one by the gym.", -60, 150, 6, 30),
            ("Saw a red-tailed hawk on the light pole.", 300, 210, 14, 50),
            ("Quiet study spot: second floor, east windows.", 40, 60, 35, 75),
            ("Water fountain here is broken (reported).", -220, -130, 5, 140),
        ]
        for note, north, east, accuracy, hours_ago in samples:
            lat, lon = offset(*around, north_m=north, east_m=east)
            self.add(note, Fix(lat, lon, accuracy), when=now - timedelta(hours=hours_ago))
        return len(samples)


def _write_safely(path: Path, data: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    with open(temporary, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temporary, path)


@lru_cache(maxsize=64)
def _read_cached(path: str, mtime: float) -> bytes:
    """Thumbnails are drawn on every render: read each file once (mtime: a changed file is read again)."""
    with open(path, "rb") as f:
        return f.read()


# --------------------------------------------------------------------------
# Self-test: python examples/journal_store.py
# --------------------------------------------------------------------------

def _self_test() -> None:
    import tempfile

    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    with tempfile.TemporaryDirectory() as tmp:
        store = JournalStore(Path(tmp))
        check("starts empty", store.all() == [])
        a = store.add("  Lunch spot  ", Fix(33.87, -98.52, 7.5))
        check("add trims the note and keeps the fix", a.note == "Lunch spot" and a.lat == 33.87 and a.accuracy == 7.5)
        b = store.add("", None, photo=b"\xff\xd8fake-jpeg")
        check("photo-only entry: file saved in photos/", b.photo.endswith(".jpg") and store.photo_bytes(b) == b"\xff\xd8fake-jpeg")
        check("no location -> has_location False", not b.has_location)
        try:
            store.add("   ")
            check("empty entry refused", False)
        except JournalError:
            check("empty entry refused", True)
        try:
            with store._conn:
                store._conn.execute("INSERT INTO entries (created_at, note, lat) VALUES ('2026-01-01', 'x', 95)")
            check("CHECK refuses lat 95", False)
        except sqlite3.IntegrityError:
            check("CHECK refuses lat 95", True)
        check("newest first (same second: higher id first)", [e.id for e in store.all()] == [b.id, a.id])
        gone = store.delete(b.id)
        check("delete returns the entry, photo file stays", gone.id == b.id and (store.photos / gone.photo).exists())
        store.restore(gone)
        check("restore: same id and photo", store.get(b.id) == gone)
        store.delete(b.id)
        check("tidy removes the orphan photo", store.tidy() == 1 and not (store.photos / gone.photo).exists())
        check("update_note", store.update_note(a.id, "Better lunch spot").note == "Better lunch spot")
        check("samples", store.add_samples((33.87, -98.52)) == 5 and len(store.all()) == 6)
        try:
            store.add("x", Fix(99, 0, 5), photo=b"jpeg")       # CHECK fails: the photo file must not stay
            check("failed add leaves no photo file", False)
        except sqlite3.IntegrityError:
            check("failed add leaves no photo file", len(list(store.photos.glob("*.jpg"))) == 0)
        store.close()
        reopened = JournalStore(Path(tmp))
        check("survives reopening", len(reopened.all()) == 6)
        reopened.close()

    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"\n{sum(ok for _, ok in checks)}/{len(checks)} passed")


if __name__ == "__main__":
    _self_test()
