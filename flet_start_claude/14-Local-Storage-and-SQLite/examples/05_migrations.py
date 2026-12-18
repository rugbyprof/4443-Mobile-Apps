"""
Example 05 - Migrations: Changing Tables Without Losing Data
============================================================
A terminal script (no window). Run it and read the output top to bottom.

Your app is on people's phones. Each phone has its own database file,
full of that person's data. Now version 2 of your app needs a new
column. You can't delete their database and start over, and you can't
log in to their phone to fix it. The APP has to upgrade the database
itself, the first time the new version starts.

That's a migration: a numbered step that changes the tables. The
database remembers how many steps it has had in a built-in number,

    PRAGMA user_version          -- read it (0 for a brand-new file)
    PRAGMA user_version = 3      -- set it

and at startup the app runs only the steps the file hasn't had yet.

What this script shows:
  1. THE TRAP: editing your CREATE TABLE IF NOT EXISTS changes nothing
     for a database that already exists.
  2. Version 1 ships. A user saves some expenses.
  3. Version 2 ships with migration 2 (ADD COLUMN). Only migration 2
     runs, and the user's rows are still there.
  4. Version 3 fixes an early mistake (money stored as REAL dollars) by
     REBUILDING the table: new table, copy, drop, rename.
  5. A broken migration 4 fails halfway. Because each migration runs in
     a transaction, NOTHING from it is kept and the version stays 3.
  6. Running the migrations again does nothing. Safe to call at every start.

Run it:
    python examples/05_migrations.py
"""

import sqlite3
import tempfile
from pathlib import Path

MIGRATIONS = [
    # 1 - the first release. (Storing dollars as REAL is a mistake we fix in 3.)
    """
    CREATE TABLE expenses (
        id       INTEGER PRIMARY KEY,
        amount   REAL NOT NULL,
        spent_on TEXT NOT NULL
    );
    """,
    # 2 - users asked for categories
    """
    ALTER TABLE expenses ADD COLUMN category TEXT NOT NULL DEFAULT 'Other';
    """,
    # 3 - switch to whole cents. SQLite can't change a column's type,
    #     so build the table we want, copy the rows across, swap.
    #     (With PRAGMA foreign_keys = ON, turn it off around a rebuild:
    #     see "Making Other Kinds Of Table Schema Changes" in the SQLite docs.)
    """
    CREATE TABLE expenses_new (
        id           INTEGER PRIMARY KEY,
        amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
        spent_on     TEXT NOT NULL,
        category     TEXT NOT NULL DEFAULT 'Other'
    );
    INSERT INTO expenses_new (id, amount_cents, spent_on, category)
        SELECT id, CAST(ROUND(amount * 100) AS INTEGER), spent_on, category FROM expenses;
    DROP TABLE expenses;
    ALTER TABLE expenses_new RENAME TO expenses;
    CREATE INDEX idx_expenses_spent_on ON expenses(spent_on);
    """,
]

BROKEN_4 = """
    ALTER TABLE expenses ADD COLUMN note TEXT NOT NULL DEFAULT '';
    UPDATE expenses SET notes = 'typo in the column name';
"""


def migrate(conn: sqlite3.Connection, migrations: list[str]) -> int:
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    for number, sql in enumerate(migrations, start=1):
        if number <= version:
            continue
        print(f"   running migration {number} ...")
        try:
            conn.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {number};\nCOMMIT;")
        except sqlite3.Error as e:
            conn.rollback()
            print(f"   migration {number} FAILED: {e}. Rolled back.")
            raise
        version = number
    if version == len(migrations):
        print(f"   database is at version {version}")
    return version


def show(conn: sqlite3.Connection):
    columns = [f"{r[1]} {r[2]}" for r in conn.execute("PRAGMA table_info(expenses)")]
    print(f"   version {conn.execute('PRAGMA user_version').fetchone()[0]} | columns: {', '.join(columns)}")
    for row in conn.execute("SELECT * FROM expenses ORDER BY id"):
        print("     ", tuple(row))


def heading(text):
    print(f"\n{'=' * 64}\n{text}\n{'=' * 64}")


def main():
    folder = Path(tempfile.mkdtemp())

    heading("1. The trap: editing CREATE TABLE IF NOT EXISTS")
    trap = sqlite3.connect(folder / "trap.db")
    trap.execute("CREATE TABLE IF NOT EXISTS expenses (id INTEGER PRIMARY KEY, amount_cents INTEGER)")
    with trap:
        trap.execute("INSERT INTO expenses (amount_cents) VALUES (?)", (450,))
    print("   v1 created the table and saved a row.")
    print("   v2's code now says: CREATE TABLE IF NOT EXISTS expenses (..., category TEXT)")
    trap.execute("CREATE TABLE IF NOT EXISTS expenses (id INTEGER PRIMARY KEY, amount_cents INTEGER, category TEXT)")
    try:
        with trap:
            trap.execute("INSERT INTO expenses (amount_cents, category) VALUES (?, ?)", (300, "Food"))
    except sqlite3.OperationalError as e:
        print(f"   OperationalError: {e}")
        print("   The table already existed, so IF NOT EXISTS skipped the whole statement.")
        print("   It works on YOUR machine (you deleted the file). It breaks on every user's phone.")
    trap.close()

    path = folder / "money.db"

    heading("2. Version 1 ships")
    conn = sqlite3.connect(path)
    migrate(conn, MIGRATIONS[:1])
    with conn:
        conn.executemany("INSERT INTO expenses (amount, spent_on) VALUES (?, ?)",
                         [(4.5, "2026-12-01"), (12.1, "2026-12-02"), (4.35, "2026-12-02")])
    show(conn)
    conn.close()

    heading("3. Months later, version 2 ships (same file, user's data inside)")
    conn = sqlite3.connect(path)
    migrate(conn, MIGRATIONS[:2])          # only migration 2 runs
    with conn:
        conn.execute("INSERT INTO expenses (amount, spent_on, category) VALUES (?, ?, ?)", (8.99, "2026-12-05", "Fun"))
    show(conn)
    print("   Old rows got the DEFAULT 'Other'. Nothing was lost.")
    conn.close()

    heading("4. Version 3 rebuilds the table to store cents")
    conn = sqlite3.connect(path)
    migrate(conn, MIGRATIONS)
    show(conn)
    print("   4.5 became 450, 12.1 became 1210, 4.35 became 435. Same ids.")
    print(f"   (ROUND matters: 4.35 * 100 is {4.35 * 100} in floating point,")
    print("   and CAST alone would cut that down to 434.)")

    heading("5. A broken migration 4")
    try:
        migrate(conn, [*MIGRATIONS, BROKEN_4])
    except sqlite3.Error:
        pass
    show(conn)
    print("   No 'note' column and still version 3: the ADD COLUMN was rolled back with")
    print("   the failed UPDATE. Fix the migration, ship again, and it runs cleanly.")
    print("   (A real app would show 'Couldn't update your data' instead of carrying on.)")

    heading("6. Running the migrations again")
    migrate(conn, MIGRATIONS)
    print("   Nothing ran. That's why it's safe to call migrate() every time the app starts.")
    conn.close()

    for f in folder.iterdir():
        f.unlink()
    folder.rmdir()


if __name__ == "__main__":
    main()
