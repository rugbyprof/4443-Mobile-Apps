"""
Exercise 14 - Habit Tracker  (Module 19: the app you'll ship)
=============================================================
This is the course's finished Module 14 habit tracker. If you finished
your own, you may use it instead: copy it over this file (keep the name
main.py: flet build starts main.py).

Module 19, Part B3: wire in release.py (look for the two "TODO B3" lines).
The PART A and PART B below are Module 14's, and they're done. The
self-test still works:   python exercise/habits/src/main.py --test

Tick off your habits each day: read, run, practise guitar, drink water.
Each habit has a weekly goal ("5 days a week"), a streak, and a monthly
report. Everything is saved in a SQLite file, habits.db, so it's all
still there tomorrow.

The tables (MIGRATIONS below):

    habits    id, name (unique, ignoring case), created_on, goal (1-7)
    checkins  habit_id, day ('YYYY-MM-DD')      one row = "done that day"
              PRIMARY KEY (habit_id, day): a habit can't be done twice in a day
              ON DELETE CASCADE: deleting a habit deletes its check-ins

    PART A - the database (no screen)
        Finish A1-A7. Then check them:
            python exercise/habit_tracker.py --test
        All 10 checks must PASS before you start Part B. The test uses a
        database in memory, so it never touches your habits.db.

    PART B - the app
        Finish B1-B5, then run it:
            flet run exercise/habit_tracker.py

Read the whole file first. Habit, HabitError, MIGRATIONS, connect(),
list_habits() and days_for() (worked examples), the self-test, App and
main are provided.

THE RULES (the same as the examples):
    * ? placeholders for every value, never f-strings
    * every write inside "with conn:"
    * dates go in and out as 'YYYY-MM-DD' text: day.isoformat() and
      date.fromisoformat(text)
"""

import calendar
import os
import sqlite3
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import flet as ft

# `flet run` tells the app where its data folder is. `python ...` doesn't,
# so fall back to the same place next to this file.
DATA_DIR = Path(os.environ.get("FLET_APP_STORAGE_DATA") or Path(__file__).resolve().parent / ".flet/storage/data")
DB_PATH = DATA_DIR / "habits.db"


@dataclass(frozen=True)
class Habit:
    id: int
    name: str
    goal: int           # days per week, 1-7


class HabitError(Exception):
    """The one exception the app shows to the user: e.message is for people."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


MIGRATIONS = [
    # 1
    """
    CREATE TABLE habits (
        id         INTEGER PRIMARY KEY,
        name       TEXT NOT NULL UNIQUE COLLATE NOCASE,
        created_on TEXT NOT NULL
    );
    CREATE TABLE checkins (
        habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
        day      TEXT NOT NULL,
        PRIMARY KEY (habit_id, day)
    );
    """,
    # 2 - weekly goals arrived in version 2 of the app
    """
    ALTER TABLE habits ADD COLUMN goal INTEGER NOT NULL DEFAULT 7 CHECK (goal BETWEEN 1 AND 7);
    """,
]


def connect(path) -> sqlite3.Connection:
    """Open the database, switch on foreign keys (needed for ON DELETE
    CASCADE), and bring the tables up to date."""
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    migrate(conn)
    return conn


# ---- worked examples (provided) --------------------------------------------
def list_habits(conn: sqlite3.Connection) -> list:
    """Every habit, A to Z."""
    rows = conn.execute("SELECT id, name, goal FROM habits ORDER BY name").fetchall()
    return [Habit(r["id"], r["name"], r["goal"]) for r in rows]


def days_for(conn: sqlite3.Connection, habit_id: int) -> set:
    """Every day this habit was done, as a set of date objects."""
    rows = conn.execute("SELECT day FROM checkins WHERE habit_id = ?", (habit_id,)).fetchall()
    return {date.fromisoformat(r["day"]) for r in rows}


# ===========================================================================
# PART A - the database
# ===========================================================================


# ---- A1 -------------------------------------------------------------------
def migrate(conn: sqlite3.Connection, migrations=MIGRATIONS) -> int:
    """Run the migrations this database hasn't had yet; return the new version.

    The database's version is  PRAGMA user_version  (0 for a new file).
    Migration number n is migrations[n - 1]. For each one with a number
    greater than the version, run it AND set the version in ONE transaction:

        conn.executescript(f"BEGIN;\\n{sql}\\nPRAGMA user_version = {n};\\nCOMMIT;")

    If that raises sqlite3.Error: conn.rollback(), then raise the error
    again (a bare `raise`), so nothing from the failed migration is kept.
    Running migrate() on an up-to-date database does nothing."""
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    for number, sql in enumerate(migrations, start=1):
        if number <= version:
            continue
        try:
            conn.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {number};\nCOMMIT;")
        except sqlite3.Error:
            conn.rollback()
            raise
        version = number
    return version


# ---- A2 -------------------------------------------------------------------
def add_habit(conn: sqlite3.Connection, name: str, goal: int = 7) -> int:
    """Add a habit (created today) and return its new id.

    Trim the name first. Raise HabitError (and add nothing) when:
        the name is blank                   "Give the habit a name"
        goal isn't 1-7                      "The goal is 1 to 7 days a week"
        the name exists (any capitals)      f"You already have “{name}”"
    For the last one, let the UNIQUE column do the checking: catch
    sqlite3.IntegrityError and raise HabitError instead."""
    name = name.strip()
    if not name:
        raise HabitError("Give the habit a name")
    if not 1 <= goal <= 7:
        raise HabitError("The goal is 1 to 7 days a week")
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO habits (name, goal, created_on) VALUES (?, ?, ?)",
                (name, goal, date.today().isoformat()),
            )
    except sqlite3.IntegrityError:
        raise HabitError(f"You already have “{name}”") from None
    return cur.lastrowid


# ---- A3 -------------------------------------------------------------------
def toggle(conn: sqlite3.Connection, habit_id: int, day: date) -> bool:
    """Flip one day: if the habit was done that day, remove the check-in
    and return False; otherwise add one and return True.
    Hint: DELETE first; cursor.rowcount says whether a row was there."""
    with conn:
        cur = conn.execute("DELETE FROM checkins WHERE habit_id = ? AND day = ?", (habit_id, day.isoformat()))
        if cur.rowcount:
            return False
        conn.execute("INSERT INTO checkins (habit_id, day) VALUES (?, ?)", (habit_id, day.isoformat()))
    return True


# ---- A4 -------------------------------------------------------------------
def week(conn: sqlite3.Connection, monday: date) -> dict:
    """{habit_id: set of the days it was done} for the 7 days from monday to
    the Sunday after it. EVERY habit gets a key, even with no days (an
    empty set). One query for the check-ins, please, not one per day."""
    sunday = monday + timedelta(days=6)
    result = {h.id: set() for h in list_habits(conn)}
    rows = conn.execute(
        "SELECT habit_id, day FROM checkins WHERE day BETWEEN ? AND ?",
        (monday.isoformat(), sunday.isoformat()),
    ).fetchall()
    for r in rows:
        result[r["habit_id"]].add(date.fromisoformat(r["day"]))
    return result


# ---- A5 -------------------------------------------------------------------
def streak(days: set, today: date) -> int:
    """How many days in a row, ending today, the habit was done.
    If today isn't done YET, count back from yesterday instead (the day
    isn't over, so the streak isn't broken). A missing day ends the count.
        done today, yesterday, the day before       3
        done yesterday and the day before           2   (today not done yet)
        done today and 2 days ago                   1   (yesterday missing)
        nothing today or yesterday                  0"""
    day = today if today in days else today - timedelta(days=1)
    count = 0
    while day in days:
        count += 1
        day -= timedelta(days=1)
    return count


# ---- A6 -------------------------------------------------------------------
def month_counts(conn: sqlite3.Connection, year: int, month: int) -> list:
    """[(habit name, days done in that month), ...] for EVERY habit, most
    days first, then by name. A habit with no days that month shows 0, so
    you need a LEFT JOIN, with the date test in the ON part (in WHERE it
    would throw the zero rows away again)."""
    first = date(year, month, 1)
    after = date(year + month // 12, month % 12 + 1, 1)
    rows = conn.execute(
        """
        SELECT h.name, COUNT(c.day) AS n
        FROM habits AS h
        LEFT JOIN checkins AS c
               ON c.habit_id = h.id AND c.day >= ? AND c.day < ?
        GROUP BY h.id
        ORDER BY n DESC, h.name
        """,
        (first.isoformat(), after.isoformat()),
    ).fetchall()
    return [(r["name"], r["n"]) for r in rows]


# ---- A7 -------------------------------------------------------------------
def delete_habit(conn: sqlite3.Connection, habit_id: int) -> tuple:
    """Delete a habit; return (its name, how many check-ins went with it).
    Count the check-ins BEFORE deleting. Delete only from habits: ON DELETE
    CASCADE removes its check-ins. Unknown id: raise HabitError("No such habit")."""
    with conn:
        row = conn.execute("SELECT name FROM habits WHERE id = ?", (habit_id,)).fetchone()
        if row is None:
            raise HabitError("No such habit")
        count = conn.execute("SELECT COUNT(*) FROM checkins WHERE habit_id = ?", (habit_id,)).fetchone()[0]
        conn.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
    return row["name"], count


# ===========================================================================
# Self-test:  python exercise/habit_tracker.py --test
# ===========================================================================

TODAY = date(2026, 12, 17)          # a Thursday
MONDAY = date(2026, 12, 14)


_OPEN = []      # every test connection, closed at the end


def _memory() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    _OPEN.append(conn)
    return conn


def _db() -> sqlite3.Connection:
    """A fresh in-memory database with every table (no migrate() needed)."""
    conn = _memory()
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    for sql in MIGRATIONS:
        conn.executescript(sql)
    return conn


def _habit(conn, name, goal=7):
    with conn:
        return conn.execute("INSERT INTO habits (name, goal, created_on) VALUES (?, ?, ?)",
                            (name, goal, "2026-12-01")).lastrowid


def _done(conn, habit_id, *days):
    with conn:
        conn.executemany("INSERT INTO checkins (habit_id, day) VALUES (?, ?)", [(habit_id, d.isoformat()) for d in days])


def _test():
    results = []

    def check(name, test):
        try:
            outcome = test()
            ok, why = (outcome, "") if not isinstance(outcome, tuple) else outcome
        except Exception as error:                       # a crash is a FAIL, with the reason
            ok, why = False, f"{type(error).__name__}: {error}"
        results.append(bool(ok))
        print(("PASS  " if ok else "FAIL  ") + name + (f"  ({why})" if why and not ok else ""))

    def columns(conn, table):
        return [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]

    # A1
    def a1a():
        conn = _memory()
        version = migrate(conn)
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        again = migrate(conn)
        stored = conn.execute("PRAGMA user_version").fetchone()[0]
        return (version == again == stored == 2 and {"habits", "checkins"} <= tables
                and "goal" in columns(conn, "habits")), f"version {version}, tables {sorted(tables)}"
    check("A1 migrate(): a new database gets both tables and version 2; twice is fine", a1a)

    def a1b():
        conn = _memory()
        conn.executescript(MIGRATIONS[0] + "PRAGMA user_version = 1;")
        conn.execute("INSERT INTO habits (name, created_on) VALUES ('Read', '2026-12-01')")
        conn.commit()
        if migrate(conn) != 2:
            return False, "a version-1 database should end at version 2"
        goal = conn.execute("SELECT goal FROM habits WHERE name = 'Read'").fetchone()
        if goal is None or goal[0] != 7:
            return False, "the old habit should still be there, with goal 7"
        broken = [*MIGRATIONS, "ALTER TABLE habits ADD COLUMN colour TEXT; INSERT INTO nowhere VALUES (1);"]
        try:
            migrate(conn, broken)
            return False, "a failing migration should raise"
        except sqlite3.Error:
            pass
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        return (version == 2 and "colour" not in columns(conn, "habits"),
                "the failed migration 3 should be rolled back completely")
    check("A1 migrate(): upgrades a version-1 file, keeps data, rolls back a failure", a1b)

    # A2
    def a2a():
        conn = _db()
        new_id = add_habit(conn, "  Read  ", 5)
        row = conn.execute("SELECT id, name, goal FROM habits").fetchone()
        return row is not None and tuple(row) == (new_id, "Read", 5), f"saved {tuple(row) if row else None}"
    check("A2 add_habit(): saves a trimmed name and the goal, returns the id", a2a)

    def a2b():
        conn = _db()
        add_habit(conn, "Read")
        problems = []
        for name, goal in [("   ", 7), ("READ", 7), ("Run", 0), ("Run", 8)]:
            try:
                add_habit(conn, name, goal)
                problems.append(f"{name!r} goal {goal} was accepted")
            except HabitError:
                pass
        count = conn.execute("SELECT COUNT(*) FROM habits").fetchone()[0]
        return not problems and count == 1, "; ".join(problems) or f"{count} habits saved"
    check("A2 add_habit(): HabitError for blank, duplicate (any case), bad goal", a2b)

    # A3
    def a3():
        conn = _db()
        h = _habit(conn, "Run")
        got = [toggle(conn, h, TODAY), toggle(conn, h, TODAY), toggle(conn, h, MONDAY)]
        days = days_for(conn, h)
        return got == [True, False, True] and days == {MONDAY}, f"returned {got}, saved {days}"
    check("A3 toggle(): adds, removes, adds; returns whether it's now done", a3)

    # A4
    def a4():
        conn = _db()
        a, b = _habit(conn, "A"), _habit(conn, "B")
        _done(conn, a, MONDAY, MONDAY + timedelta(days=2), MONDAY + timedelta(days=7))
        _done(conn, b, MONDAY - timedelta(days=1))
        got = week(conn, MONDAY)
        want = {a: {MONDAY, MONDAY + timedelta(days=2)}, b: set()}
        return got == want, f"got {got}"
    check("A4 week(): only that Monday-Sunday, every habit included", a4)

    # A5
    def a5a():
        d = [TODAY - timedelta(days=n) for n in range(4)]
        got = [streak({d[0], d[1], d[2]}, TODAY), streak({d[1], d[2]}, TODAY), streak(set(), TODAY)]
        return got == [3, 2, 0], f"got {got}, want [3, 2, 0]"
    check("A5 streak(): counts back from today, or from yesterday", a5a)

    def a5b():
        d = [TODAY - timedelta(days=n) for n in range(5)]
        got = [streak({d[0], d[2], d[3]}, TODAY), streak({d[2], d[3], d[4]}, TODAY),
               streak({TODAY + timedelta(days=1), d[0]}, TODAY)]
        return got == [1, 0, 1], f"got {got}, want [1, 0, 1]"
    check("A5 streak(): a missing day breaks it", a5b)

    # A6
    def a6():
        conn = _db()
        read, run, code = _habit(conn, "Read"), _habit(conn, "Run"), _habit(conn, "Code")
        _done(conn, read, date(2026, 12, 1), date(2026, 12, 2), date(2026, 12, 31), date(2026, 11, 30))
        _done(conn, code, date(2026, 12, 5), date(2026, 12, 6), date(2026, 12, 7))
        _done(conn, run, date(2027, 1, 1))
        got = month_counts(conn, 2026, 12)
        return got == [("Code", 3), ("Read", 3), ("Run", 0)], f"got {got}"
    check("A6 month_counts(): every habit, zeros included, most first", a6)

    # A7
    def a7():
        conn = _db()
        read, run = _habit(conn, "Read"), _habit(conn, "Run")
        _done(conn, read, MONDAY, TODAY, TODAY - timedelta(days=1))
        _done(conn, run, TODAY)
        got = delete_habit(conn, read)
        left = conn.execute("SELECT COUNT(*) FROM checkins").fetchone()[0]
        try:
            delete_habit(conn, 999)
            return False, "an unknown id should raise HabitError"
        except HabitError:
            pass
        return got == ("Read", 3) and left == 1 and len(list_habits(conn)) == 1, f"returned {got}, {left} check-ins left"
    check("A7 delete_habit(): name and count back, check-ins cascade away", a7)

    for conn in _OPEN:
        conn.close()
    print(f"\n{sum(results)}/{len(results)} checks passed")


# ===========================================================================
# PART B - the app
# ===========================================================================


# ---- B1 -------------------------------------------------------------------
def habit_dialog(name: str, goal: int, error: str, on_name, on_goal, on_save, on_cancel) -> ft.AlertDialog:
    """The "New habit" dialog: an ft.AlertDialog with
        title    "New habit"
        content  a Column (tight=True, width=320) of
                   ft.TextField(label="Habit", value=name, autofocus=True,
                                error=error or None, on_change -> on_name(text),
                                on_submit -> on_save())
                   ft.Text(f"Goal: {goal} day(s) a week")   ("1 day", "7 days")
                   ft.Slider(min=1, max=7, divisions=6, value=goal,
                             on_change -> on_goal(int(e.control.value)))
        actions  TextButton "Cancel" -> on_cancel(), FilledButton "Save" -> on_save()
        on_dismiss -> on_cancel()"""
    return ft.AlertDialog(
        title=ft.Text("New habit"),
        content=ft.Column(tight=True, width=320, controls=[
            ft.TextField(label="Habit", value=name, autofocus=True, error=error or None,
                         on_change=lambda e: on_name(e.control.value), on_submit=lambda e: on_save()),
            ft.Text(f"Goal: {goal} day{'s' if goal != 1 else ''} a week"),
            ft.Slider(min=1, max=7, divisions=6, value=goal, label="{value}",
                      on_change=lambda e: on_goal(int(e.control.value))),
        ]),
        actions=[ft.TextButton("Cancel", on_click=lambda e: on_cancel()),
                 ft.FilledButton("Save", on_click=lambda e: on_save())],
        on_dismiss=lambda e: on_cancel(),
    )


# ---- B2 -------------------------------------------------------------------
def save_habit(conn, name: str, goal: int, set_error, on_saved):
    """The dialog's Save: add_habit(conn, name, goal). If it raises
    HabitError, show e.message under the field (set_error) and stay open.
    Otherwise call on_saved(the trimmed name)."""
    try:
        add_habit(conn, name, goal)
    except HabitError as e:
        set_error(e.message)
        return
    on_saved(name.strip())


# ---- B3 -------------------------------------------------------------------
def habit_row(habit: Habit, done_days: set, week_days: list, today: date, streak_days: int,
              on_toggle, on_open) -> ft.Control:
    """One habit, as an ft.Card holding (padding 12) a Column of:

    1. a Row: the name (TITLE_MEDIUM) in a Container with expand=True and
       on_click -> on_open(habit); then, when streak_days > 0, an
       ft.Icon(LOCAL_FIRE_DEPARTMENT, color=TERTIARY) and the number
    2. a Row (alignment SPACE_BETWEEN) with one small Column per day in
       week_days: a 36 x 36 circle (border_radius=18, alignment CENTER) over
       the weekday's first letter (day.strftime("%a")[0], size 11).
           done (day in done_days):  bgcolor PRIMARY, Icon(CHECK, ON_PRIMARY)
           not done:                 a 1 px OUTLINE_VARIANT border, day.day as text
           today:                    the border is 2 px PRIMARY instead
           in the future:            opacity 0.3 and no on_click
           otherwise:                on_click -> on_toggle(habit.id, day)
    3. f"{n} of {habit.goal} this week", where n = how many of done_days
       are in week_days: PRIMARY and bold once n >= goal, otherwise
       ON_SURFACE_VARIANT. Add " · goal met" when it is."""
    def circle(day):
        done, future = day in done_days, day > today
        return ft.Column(spacing=4, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Container(
                width=36, height=36, border_radius=18, alignment=ft.Alignment.CENTER,
                bgcolor=ft.Colors.PRIMARY if done else None,
                border=None if done else ft.Border.all(2 if day == today else 1,
                                                       ft.Colors.PRIMARY if day == today else ft.Colors.OUTLINE_VARIANT),
                opacity=0.3 if future else 1,
                on_click=None if future else (lambda e: on_toggle(habit.id, day)),
                content=ft.Icon(ft.Icons.CHECK, size=18, color=ft.Colors.ON_PRIMARY) if done
                else ft.Text(str(day.day), size=13),
            ),
            ft.Text(day.strftime("%a")[0], size=11, color=ft.Colors.ON_SURFACE_VARIANT),
        ])

    n = len(done_days & set(week_days))
    met = n >= habit.goal
    return ft.Card(content=ft.Container(padding=12, content=ft.Column(spacing=10, controls=[
        ft.Row(controls=[
            ft.Container(expand=True, on_click=lambda e: on_open(habit),
                         content=ft.Text(habit.name, theme_style=ft.TextThemeStyle.TITLE_MEDIUM)),
            *([ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT, color=ft.Colors.TERTIARY, size=20),
               ft.Text(str(streak_days), weight=ft.FontWeight.BOLD)] if streak_days else []),
        ]),
        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[circle(d) for d in week_days]),
        ft.Text(f"{n} of {habit.goal} this week" + (" · goal met" if met else ""), size=13,
                color=ft.Colors.PRIMARY if met else ft.Colors.ON_SURFACE_VARIANT,
                weight=ft.FontWeight.BOLD if met else None),
    ])))


# ---- B4 -------------------------------------------------------------------
def week_header(monday: date, today: date, on_prev, on_next) -> ft.Control:
    """A Row of
        ft.IconButton(CHEVRON_LEFT, on_click -> on_prev())
        a Column (expand=True, centred) of
            "Dec 14 – Dec 20" (TITLE_MEDIUM), written as f"{d:%b} {d.day}"
            "This week", "Last week" or f"{n} weeks ago"  (size 12, ON_SURFACE_VARIANT)
        ft.IconButton(CHEVRON_RIGHT, on_click -> on_next()), disabled for this week
    "This week" is the week whose Monday is  today - timedelta(days=today.weekday())."""
    sunday = monday + timedelta(days=6)
    weeks_ago = ((today - timedelta(days=today.weekday())) - monday).days // 7
    when = "This week" if weeks_ago == 0 else "Last week" if weeks_ago == 1 else f"{weeks_ago} weeks ago"
    return ft.Row(controls=[
        ft.IconButton(ft.Icons.CHEVRON_LEFT, tooltip="Earlier week", on_click=lambda e: on_prev()),
        ft.Column(expand=True, spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Text(f"{monday:%b} {monday.day} – {sunday:%b} {sunday.day}", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
            ft.Text(when, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ]),
        ft.IconButton(ft.Icons.CHEVRON_RIGHT, tooltip="Later week", disabled=weeks_ago == 0,
                      on_click=lambda e: on_next()),
    ])


# ---- B5 -------------------------------------------------------------------
def month_report(rows: list, days_in_month: int) -> ft.Control:
    """month_counts() as bars: a Column (tight=True, spacing=12) with, per
    (name, count): a Column (spacing=4) of
        a Row: the name (expand=True) and f"{count} of {days_in_month} days"
        ft.ProgressBar(value=count / days_in_month, bar_height=8, border_radius=4)
    No rows: ft.Text("No habits yet.")"""
    if not rows:
        return ft.Text("No habits yet.")
    return ft.Column(tight=True, spacing=12, controls=[
        ft.Column(spacing=4, controls=[
            ft.Row(controls=[ft.Text(name, expand=True),
                             ft.Text(f"{count} of {days_in_month} days", color=ft.Colors.ON_SURFACE_VARIANT)]),
            ft.ProgressBar(value=count / days_in_month, bar_height=8, border_radius=4,
                           bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST),
        ])
        for name, count in rows
    ])


# ===========================================================================
# The app (provided)
# ===========================================================================
@ft.component
def App(conn: sqlite3.Connection):
    today = date.today()
    this_monday = today - timedelta(days=today.weekday())
    monday, set_monday = ft.use_state(this_monday)
    _version, set_version = ft.use_state(0)           # bumped after every write
    adding, set_adding = ft.use_state(False)
    name, set_name = ft.use_state("")
    goal, set_goal = ft.use_state(5)
    error, set_error = ft.use_state("")
    report_open, set_report_open = ft.use_state(False)
    deleting, set_deleting = ft.use_state(None)       # the Habit being asked about

    try:
        habits = list_habits(conn)
        done = week(conn, monday)
        streaks = {h.id: streak(days_for(conn, h.id), today) for h in habits}
        problem = ""
    except sqlite3.OperationalError as e:
        habits, done, streaks = [], {}, {}
        problem = f"The database isn't ready ({e}). Finish A1: migrate()."

    def refresh():
        set_version(lambda v: v + 1)

    def snack(text):
        ft.context.page.show_dialog(ft.SnackBar(ft.Text(text), behavior=ft.SnackBarBehavior.FLOATING))

    def toggled(habit_id, day):
        toggle(conn, habit_id, day)
        refresh()

    def open_add():
        set_name("")
        set_goal(5)
        set_error("")
        set_adding(True)

    def saved(habit_name):
        set_adding(False)
        refresh()
        snack(f"Added “{habit_name}”")

    def confirm_delete():
        habit_name, count = delete_habit(conn, deleting.id)
        set_deleting(None)
        refresh()
        snack(f"Deleted “{habit_name}” and {count} check-in{'s' if count != 1 else ''}")

    ft.use_dialog(habit_dialog(
        name, goal, error,
        on_name=lambda text: (set_name(text), set_error("")),
        on_goal=set_goal,
        on_save=lambda: save_habit(conn, name, goal, set_error, saved),
        on_cancel=lambda: set_adding(False),
    ) if adding else None)

    ft.use_dialog(ft.AlertDialog(
        title=ft.Text(f"Delete “{deleting.name}”?"),
        content=ft.Text("Its check-ins will be deleted too."),
        actions=[ft.TextButton("Cancel", on_click=lambda e: set_deleting(None)),
                 ft.FilledButton("Delete", on_click=lambda e: confirm_delete())],
        on_dismiss=lambda e: set_deleting(None),
    ) if deleting else None)

    ft.use_dialog(ft.BottomSheet(
        show_drag_handle=True, on_dismiss=lambda e: set_report_open(False),
        content=ft.Container(padding=ft.Padding.only(left=20, right=20, bottom=24), content=ft.Column(
            tight=True, spacing=12, controls=[
                ft.Text(today.strftime("%B %Y"), theme_style=ft.TextThemeStyle.TITLE_LARGE),
                month_report(month_counts(conn, today.year, today.month),
                             calendar.monthrange(today.year, today.month)[1]),
            ])),
    ) if report_open else None)

    week_days = [monday + timedelta(days=i) for i in range(7)]
    if problem:
        body = [ft.Text(problem, color=ft.Colors.ERROR)]
    elif not habits:
        body = [ft.Container(padding=32, content=ft.Text("No habits yet. Press + to add one.",
                                                         text_align=ft.TextAlign.CENTER,
                                                         color=ft.Colors.ON_SURFACE_VARIANT))]
    else:
        body = [
            ft.Container(key=h.id, content=habit_row(h, done.get(h.id, set()), week_days, today, streaks.get(h.id, 0),
                                                      on_toggle=toggled, on_open=set_deleting))
            for h in habits
        ]

    return ft.View(
        route="/",
        appbar=ft.AppBar(
            title=ft.Text("Habits"), center_title=False,
            actions=[ft.IconButton(ft.Icons.BAR_CHART, tooltip="This month",
                                   on_click=lambda e: set_report_open(True), disabled=bool(problem)),
                     # TODO B3: an About button: AboutButton("Habits", DATA_DIR, <the log file>)
                     ],
        ),
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD, tooltip="New habit",
                                                       on_click=lambda e: open_add(), disabled=bool(problem)),
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            week_header(monday, today, on_prev=lambda: set_monday(monday - timedelta(days=7)),
                        on_next=lambda: set_monday(monday + timedelta(days=7))),
            ft.Text("Tap a day to tick it. Tap a habit's name to delete it.", size=12,
                    color=ft.Colors.ON_SURFACE_VARIANT),
            *body,
            ft.Container(height=72),
        ],
    )


def main(page: ft.Page):
    page.title = "Habits"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.PINK)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    # TODO B3: start logging to a file in DATA_DIR (release.setup_logging), and log one line
    page.render_views(App, connect(DB_PATH))


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test()
    else:
        ft.run(main)
