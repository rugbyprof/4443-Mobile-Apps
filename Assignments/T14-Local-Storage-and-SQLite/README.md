<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T14-Local-Storage-and-SQLite
name: T14-Local-Storage-and-SQLite
title: Local Storage and SQLite
description: Where an app's data should live; the app's data folder; JSON files that
  survive a crash; SQLite tables, types and constraints; CRUD with placeholders and
  why f-strings are dangerous; transactions; money, dates and booleans; reports with
  GROUP BY, JOIN and LIMIT/OFFSET; migrations with PRAGMA user_version; speed, threads
  and indexes; a store class; build an expense tracker.
category: Assignments
date_due:
  month: 4
  day: 7
  year: 2027
  hour: 2359
```

</details>

# Module 14: Local Storage and SQLite

<center><img src="./images/progress-14.svg" width="600"></center>

**Practical application:** Expense tracker

> **Time:** 5 hours
> **You need:** Module 05 (`use_state`, `use_effect`), Module 06 (validation, error text under a field), Module 07 (`SharedPreferences`), Module 10 (lists, keys, `Dismissible`), Module 11 (`use_dialog`, SnackBars with Undo) and Module 13 (`asyncio.to_thread`, the heartbeat). So far, everything an app knew was lost when it closed, or lived on someone else's server. This module keeps data **on the device**: a small file for small things, and a real database, SQLite, for everything else.

---

## Learning objectives

By the end of this module you can:

1. Choose where a piece of data belongs: in state, in SharedPreferences, in a file, in SQLite, or on a server.
2. Find the app's **data folder**, and save a file so a crash can't leave half of it behind.
3. Create **tables** with sensible types and **constraints** (`PRIMARY KEY`, `NOT NULL`, `CHECK`, `UNIQUE`, `REFERENCES`).
4. Create, read, update and delete rows using `?` **placeholders**, and explain why building SQL with f-strings is dangerous.
5. Use **transactions**: what `commit` and `rollback` do, and why one transaction around many writes is hundreds of times faster.
6. Ask the database for answers instead of looping in Python: `WHERE`, `ORDER BY`, `LIMIT`/`OFFSET`, `COUNT`/`SUM`, `GROUP BY`, `JOIN` and `LEFT JOIN`.
7. Change the tables of an app that's already installed, with numbered **migrations** and `PRAGMA user_version`.
8. Keep a database app responsive: when a query can run in a handler, when it belongs in a thread, and what an **index** is for.
9. Organise a database app: all the SQL in one **store** class, plain objects for the UI, and a fresh read after every write.

---

## 1. Background

### 1.1 Where should this data live?

| Kind of data                                             | Where                                   | Example in this course                |
| -------------------------------------------------------- | --------------------------------------- | ------------------------------------- |
| What's on screen right now: a draft, the selected tab    | **State** (`use_state`). Gone when the app closes | Every module so far              |
| A handful of settings                                    | **SharedPreferences** (Module 07)       | Theme, currency symbol                |
| One small document, always loaded whole                  | A **JSON file** in the data folder      | A packing list, the last 10 searches  |
| Many records you search, sort, count or total            | **SQLite**                              | Expenses, notes, habits               |
| Shared between people or devices; must survive losing the phone | A **server** (Module 12)         | Club events, room bookings            |

Two questions settle most cases. *Do I ever need just some of it?* (Search, filter, page, total.) Then it's a database, not a file. *Does anyone else need it?* Then it's a server, perhaps with a local copy.

A JSON file is simple, and fine while it's small: you read all of it at the start and write all of it after each change. That stops being fine when "all of it" is 5,000 expenses and you only wanted this month's total. SQLite reads just the rows it needs, keeps the data valid with constraints, and saves changes safely in **transactions**.

### 1.2 The app's data folder

Where do the files go? **Not** next to your code: on a phone, an installed app's own files are read-only, and on a desktop they may be replaced by the next update. Every operating system gives each app a private folder for its data.

Flet tells your app where that is, in the environment variable `FLET_APP_STORAGE_DATA`. `flet run` imitates it during development: the variable points to `.flet/storage/data` **inside the folder of the script you ran**, and that folder is also the working directory. (`flet run` also sets `FLET_APP_STORAGE_TEMP` for files you can lose.) Plain `python app.py` sets nothing, so the examples' helper falls back to the same folder:

```python
def data_dir() -> Path:
    folder = os.environ.get("FLET_APP_STORAGE_DATA")
    path = Path(folder) if folder else Path(__file__).resolve().parent / ".flet" / "storage" / "data"
    path.mkdir(parents=True, exist_ok=True)
    return path

DB_PATH = data_dir() / "expenses.db"
```

(When you need one of the device's *other* folders, such as Documents or Downloads, the `ft.StoragePaths` service has an `async` method for each. Flet's docs recommend the environment variable for the app's own data.)

All of this module's examples share that helper, in [`examples/app_files.py`](examples/app_files.py). After running a few of them, look inside `examples/.flet/storage/data/`: there's every file they saved. Delete that folder to start fresh. (The `.gitignore` keeps it, and every `.db` file, out of git.)

> **Web apps are different.** When a Flet app runs as a web app (`flet run --web`, or deployed to a server), your Python code runs **on the server**. Its files and its SQLite database are on the server too, and every visitor shares them. `SharedPreferences`, by contrast, is stored in each visitor's browser. This module is about apps that run on the user's own device.

### 1.3 Saving a file so a crash can't break it

```python
with open(path, "w") as f:      # the file is EMPTY from this moment
    json.dump(data, f)          # if the app dies here, half a file is left
```

`open(path, "w")` empties the file before writing a byte. If the battery dies or the app is killed halfway, the next start finds half a JSON document, and the user's list is gone. The fix is to write a **new** file, then swap it in:

```python
def write_json_safely(path, data):
    temporary = path.with_name(path.name + ".tmp")
    with open(temporary, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.flush()
        os.fsync(f.fileno())            # really on the disk, not just in a buffer
    os.replace(temporary, path)          # the swap is all-or-nothing
```

`os.replace` swaps in one step on every operating system: afterwards `path` is either the complete old file or the complete new one. A crash only ever damages the `.tmp` file.

And if a file is damaged anyway (a bug, a full disk)? Don't crash, and don't silently save over it: move it aside, tell the user, start empty. Example 02 shows both.

### 1.4 SQLite in one page

SQLite is a complete database in **one ordinary file**, with no server to install. Python's `sqlite3` module comes with Python. SQLite is on every phone, in every browser, and inside many of the apps you use.

A database holds **tables**. A table is like a spreadsheet with fixed columns, where each **row** is one record:

```sql
CREATE TABLE expenses (
    id           INTEGER PRIMARY KEY,                      -- a unique number, filled in for you
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    category_id  INTEGER NOT NULL REFERENCES categories(id),
    spent_on     TEXT NOT NULL,                            -- '2026-12-17'
    note         TEXT NOT NULL DEFAULT ''
);
```

| Part                    | Meaning                                                                         |
| ----------------------- | ------------------------------------------------------------------------------- |
| `INTEGER PRIMARY KEY`   | The row's id. Leave it out of an `INSERT` and SQLite picks the next number      |
| `INTEGER`, `REAL`, `TEXT`, `BLOB` | Whole numbers, decimals, text, raw bytes. (SQLite is relaxed about types: see Common mistakes) |
| `NOT NULL`              | A value is required                                                             |
| `DEFAULT ''`            | The value used when an `INSERT` doesn't give one                                |
| `CHECK (...)`           | A rule every row must pass, or the write is refused                             |
| `UNIQUE`                | No two rows may have the same value. `COLLATE NOCASE` ignores capitals          |
| `REFERENCES t(id)`      | A **foreign key**: must be the id of a row in `t`                               |

**Constraints are your last line of defence.** Validate in the form (Module 06) for friendly messages, and let the database refuse bad data anyway: a bug elsewhere can't sneak a negative amount past a `CHECK`. A refused write raises `sqlite3.IntegrityError`.

### 1.5 Talking to SQLite from Python

```python
import sqlite3

conn = sqlite3.connect(DB_PATH)          # opens the file, or creates it
conn.row_factory = sqlite3.Row           # rows you can read by name: row["note"]
conn.execute("PRAGMA foreign_keys = ON") # SQLite only enforces REFERENCES when asked, per connection

with conn:                               # a transaction: commit at the end, or roll back on an error
    cur = conn.execute(
        "INSERT INTO expenses (amount_cents, category_id, spent_on, note) VALUES (?, ?, ?, ?)",
        (1250, 1, "2026-12-17", "Lunch"),
    )
new_id = cur.lastrowid                   # the id SQLite picked

rows = conn.execute(
    "SELECT * FROM expenses WHERE spent_on >= ? ORDER BY spent_on DESC", ("2026-12-01",)
).fetchall()                             # a list of rows; .fetchone() gives one row or None
for row in rows:
    print(row["spent_on"], row["amount_cents"])
```

Those few calls are almost the whole API: `execute` (and `executemany` for many rows of the same statement), `fetchone`/`fetchall`, `lastrowid` after an `INSERT`, `rowcount` after an `UPDATE` or `DELETE` (how many rows changed), and `with conn:` around writes.

### 1.6 Placeholders, never f-strings

Every value goes into SQL through a `?`, with the values passed separately:

```python
conn.execute("SELECT * FROM expenses WHERE note = ?", (text,))       # ✓
conn.execute(f"SELECT * FROM expenses WHERE note = '{text}'")        # ✗ never
```

The f-string version breaks the first time someone types `Mum's birthday` (the apostrophe ends the string: a syntax error). Worse, a user who types `' OR '1'='1` changes what the query **means**:

```sql
SELECT * FROM expenses WHERE note = '' OR '1'='1'      -- every row
```

That's **SQL injection**, one of the oldest and most common security holes there is. With `?`, the value is sent separately from the SQL and can never become part of the command. Example 01 shows the attack matching every row, and the placeholder version matching none.

Some details:

- **One value: a tuple of one**, `(text,)`, with the comma.
- **`LIKE` searches:** put the wildcards in the value, not the SQL: `"... WHERE note LIKE ?", (f"%{query}%",)`.
- **Named placeholders** take a dict: `"VALUES (:id, :note)", {"id": 3, "note": "x"}`.
- **Placeholders are for values only.** Table and column names can't be `?`. If one must vary, pick it from a fixed list in your code, never from user input.

### 1.7 Transactions

Nothing you write is saved until it's **committed**. A transaction is a group of changes saved together, all or nothing:

```python
with conn:                                     # BEGIN (Python adds it before the first write)
    conn.execute("UPDATE envelopes SET cents = cents - ? WHERE name = ?", (500, "Food"))
    conn.execute("UPDATE envelopes SET cents = cents + ? WHERE name = ?", (500, "Fun"))
# COMMIT here. If either statement raised, ROLLBACK instead: neither change is kept.
```

- `with conn:` commits when the block ends normally and **rolls back** when it ends with an exception. It does **not** close the connection.
- Forget to commit and your changes vanish when the connection closes. Example 01 step 3 shows a row disappearing that way.
- **Speed:** each commit waits until the data is really on the disk. 1,000 inserts, each with its own commit, means 1,000 waits; inside one `with conn:` it's one. On a laptop that's about 0.9 s against 2 ms (Example 06). Group writes that belong together.
- `conn.executescript(sql)` runs several statements at once, but it **commits** any open transaction first. Use it for setup and migrations, not in the middle of your own transaction.

### 1.8 Money, dates and yes/no

| Value       | Store as                  | Why                                                                         |
| ----------- | ------------------------- | --------------------------------------------------------------------------- |
| Money       | `INTEGER` cents: `1250`   | `0.1 + 0.2 == 0.30000000000000004`. In cents, maths is exact               |
| A date      | `TEXT` `'2026-12-17'`     | Sorts and compares correctly **as text**: `'2026-12-01' < '2026-12-17'`     |
| A date-time | `TEXT` `'2026-12-17 14:05:00'` | Same, as long as every value has the same format                       |
| Yes/no      | `INTEGER` `0` or `1`      | SQLite has no boolean type                                                  |

Turning what the user typed into cents: don't multiply a float by 100 (`4.35 * 100` is `434.99999999999994`). Use `Decimal`, as `parse_amount()` in [`expense_store.py`](examples/expense_store.py) does: `parse_amount("12.5") == 1250`. Show money with integer maths: `f"{cents // 100}.{cents % 100:02d}"`.

Turning dates into text and back: `day.isoformat()` and `date.fromisoformat(text)`.

### 1.9 Asking the database questions

Don't load every row into Python and loop over it to add things up. Ask for the answer:

```sql
-- One month. Dates are ISO text, so a range works, and it can use an index
SELECT * FROM expenses WHERE spent_on >= '2026-12-01' AND spent_on < '2027-01-01';

-- Totals: one row back
SELECT COUNT(*), SUM(amount_cents), MAX(amount_cents) FROM expenses WHERE ...;

-- One row per group
SELECT spent_on, SUM(amount_cents) AS total FROM expenses GROUP BY spent_on;

-- Biggest first, five of them; a page at a time
SELECT ... ORDER BY amount_cents DESC LIMIT 5;
SELECT ... ORDER BY spent_on DESC LIMIT 10 OFFSET 20;     -- rows 21-30

-- Columns from two tables
SELECT e.note, c.name FROM expenses AS e JOIN categories AS c ON c.id = e.category_id;
```

The one that catches everybody is **`LEFT JOIN`**. "Spending per category" with a plain `JOIN` leaves out categories with no expenses. `LEFT JOIN` keeps every category, with `NULL` where nothing matched (`COALESCE(SUM(...), 0)` turns that into 0). And the month test must go in the `ON` part: in `WHERE` it would throw the empty categories away again.

```sql
SELECT c.name, COALESCE(SUM(e.amount_cents), 0) AS spent
FROM categories AS c
LEFT JOIN expenses AS e ON e.category_id = c.id AND e.spent_on >= ? AND e.spent_on < ?
GROUP BY c.id
ORDER BY spent DESC;
```

Example 04 runs all of these and shows each query's SQL, row count and time.

### 1.10 Changing the tables later: migrations

Version 1 of your app is on 500 phones, each with its own database full of that person's data. Version 2 needs a new column. You can't delete their databases, and you can't log in to their phones. **The app has to upgrade its own database** the first time the new version starts.

The trap: editing your `CREATE TABLE IF NOT EXISTS` does nothing, because the table already exists on every phone. It works on your machine (you deleted the file), and breaks on everyone else's.

A **migration** is one numbered step that changes the tables. The database stores a number, `PRAGMA user_version` (0 in a new file), and at startup the app runs only the steps the file hasn't had:

```python
MIGRATIONS = [
    """CREATE TABLE expenses (...);""",                                  # 1
    """ALTER TABLE categories ADD COLUMN budget_cents INTEGER NOT NULL DEFAULT 0;""",   # 2
]

def migrate(conn):
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    for number, sql in enumerate(MIGRATIONS, start=1):
        if number > version:
            try:
                conn.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {number};\nCOMMIT;")
            except sqlite3.Error:
                conn.rollback()            # nothing from a failed step is kept
                raise
            version = number
    return version
```

The rules: **append** new migrations, never edit one that has shipped; run each one **and** its version number in one transaction; call `migrate()` every time the app starts (it does nothing when the file is up to date).

`ALTER TABLE` can add, rename and (in newer SQLite) drop a column. It can't change a column's type or constraints. For that, build the table you want, copy the rows across with `INSERT INTO new SELECT ... FROM old`, drop the old one and rename the new one. Example 05 does exactly that.

### 1.11 SQLite and a responsive app

`sqlite3` is **blocking**: while a query runs, the event loop waits (Module 13). Usually that's fine, because a typical query in a small app takes well under a millisecond, much less than one frame. Call those directly from your handlers.

Big jobs are different: importing thousands of rows, exporting a CSV, a report over a million rows. Run them in a thread, exactly as in Module 13:

```python
async def export(e):
    count = await asyncio.to_thread(store.export_csv, path)
```

SQLite lets go of Python's GIL while it works, so a database job in a thread costs the UI almost nothing. Example 06 freezes the app for two seconds with a 3,000,000-row job, then runs the same job in a thread without a hiccup.

**Threads and connections.** By default, a connection may only be used by the thread that opened it (`ProgrammingError` otherwise). Two safe patterns:

- **One connection per job:** the function you pass to `to_thread` opens its own connection, uses it, and closes it. (Example 06.)
- **One shared connection**, opened with `check_same_thread=False`, and a `threading.Lock` so only one thread uses it at a time. (`expense_store.py`.)

**Indexes.** To find rows by a column, SQLite reads **every** row (a *scan*), unless that column has an **index**, a sorted copy of it that leads straight to the matching rows. `EXPLAIN QUERY PLAN` tells you which:

```sql
EXPLAIN QUERY PLAN SELECT COUNT(*) FROM big WHERE note = ?;
-- SCAN big                                          no index: reads all 3,000,000 rows (88 ms)
CREATE INDEX idx_big_note ON big(note);
-- SEARCH big USING COVERING INDEX idx_big_note      (23 µs)
```

Indexes make the file bigger and every insert a little slower. Index the columns you search or sort by often (`spent_on` here), not everything. Primary keys and `UNIQUE` columns get one automatically.

### 1.12 Organising a database app

Put all the SQL in **one class**, and give the UI plain Python objects:

```python
store = ExpenseStore(data_dir() / "expenses.db")     # opens, switches on foreign keys, migrates
store.add(1250, food.id, date.today(), "Lunch")
expenses = store.month(2026, 12)                     # -> list[Expense], newest first
gone = store.delete(expense.id)                      # returns the Expense, for Undo
store.restore(gone)                                  # same id as before
```

The UI never sees a cursor or a row, and you can test the whole store without a screen (`python examples/expense_store.py` runs 23 checks).

Then one rule keeps the screen honest: **the database holds the truth**. After every write, read again. Example 03 calls `reload()`, which re-runs its `SELECT` and puts the result in state. Example 07 goes further and reads during render (each query takes well under a millisecond), so each write only needs to make the component render again:

```python
_version, set_version = ft.use_state(0)
expenses = store.month(*ym)                  # read on every render

def save():
    store.add(...)
    set_version(lambda v: v + 1)             # render again -> read again
```

There's no copy in state to keep in step with the database, so the two can't drift apart.

### 1.13 New tools in this module

| Tool                                                                | What it's for                                                       |
| ------------------------------------------------------------------- | ------------------------------------------------------------------- |
| `os.environ["FLET_APP_STORAGE_DATA"]`                               | The app's private data folder (`flet run` and built apps)           |
| `os.replace(tmp, path)`, `f.flush()`, `os.fsync(f.fileno())`        | Save a file all-or-nothing                                          |
| `sqlite3.connect(path)`, `conn.close()`                             | Open (or create) a database file                                    |
| `conn.execute(sql, params)`, `conn.executemany(sql, rows)`          | Run a statement with `?` placeholders                               |
| `.fetchone()`, `.fetchall()`, `cur.lastrowid`, `cur.rowcount`       | Read results; the new id; how many rows changed                     |
| `conn.row_factory = sqlite3.Row`                                    | Rows readable by column name                                        |
| `with conn:`, `conn.commit()`, `conn.rollback()`                    | Transactions                                                        |
| `conn.executescript(sql)`                                           | Several statements at once (commits first): setup, migrations       |
| `PRAGMA user_version`, `PRAGMA foreign_keys = ON`, `PRAGMA table_info(t)` | Schema version; enforce `REFERENCES`; list a table's columns  |
| `sqlite3.IntegrityError`, `sqlite3.OperationalError`                | A constraint refused a write; bad SQL or a missing table            |
| `conn.set_trace_callback(print)`                                    | See every statement that runs (Example 03's SQL log)                |
| `EXPLAIN QUERY PLAN`, `CREATE INDEX`                                | Is it a scan or a search? Make it a search                          |
| `check_same_thread=False` + `threading.Lock`                        | Share one connection between threads safely                         |
| `decimal.Decimal`                                                   | Exact amounts from text                                             |
| `date.isoformat()`, `date.fromisoformat()`                          | Dates to `'YYYY-MM-DD'` text and back                               |
| `csv.writer`                                                        | Export rows for a spreadsheet                                       |
| `itertools.groupby`                                                 | Group sorted rows (expenses by day) for display                     |

---

## 2. The examples

| #   | File                                                                       | Topic                                                                   |
| --- | -------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| —   | [`examples/app_files.py`](examples/app_files.py)                           | `data_dir()`, `read_json()`, `write_json_safely()`                      |
| —   | [`examples/expense_store.py`](examples/expense_store.py)                   | `ExpenseStore`: migrations, every query, `parse_amount`, `format_money` (`python examples/expense_store.py` checks it) |
| 01  | [`examples/01_sqlite_basics.py`](examples/01_sqlite_basics.py)             | A terminal tour: tables, CRUD, commit, injection, transactions, totals, constraints |
| 02  | [`examples/02_json_file.py`](examples/02_json_file.py)                     | A packing list in a JSON file; crashing mid-save, plain vs safe         |
| 03  | [`examples/03_sqlite_crud.py`](examples/03_sqlite_crud.py)                 | Notes in SQLite: add, edit, pin, search, delete with Undo, a live SQL log |
| 04  | [`examples/04_queries_reports.py`](examples/04_queries_reports.py)         | A month of spending, five ways: totals, GROUP BY, top 5, pages          |
| 05  | [`examples/05_migrations.py`](examples/05_migrations.py)                   | Upgrading a database that's full of data; a failed migration            |
| 06  | [`examples/06_speed_and_threads.py`](examples/06_speed_and_threads.py)     | Commit per row vs one transaction; a big job in a thread; an index      |
| 07  | [`examples/07_expense_tracker.py`](examples/07_expense_tracker.py)         | **Expense tracker**: everything together                                |

Examples 01 and 05 are plain scripts (`python examples/01_sqlite_basics.py`); the others are apps (`flet run examples/03_sqlite_crud.py`). Every app keeps its files in `examples/.flet/storage/data/`.

---

### Example 01: SQLite in the terminal

- Run it and read each step's output, next to the code that produced it.
- Step 3: a row is inserted but never committed. After closing and reopening, it's gone.
- Step 7: the f-string query with `' OR '1'='1` matches **every** row. The same text through a `?` matches none.
- Step 8: moving money between two envelopes fails halfway (a `CHECK` refuses a negative balance). Both balances are back where they started: that's a rollback.
- Step 10: two `IntegrityError`s. Which constraint caused each?
- Step 11: why does the total in cents come out exact when the float total doesn't?

---

### Example 02: A JSON file, saved safely

- Add a few items and tick one. The "On disk" card shows the file after every change. Press **Restart**: everything comes back from the file.
- Press **Crash while saving: safe**. The "crash" damaged only `packing.json.tmp`, and the list is intact.
- Press **Crash while saving: plain**. The real file is half written: the app moves it to `packing.json.broken`, warns you, and starts empty. Open the `.broken` file in an editor. Could you rescue the list by hand?
- Read `load()`. Which exceptions does it catch, and why not just `except Exception`?

---

### Example 03: Notes in SQLite

- Add, edit, pin and delete notes. Close the app and run it again: they're all there.
- Watch the **SQL log** (newest first). Every action is one statement inside `BEGIN`/`COMMIT`, followed by the `SELECT` that `reload()` runs.
- Search for `lab`. Find the `LIKE '%lab%'` in the log. The log shows the value filled in so you can read it, but it was sent separately from the SQL.
- Delete a note and press **Undo**: it comes back with the same `#id`. Which function makes that possible, and why does it list `id` explicitly?
- Try to save a note with a blank title. The dialog refuses. If the dialog's check had a bug, what in the table would still refuse it?

---

### Example 04: Reports

- Each card runs one query. Open **Show the SQL** on each and match the SQL to what's drawn.
- Compare **By category** with the SQL. Every category is listed in every month, even one with nothing spent (it shows $0.00). Which part of the query makes that happen?
- Change month with the arrows. Every query takes a fraction of a millisecond: SQLite did the counting, not Python.
- Press **Load more** in the last card and watch `OFFSET` grow. Change month: the list starts again from the first page. (The card is keyed by month.)
- The sample data is generated by `seed_sample()` into `reports_demo.db`, so nothing here touches Example 07's data.

---

### Example 05: Migrations

- Run it and follow the six steps.
- Step 1 is the trap: the edited `CREATE TABLE IF NOT EXISTS` is skipped, and the insert fails.
- Steps 2-4: the same file goes from version 1 to 3, and the four rows survive every step. Step 4 rebuilds the table to change `amount REAL` (dollars) into `amount_cents INTEGER`. Why does it use `ROUND`?
- Step 5: migration 4 adds a column, then fails. The column isn't there afterwards. Why not?

---

### Example 06: Speed lab

- The heart at the top re-renders ten times a second and remembers the **longest freeze**.
- **Card 1:** press both buttons. On a laptop, one transaction is several hundred times faster than a commit per row. On a phone, the difference is bigger still.
- **Card 2:** choose 3M and press **Run here**. The heart stops, and "Longest freeze" jumps to about 2 s. Press Reset, then **Run in a thread**: the same work, a spinner, and no freeze.
- **Card 3:** press **Find it** (`Plan: SCAN big`, tens of milliseconds), **Add an index**, then **Find it** again (`SEARCH ... USING COVERING INDEX`, microseconds). Look at the file size before and after.
- Read `fill_and_report()`. Why does it open its own connection instead of using one made at the top of the file?
- Press **Delete speed.db** when you're done: 3M rows plus an index is over 150 MB.

---

### Example 07: Expense tracker (practical application)

```text
  ┌──────────────────────────────┐        ┌──────────────────────────────┐
  │ December 2026        ‹  ›  ⚙ │        │ ╭──────────────────────────╮ │
  │ ┌──────────────────────────┐ │        │ │ New expense              │ │
  │ │ Spent this month         │ │        │ │ Amount  $ 4.75           │ │
  │ │ $926.00  of $830 budget  │ │        │ │ (Food)(Groceries)(Fun)…  │ │   category chips
  │ │ 🛒 Groceries $254 / $300 │ │        │ │ 📅 Thursday 17 Dec 2026  │ │   opens a DatePicker
  │ │ ██████████████░░░        │ │  tap + │ │ Note  Bowling            │ │
  │ │ 🧾 Bills      $61 / $60  │ │  ───▶  │ │      Cancel  [Save]      │ │
  │ │ ████████████████ (red)   │ │        │ ╰──────────────────────────╯ │
  │ └──────────────────────────┘ │        │                              │
  │ Today                  $4.75 │        │                              │
  │ 🎳 Bowling · Fun       $4.75 │  ◀ swipe left to delete, Undo in a SnackBar
  │ Wed 16 Dec           $146.25 │        │                              │
  │ 📖 Lab manual · Books $81.75 │  ◀ tap to edit                       │
  │                          (+) │        │                              │
  └──────────────────────────────┘        └──────────────────────────────┘
```

- The first run is empty. Press **Add sample data** for three months of spending and some budgets.
- Add an expense with **+**. Try `abc`, `0`, `12.345` and an empty amount: each gets its own message under the field. Pick another category and date, and save. The summary and the day's total update at once.
- Tap an expense to edit it. Change its date to last month: the app switches to that month, so you can see where it went.
- **Swipe** an expense to the left, then press **Undo**.
- ⚙ **Settings:** change the currency (saved in SharedPreferences, so it survives a restart), set a budget (blank means none), **Export CSV** (look in the data folder, open it in a spreadsheet), and **Delete all** (asks first).
- Read `App()`. Find the line that reads the month's expenses and the `refresh()` calls after each write. Why is there no `expenses` state?

---

## 3. Common mistakes

| Symptom                                                         | Cause                                                              | Fix                                                                     |
| --------------------------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| Changes are gone after a restart                                | Never committed                                                    | `with conn:` around every write                                         |
| `sqlite3.OperationalError: near "s": syntax error` when a note has an apostrophe | Values put into the SQL with an f-string           | `?` placeholders. Always                                                |
| A search box can list or delete data it shouldn't               | SQL injection through an f-string                                  | `?` placeholders                                                        |
| `Incorrect number of bindings supplied`                         | `(text)` instead of `(text,)`; or a `?` too many or too few        | A tuple of one needs the comma; count the `?`s                          |
| A new column "doesn't exist" on someone else's computer         | Edited `CREATE TABLE IF NOT EXISTS` instead of adding a migration  | Append a migration; never edit one that has shipped                     |
| Deleting a habit leaves its check-ins behind, or a bad `category_id` is accepted | Foreign keys are off by default                   | `PRAGMA foreign_keys = ON` on **every** connection                      |
| `$12.30` shows as `$12.299999` or totals are off by a cent      | Money stored as `REAL`                                             | Integer cents; `Decimal` to parse                                       |
| "This month" misses the last day, or includes the next month    | `BETWEEN '2026-12-01' AND '2026-12-31'` on date-times, or dates in mixed formats | `>= first day AND < first day of next month`; always `'YYYY-MM-DD'` |
| Text ends up in an `INTEGER` column                             | SQLite is relaxed about types (it converts when it can, keeps the text when it can't) | Validate in Python, add a `CHECK`, or use `STRICT` tables (SQLite 3.37+) |
| Categories with no spending are missing from a report           | `JOIN` instead of `LEFT JOIN`, or the date test in `WHERE`          | `LEFT JOIN ... ON ... AND <date test>`, `COALESCE(SUM(...), 0)`         |
| `ProgrammingError: SQLite objects created in a thread can only be used in that same thread` | A connection used inside `to_thread`  | Open one inside the job, or `check_same_thread=False` plus a lock       |
| Saving 1,000 rows takes a second                                | One commit per row                                                 | One `with conn:` around all of them; `executemany`                      |
| The app freezes during an import or export                      | A big job run directly in a handler                                | `await asyncio.to_thread(job, ...)`                                     |
| A search gets slower as the table grows                         | No index: every query is a full scan                               | `CREATE INDEX` on the column; check with `EXPLAIN QUERY PLAN`           |
| The screen shows a deleted row, or misses a new one             | A copy in state wasn't updated after a write                       | Re-read from the database after every write                             |
| `database is locked`                                            | Another connection is in the middle of a write                     | Keep transactions short; `sqlite3.connect(path, timeout=10)` waits longer |
| The JSON file is empty or half written after a crash            | `open(path, "w")` empties the file before writing                  | Write a `.tmp` file, then `os.replace`                                  |
| The app crashes at start because the saved file is damaged      | No `except` around loading                                         | Catch `ValueError`, move the file aside, tell the user                  |
| Undo brings an item back with a new id (and breaks links to it) | Re-inserted without the old id                                     | Insert the old row **with** its `id`                                    |

---

## 4. Exercise: Habit tracker

**Goal:** tick off your habits each day, with a weekly goal, a streak and a monthly report, all saved in SQLite.

```text
  ┌──────────────────────────────┐        ┌──────────────────────────────┐
  │ Habits                    📊 │        │ ╭──────────────────────────╮ │
  │  ‹    Dec 14 – Dec 20     ›  │        │ │ New habit                │ │
  │          This week           │        │ │ Habit  Read              │ │
  │ ┌──────────────────────────┐ │        │ │ You already have “Read”  │ │   HabitError, under the field
  │ │ Read                 🔥 4│ │        │ │ Goal: 5 days a week      │ │
  │ │ (✓)(✓)(✓)(✓)(18)(19)(20) │ │  tap + │ │ ●━━━━━━━━━━━━━━○──────   │ │
  │ │  M  T  W  T  F  S  S     │ │  ───▶  │ │       Cancel  [Save]     │ │
  │ │ 4 of 5 this week         │ │        │ ╰──────────────────────────╯ │
  │ └──────────────────────────┘ │        │                              │
  │ ┌──────────────────────────┐ │        │                              │
  │ │ Run                  🔥 2│ │        │                              │
  │ │ (✓)(15)(✓)(✓)(18)(19)(20)│ │        │                              │
  │ │ 3 of 3 this week · goal met│        │                              │
  │ └──────────────────────────┘ │        │                              │
  └──────────────────────────────┘        └──────────────────────────────┘
```

Start from [`exercise/habit_tracker.py`](exercise/habit_tracker.py). The file **runs as it is**, with red TODO labels: until A1 is done it says the database isn't ready. The tables:

```text
habits    id, name (UNIQUE, ignoring capitals), created_on, goal (1-7, added by migration 2)
checkins  habit_id, day ('YYYY-MM-DD')   PRIMARY KEY (habit_id, day)
          habit_id REFERENCES habits(id) ON DELETE CASCADE
```

One row in `checkins` means "done that day". The primary key stops a habit being done twice on one day. `ON DELETE CASCADE` means deleting a habit deletes its check-ins, **if** foreign keys are on (the provided `connect()` switches them on).

### Part A: The database, without a screen

| TODO | What                                                                                          |
| ---- | --------------------------------------------------------------------------------------------- |
| A1   | `migrate(conn, migrations)`: run the migrations the file hasn't had, each in one transaction with its version; roll back and re-raise on failure |
| A2   | `add_habit(conn, name, goal)`: trim; `HabitError` for a blank name, a goal outside 1-7, or a duplicate (catch the `IntegrityError`) |
| A3   | `toggle(conn, habit_id, day)`: done ↔ not done; return whether it's done now                  |
| A4   | `week(conn, monday)`: `{habit_id: {days done}}` for that Monday to Sunday, every habit included |
| A5   | `streak(days, today)`: days in a row, counting from today, or from yesterday if today isn't done yet |
| A6   | `month_counts(conn, year, month)`: `[(name, days done)]` for every habit, zeros included (`LEFT JOIN`) |
| A7   | `delete_habit(conn, habit_id)`: return `(name, check-ins removed)`; let `CASCADE` remove them  |

`list_habits()` and `days_for()` are worked examples.

```bash
python exercise/habit_tracker.py --test
```

The test builds a fresh database **in memory** for each check, so it never touches your `habits.db`. A1's checks upgrade a version-1 database that already holds a habit, then feed `migrate()` a broken third migration and make sure nothing of it is kept. All 10 checks must **PASS** before Part B.

Once Part A passes, run the app: the week header and each habit are red TODO labels, but they're reading real data.

### Part B: The app

```bash
flet run exercise/habit_tracker.py
```

| TODO | What                                                                                  | Skills                                                  |
| ---- | ------------------------------------------------------------------------------------- | ------------------------------------------------------- |
| B1   | `habit_dialog`: name field with its error, a 1-7 goal slider, Cancel and Save          | `use_dialog`, controlled fields (Modules 06, 11)        |
| B2   | `save_habit`: call `add_habit`; show `e.message` under the field, or close             | Database errors as form errors (1.4)                    |
| B3   | `habit_row`: the name, the streak, seven day circles, "4 of 5 this week"               | Containers, colour roles (Modules 03, 07)               |
| B4   | `week_header`: ‹ "Dec 14 – Dec 20" › and "This week" / "Last week" / "3 weeks ago"     | Dates                                                    |
| B5   | `month_report`: one bar per habit for this month                                       | `ProgressBar`                                            |

Do them in order: B1 and B2 let you add habits, so B3 has something to draw.

`App` is provided. It reads everything during render, and calls `refresh()` after each write, like Example 07. Tap a habit's name to delete it (with a confirmation).

### What to submit

1. `habit_tracker.py`
2. The output of `python exercise/habit_tracker.py --test` (10/10)
3. Two screenshots: the week with at least two habits, one with its goal met; the month report
4. Short answers:
   - **a.** A2 lets the `UNIQUE` column find duplicates instead of running a `SELECT` first. Give two reasons that's better.
   - **b.** In A6, what goes wrong if the date test is in `WHERE` instead of in the `LEFT JOIN`'s `ON`?
   - **c.** You ship version 3 with a new column `colour`. A user who skipped version 2 installs it. Which migrations run on their phone, in what order, and how does `migrate()` know?
   - **d.** Delete a habit with check-ins, then open `habits.db` in a tool such as DB Browser for SQLite (or with `python -m sqlite3 habits.db` on Python 3.12+). Are its check-ins gone? Which line of the provided code makes that happen?

### Grading checklist

- [ ] `--test` passes 10/10
- [ ] Adding a blank or duplicate habit shows the message under the field and keeps the dialog open
- [ ] Each habit shows seven circles for the week shown: ticked days filled with a ✓, today outlined, future days faded and not tappable
- [ ] Tapping a day ticks and unticks it, and "N of goal" and the streak update at once
- [ ] "goal met" appears when the goal is reached
- [ ] ‹ and › move by a week; › is disabled on this week
- [ ] The month report lists every habit, including ones with 0 days
- [ ] Everything is still there after closing and reopening the app
- [ ] Written answers

**Stretch (optional):**
- **Undo delete:** keep the habit and its check-in days, and put them all back (same id) in one transaction.
- **Rename:** tap the name to edit it, with the same duplicate check (`UPDATE ... WHERE id = ?`).
- **Migration 3:** add a `colour` column with a default, and use it for the habit's circles. Run the app on your existing `habits.db` and check that your data survives.
- **Best streak:** the longest run of days ever, computed in Python from `days_for()`, shown next to the current streak.

---

## 5. Review questions

1. For each, where would you keep it and why: the selected tab; the dark-mode setting; 3,000 recipes; a chat with a friend; a half-typed note.
2. Why shouldn't an app save files next to its own code? Where does `flet run` put them?
3. What can go wrong with `open(path, "w")` followed by `json.dump`? How does writing a temporary file and calling `os.replace` fix it?
4. Write the `CREATE TABLE` for books: title required, pages a positive whole number, ISBN unique, read or not (default not).
5. What is SQL injection? Show an input that breaks an f-string query, and the safe version of the query.
6. What does `with conn:` do when the block succeeds? When it raises? What does it **not** do?
7. Why is one transaction around 1,000 inserts so much faster than 1,000 commits?
8. Why store money as integer cents and dates as `'YYYY-MM-DD'` text?
9. What's the difference between `JOIN` and `LEFT JOIN`? Write a query for "spending per category this month, including categories with none".
10. What do `LIMIT 10 OFFSET 20` return? What's needed for paging to give a stable order?
11. Why doesn't editing `CREATE TABLE IF NOT EXISTS` upgrade existing databases? What does instead?
12. Why must a migration and its new `user_version` be saved in the same transaction?
13. When is it fine to call SQLite straight from a handler, and when should you use `asyncio.to_thread`?
14. What does an index do? How do you check that a query uses one? What does it cost?
15. In Example 07, why is there no `expenses` state? What makes the screen update after a write?

---

## 6. Key terms

| Term                     | Meaning                                                                                       |
| ------------------------ | --------------------------------------------------------------------------------------------- |
| **Persistence**          | Keeping data after the app closes                                                            |
| **Data folder**          | The private folder the operating system gives an app for its files                           |
| **Atomic write**         | A save that either completes or doesn't happen: never half                                    |
| **SQLite**               | A database engine that keeps a whole database in one file, with no server                     |
| **Table / row / column** | A set of records with fixed fields / one record / one field                                   |
| **Schema**               | The tables, columns and constraints of a database                                             |
| **Primary key**          | The column that identifies a row (`id`)                                                       |
| **Foreign key**          | A column holding another table's primary key; `REFERENCES`                                    |
| **Constraint**           | A rule the database enforces: `NOT NULL`, `CHECK`, `UNIQUE`, keys                             |
| **CRUD**                 | Create, read, update, delete: `INSERT`, `SELECT`, `UPDATE`, `DELETE`                          |
| **Placeholder**          | A `?` in SQL, filled with a value sent separately                                             |
| **SQL injection**        | User input changing what a query means, because it was pasted into the SQL                    |
| **Transaction**          | A group of changes saved together or not at all                                               |
| **Commit / rollback**    | Save a transaction's changes / throw them away                                                |
| **Aggregate**            | A function over many rows: `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`                                |
| **Join**                 | Combining rows from two tables that match on a column                                         |
| **Migration**            | A numbered change to the schema, run once per database                                        |
| **`user_version`**       | A number SQLite stores in the file; used to count migrations                                  |
| **Index**                | A sorted copy of a column that finds rows without reading them all                            |
| **Scan / search**        | Reading every row / jumping to matching rows through an index                                 |
| **Cascade**              | Deleting a row also deletes the rows that reference it                                        |
| **Store**                | A class that holds all of an app's SQL and hands out plain objects                            |
| **Source of truth**      | The one place the real data lives; everything else is a copy                                 |

---

## 7. Completion checklist

- [ ] Ran Example 01 and could explain every step's output
- [ ] Crashed Example 02 both ways, and found the `.broken` file
- [ ] Read Example 03's SQL log while adding, searching, deleting and undoing
- [ ] Matched every card in Example 04 to its SQL
- [ ] Followed Example 05's database from version 1 to 3, and saw the failed migration roll back
- [ ] Froze the heart and then didn't in Example 06, and saw `SCAN` become `SEARCH`
- [ ] Used Example 07 for a "month", and found the CSV it exported
- [ ] Exercise submitted

**Next:** [Module 15: Application Architecture](../T15-Application-Architecture/). `expense_store.py` was a first taste: the SQL in one place, plain objects for the screen. Next: organising a whole app that way, so it stays easy to change as it grows.

## References

- [Python: `sqlite3`, DB-API 2.0 interface for SQLite databases](https://docs.python.org/3/library/sqlite3.html)
- [Python: `sqlite3` how-to, using placeholders to bind values](https://docs.python.org/3/library/sqlite3.html#how-to-use-placeholders-to-bind-values-in-sql-queries)
- [Python: `sqlite3` transaction control](https://docs.python.org/3/library/sqlite3.html#transaction-control)
- [Python: `os.replace`](https://docs.python.org/3/library/os.html#os.replace)
- [Python: `decimal`](https://docs.python.org/3/library/decimal.html)
- [Python: `csv`](https://docs.python.org/3/library/csv.html)
- [Python: `asyncio.to_thread`](https://docs.python.org/3/library/asyncio-task.html#asyncio.to_thread)
- [SQLite: About SQLite](https://www.sqlite.org/about.html)
- [SQLite: Appropriate uses for SQLite](https://www.sqlite.org/whentouse.html)
- [SQLite: Datatypes](https://www.sqlite.org/datatype3.html)
- [SQLite: STRICT tables](https://www.sqlite.org/stricttables.html)
- [SQLite: Foreign key support](https://www.sqlite.org/foreignkeys.html)
- [SQLite: `ALTER TABLE` (and making other kinds of schema changes)](https://www.sqlite.org/lang_altertable.html)
- [SQLite: PRAGMA statements (`user_version`, `foreign_keys`, `table_info`)](https://www.sqlite.org/pragma.html)
- [SQLite: Query planning (indexes)](https://www.sqlite.org/queryplanner.html)
- [SQLite: `EXPLAIN QUERY PLAN`](https://www.sqlite.org/eqp.html)
- [SQLite: Date and time functions](https://www.sqlite.org/lang_datefunc.html)
- [OWASP: SQL injection](https://owasp.org/www-community/attacks/SQL_Injection)
- [Flet: Environment variables (`FLET_APP_STORAGE_DATA`)](https://docs.flet.dev/reference/environment-variables/)
- [Flet: `StoragePaths` (and how it relates to `FLET_APP_STORAGE_*`)](https://docs.flet.dev/services/storagepaths/)
- [Flet: `SharedPreferences`](https://docs.flet.dev/services/sharedpreferences/)
- [Flet: `Dismissible`](https://docs.flet.dev/controls/dismissible/)
- [DB Browser for SQLite](https://sqlitebrowser.org/)
