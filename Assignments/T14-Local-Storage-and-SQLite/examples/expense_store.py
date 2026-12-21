"""
expense_store.py - All of the Expense Tracker's SQL in One Place
=================================================================
Examples 04 and 07 import this file. The UI never writes SQL itself: it
calls methods like store.add(...) and store.month(2026, 12), and gets
plain Python objects back (Expense, Category). Keeping the SQL in one
class means:

  * you can test it without a UI:   python examples/expense_store.py
  * the UI code reads like the app, not like a database
  * changing a table means changing one file

THE RULES THIS FILE FOLLOWS (they're the module's rules too):

  * Every value goes in through a ? placeholder, never an f-string.
  * Every write happens inside "with self.conn:", which commits on
    success and rolls back on an exception.
  * Money is stored as whole cents (INTEGER). Dates are 'YYYY-MM-DD'
    text, which sorts and compares correctly as text.
  * The tables are created and upgraded by numbered MIGRATIONS. The
    database remembers how many have run in PRAGMA user_version.
  * One connection, shared, guarded by a lock. check_same_thread=False
    lets a background thread (asyncio.to_thread) use it, and the lock
    makes sure only one thread uses it at a time.

Run the self-test:
    python examples/expense_store.py
"""

from __future__ import annotations

import csv
import random
import sqlite3
import threading
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

# ----------------------------------------------------------------------
# Migrations: append to the list, never edit one that has shipped.
# ----------------------------------------------------------------------
MIGRATIONS = [
    # 1: the first version of the app
    """
    CREATE TABLE categories (
        id    INTEGER PRIMARY KEY,
        name  TEXT NOT NULL UNIQUE COLLATE NOCASE,
        icon  TEXT NOT NULL DEFAULT 'LABEL'
    );
    CREATE TABLE expenses (
        id           INTEGER PRIMARY KEY,
        amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
        category_id  INTEGER NOT NULL REFERENCES categories(id),
        spent_on     TEXT NOT NULL,
        note         TEXT NOT NULL DEFAULT ''
    );
    CREATE INDEX idx_expenses_spent_on ON expenses(spent_on);
    INSERT INTO categories (name, icon) VALUES
        ('Food', 'RESTAURANT'), ('Groceries', 'SHOPPING_CART'),
        ('Transport', 'DIRECTIONS_BUS'), ('Fun', 'CELEBRATION'),
        ('Bills', 'RECEIPT_LONG'), ('Books', 'MENU_BOOK'), ('Other', 'MORE_HORIZ');
    """,
    # 2: budgets were added in an update
    """
    ALTER TABLE categories ADD COLUMN budget_cents INTEGER NOT NULL DEFAULT 0;
    """,
]


def migrate(conn: sqlite3.Connection) -> int:
    """Run every migration the database hasn't seen yet. Returns the version."""
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    for number, sql in enumerate(MIGRATIONS, start=1):
        if number <= version:
            continue
        try:
            # One script = one transaction: the tables AND the new version
            # number are saved together, or not at all.
            conn.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {number};\nCOMMIT;")
        except sqlite3.Error:
            conn.rollback()
            raise
        version = number
    return version


# ----------------------------------------------------------------------
# Plain Python objects the UI works with
# ----------------------------------------------------------------------
@dataclass(frozen=True)
class Category:
    id: int
    name: str
    icon: str            # an ft.Icons name, e.g. "RESTAURANT"
    budget_cents: int


@dataclass(frozen=True)
class Expense:
    id: int
    amount_cents: int
    category_id: int
    category: str
    icon: str
    spent_on: date
    note: str


def parse_amount(text: str) -> int:
    """'12.5' -> 1250 cents. Raises ValueError with a message for the user."""
    cleaned = text.strip().replace(",", "").lstrip("$€£")
    if not cleaned:
        raise ValueError("Enter an amount")
    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        raise ValueError("Use a number like 12.50") from None
    if not value.is_finite() or value <= 0:
        raise ValueError("The amount must be more than 0")
    if value != value.quantize(Decimal("0.01")):
        raise ValueError("At most 2 digits after the point")
    if value >= 1_000_000:
        raise ValueError("That's a lot. Under 1,000,000 please")
    return int(value * 100)


def format_money(cents: int, symbol: str = "$") -> str:
    """1250 -> '$12.50'. Integer maths only, so no 0.1 + 0.2 surprises."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{symbol}{cents // 100:,}.{cents % 100:02d}"


def month_range(year: int, month: int) -> tuple[str, str]:
    """('2026-12-01', '2027-01-01'): use as  spent_on >= ? AND spent_on < ?"""
    first = date(year, month, 1)
    after = date(year + month // 12, month % 12 + 1, 1)
    return first.isoformat(), after.isoformat()


SELECT_EXPENSES = """
    SELECT e.id, e.amount_cents, e.category_id, c.name AS category, c.icon,
           e.spent_on, e.note
    FROM expenses AS e JOIN categories AS c ON c.id = e.category_id
"""


def _expense(row: sqlite3.Row) -> Expense:
    return Expense(row["id"], row["amount_cents"], row["category_id"], row["category"],
                   row["icon"], date.fromisoformat(row["spent_on"]), row["note"])


def _category(row: sqlite3.Row) -> Category:
    return Category(row["id"], row["name"], row["icon"], row["budget_cents"])


# ----------------------------------------------------------------------
# The store
# ----------------------------------------------------------------------
class ExpenseStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.lock = threading.RLock()
        with self.lock:
            self.version = migrate(self.conn)

    def close(self):
        with self.lock:
            self.conn.close()

    # --- categories ----------------------------------------------------
    def categories(self) -> list[Category]:
        with self.lock:
            rows = self.conn.execute("SELECT * FROM categories ORDER BY id").fetchall()
        return [_category(r) for r in rows]

    def set_budget(self, category_id: int, cents: int):
        if cents < 0:
            raise ValueError("A budget can't be negative")
        with self.lock, self.conn:
            self.conn.execute("UPDATE categories SET budget_cents = ? WHERE id = ?", (cents, category_id))

    # --- one expense ---------------------------------------------------
    def add(self, amount_cents: int, category_id: int, spent_on: date, note: str = "") -> int:
        with self.lock, self.conn:
            cur = self.conn.execute(
                "INSERT INTO expenses (amount_cents, category_id, spent_on, note) VALUES (?, ?, ?, ?)",
                (amount_cents, category_id, spent_on.isoformat(), note.strip()),
            )
        return cur.lastrowid

    def get(self, expense_id: int) -> Expense | None:
        with self.lock:
            row = self.conn.execute(SELECT_EXPENSES + " WHERE e.id = ?", (expense_id,)).fetchone()
        return _expense(row) if row else None

    def update(self, expense_id: int, amount_cents: int, category_id: int, spent_on: date, note: str = ""):
        with self.lock, self.conn:
            cur = self.conn.execute(
                "UPDATE expenses SET amount_cents = ?, category_id = ?, spent_on = ?, note = ? WHERE id = ?",
                (amount_cents, category_id, spent_on.isoformat(), note.strip(), expense_id),
            )
        if cur.rowcount == 0:
            raise KeyError(f"No expense {expense_id}")

    def delete(self, expense_id: int) -> Expense:
        """Delete and return the expense, so the UI can offer Undo."""
        with self.lock, self.conn:
            gone = self.get(expense_id)
            if gone is None:
                raise KeyError(f"No expense {expense_id}")
            self.conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        return gone

    def restore(self, expense: Expense):
        """Undo a delete: put the row back with the SAME id."""
        with self.lock, self.conn:
            self.conn.execute(
                "INSERT INTO expenses (id, amount_cents, category_id, spent_on, note) VALUES (?, ?, ?, ?, ?)",
                (expense.id, expense.amount_cents, expense.category_id, expense.spent_on.isoformat(), expense.note),
            )

    # --- a month -------------------------------------------------------
    def month(self, year: int, month: int, query: str = "") -> list[Expense]:
        """A month's expenses, newest first. query matches the note or category."""
        start, after = month_range(year, month)
        sql = SELECT_EXPENSES + " WHERE e.spent_on >= ? AND e.spent_on < ?"
        params: list = [start, after]
        if query.strip():
            sql += " AND (e.note LIKE ? OR c.name LIKE ?)"
            params += [f"%{query.strip()}%"] * 2
        sql += " ORDER BY e.spent_on DESC, e.id DESC"
        with self.lock:
            rows = self.conn.execute(sql, params).fetchall()
        return [_expense(r) for r in rows]

    def month_total(self, year: int, month: int) -> int:
        start, after = month_range(year, month)
        with self.lock:
            row = self.conn.execute(
                "SELECT COALESCE(SUM(amount_cents), 0) FROM expenses WHERE spent_on >= ? AND spent_on < ?",
                (start, after),
            ).fetchone()
        return row[0]

    def month_totals(self, year: int, month: int) -> list[tuple[Category, int]]:
        """Every category with what was spent in the month (0 included), biggest first."""
        start, after = month_range(year, month)
        with self.lock:
            rows = self.conn.execute(
                """
                SELECT c.*, COALESCE(SUM(e.amount_cents), 0) AS spent
                FROM categories AS c
                LEFT JOIN expenses AS e
                       ON e.category_id = c.id AND e.spent_on >= ? AND e.spent_on < ?
                GROUP BY c.id
                ORDER BY spent DESC, c.id
                """,
                (start, after),
            ).fetchall()
        return [(_category(r), r["spent"]) for r in rows]

    def months(self) -> list[tuple[int, int]]:
        """(year, month) pairs that have expenses, newest first."""
        with self.lock:
            rows = self.conn.execute(
                "SELECT DISTINCT substr(spent_on, 1, 7) AS ym FROM expenses ORDER BY ym DESC"
            ).fetchall()
        return [(int(r["ym"][:4]), int(r["ym"][5:])) for r in rows]

    def count(self) -> int:
        with self.lock:
            return self.conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]

    # --- many at once --------------------------------------------------
    def import_many(self, rows: list[tuple[int, int, date, str]]) -> int:
        """(amount_cents, category_id, spent_on, note) rows, in ONE transaction."""
        with self.lock, self.conn:
            self.conn.executemany(
                "INSERT INTO expenses (amount_cents, category_id, spent_on, note) VALUES (?, ?, ?, ?)",
                [(a, c, d.isoformat(), n) for a, c, d, n in rows],
            )
        return len(rows)

    def seed_sample(self, months: int = 3, today: date | None = None, seed: int = 14) -> int:
        """Fill the last few months with believable student spending."""
        rng = random.Random(seed)
        today = today or date.today()
        ids = {c.name: c.id for c in self.categories()}
        kinds = [  # (category, weight, low $, high $, notes)
            ("Food", 6, 4, 18, ["Lunch", "Coffee", "Pizza", "Tacos", "Smoothie", "Ramen"]),
            ("Groceries", 3, 12, 70, ["Market", "Milk and bread", "Weekly shop"]),
            ("Transport", 3, 2, 30, ["Bus pass top-up", "Gas", "Ride home"]),
            ("Fun", 2, 8, 45, ["Movie", "Concert", "Bowling", "Game"]),
            ("Books", 1, 10, 90, ["Textbook", "Lab manual", "Novel"]),
            ("Other", 1, 3, 25, ["Haircut", "Gift", "Printer ink"]),
        ]
        weights = [k[1] for k in kinds]
        rows = []
        day = date(today.year, today.month, 1)
        for _ in range(months - 1):
            day = (day - timedelta(days=1)).replace(day=1)
        while day <= today:
            if day.day == 1:
                rows.append((rng.choice([4500, 5200, 6100]), ids["Bills"], day, "Phone and internet"))
            for _ in range(rng.choice([0, 1, 1, 2, 2, 3])):
                name, _w, low, high, notes = rng.choices(kinds, weights)[0]
                cents = rng.randint(low * 100, high * 100) // 25 * 25 or 25
                rows.append((cents, ids[name], day, rng.choice(notes)))
            day += timedelta(days=1)
        with self.lock, self.conn:
            for name, budget in [("Food", 250), ("Groceries", 300), ("Transport", 100), ("Fun", 120), ("Bills", 60)]:
                self.conn.execute("UPDATE categories SET budget_cents = ? WHERE id = ?", (budget * 100, ids[name]))
        return self.import_many(rows)

    def export_csv(self, path: str | Path) -> int:
        """Write every expense to a CSV file. Slow for big tables: call it with asyncio.to_thread."""
        with self.lock:
            rows = self.conn.execute(SELECT_EXPENSES + " ORDER BY e.spent_on, e.id").fetchall()
        with open(path, "w", newline="", encoding="utf-8") as f:
            out = csv.writer(f)
            out.writerow(["date", "category", "amount", "note"])
            for r in rows:
                out.writerow([r["spent_on"], r["category"], f"{r['amount_cents'] / 100:.2f}", r["note"]])
        return len(rows)

    def delete_all(self) -> int:
        with self.lock, self.conn:
            return self.conn.execute("DELETE FROM expenses").rowcount


# ----------------------------------------------------------------------
# Self-test:  python examples/expense_store.py
# ----------------------------------------------------------------------
def _self_test():
    import tempfile

    results = []

    def check(name, condition):
        print(("PASS " if condition else "FAIL ") + name)
        results.append(bool(condition))

    check("parse_amount('12.5') == 1250", parse_amount("12.5") == 1250)
    check("parse_amount('$1,234.05') == 123405", parse_amount("$1,234.05") == 123405)
    bad = 0
    for text in ["", "abc", "0", "-3", "1.234", "nan"]:
        try:
            parse_amount(text)
        except ValueError:
            bad += 1
    check("parse_amount rejects blank, words, 0, negatives, 3 decimals, nan", bad == 6)
    check("format_money(123405) == '$1,234.05'", format_money(123405) == "$1,234.05")
    check("month_range(2026, 12) crosses the year", month_range(2026, 12) == ("2026-12-01", "2027-01-01"))

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "test.db"
        store = ExpenseStore(path)
        check("new database is migrated to the latest version", store.version == len(MIGRATIONS))
        cats = {c.name: c.id for c in store.categories()}
        check("7 categories are seeded", len(cats) == 7)

        lunch = store.add(1250, cats["Food"], date(2026, 12, 3), " Lunch ")
        store.add(4000, cats["Books"], date(2026, 12, 5), "Lab manual")
        store.add(900, cats["Food"], date(2026, 11, 30), "Coffee")
        december = store.month(2026, 12)
        check("month() returns only that month, newest first",
              [e.note for e in december] == ["Lab manual", "Lunch"])
        check("notes are trimmed", store.get(lunch).note == "Lunch")
        check("search matches category names", [e.note for e in store.month(2026, 12, "food")] == ["Lunch"])
        check("month_total", store.month_total(2026, 12) == 5250)
        totals = store.month_totals(2026, 12)
        check("month_totals includes zero categories", len(totals) == 7 and totals[0][1] == 4000 and totals[-1][1] == 0)
        check("months()", store.months() == [(2026, 12), (2026, 11)])

        store.update(lunch, 1500, cats["Food"], date(2026, 12, 3), "Big lunch")
        check("update", store.get(lunch).amount_cents == 1500)
        gone = store.delete(lunch)
        check("delete removes the row", store.get(lunch) is None)
        store.restore(gone)
        check("restore brings it back with the same id", store.get(lunch) == gone)

        try:
            store.add(0, cats["Food"], date(2026, 12, 1))
            check("CHECK rejects 0 cents", False)
        except sqlite3.IntegrityError:
            check("CHECK rejects 0 cents", True)
        try:
            store.add(100, 999, date(2026, 12, 1))
            check("FOREIGN KEY rejects an unknown category", False)
        except sqlite3.IntegrityError:
            check("FOREIGN KEY rejects an unknown category", True)

        store.set_budget(cats["Food"], 25000)
        check("set_budget", {c.name: c.budget_cents for c in store.categories()}["Food"] == 25000)
        store.close()

        store = ExpenseStore(path)  # reopen: migrations must not run twice
        check("reopening keeps data and version", store.count() == 3 and store.version == len(MIGRATIONS))
        added = store.seed_sample(months=2, today=date(2026, 12, 17))
        check("seed_sample adds rows", added > 20 and store.count() == 3 + added)
        out = Path(folder) / "out.csv"
        check("export_csv writes every row", store.export_csv(out) == store.count()
              and len(out.read_text().splitlines()) == store.count() + 1)
        check("delete_all", store.delete_all() == 3 + added and store.count() == 0)
        store.close()

    print(f"\n{sum(results)}/{len(results)} passed")


if __name__ == "__main__":
    _self_test()
