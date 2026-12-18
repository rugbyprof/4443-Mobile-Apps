"""
Example 01 - SQLite in the Terminal
===================================
Before any screens: what a database does, one statement at a time.
A plain Python script (no Flet). Run it and read each step:

    python examples/01_sqlite_basics.py

SQLite is a whole database in ONE FILE, with no server: Python's
built-in `sqlite3` module reads and writes it. Every phone has it; so do
browsers, and most of the apps you use.

    conn = sqlite3.connect("money.db")             # opens the file (creates it if needed)
    conn.execute("CREATE TABLE ...")               # describe a table once
    conn.execute("INSERT INTO t (a, b) VALUES (?, ?)", (1, "x"))   # ? = a value, filled in safely
    conn.commit()                                  # nothing is saved until you commit
    rows = conn.execute("SELECT ... WHERE a = ?", (1,)).fetchall()

The database file goes in a temporary folder and is deleted at the end.
"""

import sqlite3
import tempfile
from pathlib import Path

FOLDER = Path(tempfile.mkdtemp())
DB = FOLDER / "money.db"


def step(title):
    print("\n" + "=" * 70 + f"\n{title}\n" + "=" * 70)


def show(rows):
    for row in rows:
        print("  ", tuple(row))


# ----------------------------------------------------------------------
step("1. Connect (this creates the file) and create a table")
conn = sqlite3.connect(DB)
conn.execute("""
    CREATE TABLE expenses (
        id           INTEGER PRIMARY KEY,           -- SQLite numbers the rows for you
        amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
        category     TEXT    NOT NULL,
        spent_on     TEXT    NOT NULL,              -- a date, as 'YYYY-MM-DD'
        note         TEXT    NOT NULL DEFAULT ''
    )
""")
print(f"  Created {DB.name}: {DB.stat().st_size} bytes. A database is just a file.")

# ----------------------------------------------------------------------
step("2. INSERT with ? placeholders, then COMMIT")
cursor = conn.execute("INSERT INTO expenses (amount_cents, category, spent_on, note) VALUES (?, ?, ?, ?)",
                      (1250, "Food", "2026-03-02", "Lunch"))
print(f"  The new row's id: {cursor.lastrowid}")
conn.executemany("INSERT INTO expenses (amount_cents, category, spent_on, note) VALUES (?, ?, ?, ?)", [
    (480, "Coffee", "2026-03-02", "Latte"),
    (2599, "Books", "2026-03-03", "Fluent Python (used)"),
    (900, "Food", "2026-03-04", "Pizza slice and a drink"),
    (350, "Coffee", "2026-03-05", ""),
    (4200, "Transport", "2026-03-05", "Bus pass"),
])
conn.commit()
print("  Six rows, committed: they're in the file now.")

# ----------------------------------------------------------------------
step("3. Forget to commit, and it's gone")
conn.execute("INSERT INTO expenses (amount_cents, category, spent_on) VALUES (99999, 'Oops', '2026-03-06')")
conn.close()                                    # no commit!
conn = sqlite3.connect(DB)
count = conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
print(f"  Reopened the file: {count} rows. The uncommitted 'Oops' row was thrown away.")

# ----------------------------------------------------------------------
step("4. SELECT: rows come back as tuples, or by name with sqlite3.Row")
show(conn.execute("SELECT id, amount_cents, category FROM expenses").fetchall())
conn.row_factory = sqlite3.Row
row = conn.execute("SELECT * FROM expenses WHERE id = ?", (3,)).fetchone()
print(f"  With row_factory = sqlite3.Row: row['note'] = {row['note']!r}, row['amount_cents'] = {row['amount_cents']}")

# ----------------------------------------------------------------------
step("5. WHERE, ORDER BY, LIMIT")
print("  Coffee or Food, biggest first, at most 3:")
show(conn.execute("""
    SELECT spent_on, category, amount_cents FROM expenses
    WHERE category IN (?, ?)
    ORDER BY amount_cents DESC
    LIMIT 3
""", ("Coffee", "Food")))
print("  Notes containing 'pizza' (LIKE ignores case for English letters):")
show(conn.execute("SELECT id, note FROM expenses WHERE note LIKE ?", ("%pizza%",)))

# ----------------------------------------------------------------------
step("6. UPDATE and DELETE: rowcount says how many rows changed")
with conn:                                     # commits at the end of the block
    changed = conn.execute("UPDATE expenses SET note = ? WHERE category = ? AND note = ''",
                           ("Espresso", "Coffee")).rowcount
    print(f"  UPDATE changed {changed} row(s)")
    deleted = conn.execute("DELETE FROM expenses WHERE id = ?", (999,)).rowcount
    print(f"  DELETE of id 999 changed {deleted} row(s): no error, just nothing to delete")

# ----------------------------------------------------------------------
step("7. NEVER build SQL with f-strings: SQL injection")
typed = "x' OR '1'='1"                         # what someone typed in a search box
unsafe = f"SELECT COUNT(*) FROM expenses WHERE category = '{typed}'"
print(f"  The f-string made:  {unsafe}")
print(f"  ...which matches {conn.execute(unsafe).fetchone()[0]} rows: ALL of them. With DELETE, it deletes them all.")
safe = conn.execute("SELECT COUNT(*) FROM expenses WHERE category = ?", (typed,)).fetchone()[0]
print(f"  With ? the text is only ever a VALUE: {safe} rows (no category is called that).")

# ----------------------------------------------------------------------
step("8. Transactions: all of it, or none of it")
conn.execute("CREATE TABLE envelopes (name TEXT PRIMARY KEY, cents INTEGER NOT NULL CHECK (cents >= 0))")
with conn:
    conn.executemany("INSERT INTO envelopes VALUES (?, ?)", [("Food", 5000), ("Fun", 1000)])


def move(cents, source, target):
    """Move money between envelopes: two UPDATEs that must both happen."""
    with conn:                                 # commit if the block finishes, ROLLBACK if it raises
        conn.execute("UPDATE envelopes SET cents = cents + ? WHERE name = ?", (cents, target))
        conn.execute("UPDATE envelopes SET cents = cents - ? WHERE name = ?", (cents, source))


move(2000, "Food", "Fun")
show(conn.execute("SELECT * FROM envelopes"))
try:
    move(9000, "Fun", "Food")                  # Fun only has 3000: the CHECK fails on the 2nd UPDATE
except sqlite3.IntegrityError as error:
    print(f"  IntegrityError: {error}")
print("  After the failed move, the FIRST update was rolled back too:")
show(conn.execute("SELECT * FROM envelopes"))

# ----------------------------------------------------------------------
step("9. Asking questions: COUNT, SUM, AVG, GROUP BY")
show(conn.execute("""
    SELECT category, COUNT(*) AS how_many, SUM(amount_cents) AS total, ROUND(AVG(amount_cents)) AS average
    FROM expenses
    GROUP BY category
    ORDER BY total DESC
"""))
print("  The database adds it up: no Python loop, and only the answers come back.")
first, last = conn.execute("SELECT MIN(spent_on), MAX(spent_on) FROM expenses").fetchone()
print(f"  Dates as 'YYYY-MM-DD' text sort and compare correctly: from {first} to {last}")

# ----------------------------------------------------------------------
step("10. The rules in the table protect the data")
for values, why in [((None, "Food", "2026-03-07"), "no amount"), ((-5, "Food", "2026-03-07"), "a negative amount")]:
    try:
        with conn:
            conn.execute("INSERT INTO expenses (amount_cents, category, spent_on) VALUES (?, ?, ?)", values)
    except sqlite3.IntegrityError as error:
        print(f"  {why:18} → IntegrityError: {error}")

# ----------------------------------------------------------------------
step("11. Money is whole cents, never floats")
print(f"  0.1 + 0.2 = {0.1 + 0.2!r}  (floats can't store 0.1 exactly)")
print(f"  10 + 20 cents = {10 + 20}  (integers can)")
print("  So the table stores amount_cents INTEGER: 12.50 is stored as 1250.")

conn.close()
for f in FOLDER.iterdir():
    f.unlink()
FOLDER.rmdir()
print("\nDone. (The temporary database was deleted.) Next: Example 02.")
