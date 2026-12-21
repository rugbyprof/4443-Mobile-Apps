"""
Example 06 - Fast Saves, Big Jobs, and Indexes
==============================================
Three experiments on a scratch database, speed.db. The heart at the top
re-renders ten times a second and remembers the LONGEST pause, so a
freeze shows up as a number instead of a feeling.

1. COMMIT EACH ROW vs ONE TRANSACTION
   Every commit asks the disk to really, truly save (and waits for it).
   1,000 commits = 1,000 waits. One transaction around 1,000 inserts =
   one wait. On a laptop that's hundreds of times faster; on a phone,
   even more. Rule: group writes that belong together into one
   "with conn:" block.

2. A BIG JOB: RUN HERE vs IN A THREAD
   Most queries in an app take well under a millisecond, so calling them
   straight from a handler is fine. A big job (an import, an export, a
   report over a million rows) is not: run it directly in a handler and
   the whole app freezes (the heart stops and the "longest freeze" jumps).
   "Run in a thread" does the same work with

       result = await asyncio.to_thread(fill_and_report, rows)

   and the app stays alive. SQLite lets go of Python's GIL while it
   works, so the thread costs the UI almost nothing.

   THREAD RULE: a connection belongs to the thread that opened it. Each
   job here opens its own connection, uses it, and closes it.
   (expense_store.py shares ONE connection instead, with a lock and
   check_same_thread=False. Both are fine. Mixing them up is not.)

3. AN INDEX
   Finding one note among a million rows without an index means reading
   every row: EXPLAIN QUERY PLAN says SCAN. Add an index and it says
   SEARCH ... USING INDEX, and the time drops from milliseconds to
   microseconds. The price: a bigger file and slightly slower inserts.
   Index the columns you search or sort by, not everything.

Try 3,000,000 rows to really feel the freeze. Delete speed.db when done
(the button at the bottom).

Run it:
    flet run examples/06_speed_and_threads.py
"""

import asyncio
import sqlite3
import time

import flet as ft
from app_files import data_dir

SPEED_DB = data_dir() / "speed.db"
SEARCH_FOR = "note 777"

FILL_SQL = """
WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < ?)
INSERT INTO big (amount_cents, spent_on, note)
SELECT abs(random()) % 9000 + 100,
       date('2026-01-01', '+' || (abs(random()) % 365) || ' days'),
       'note ' || (abs(random()) % 50000)
FROM n
"""


def connect() -> sqlite3.Connection:
    return sqlite3.connect(SPEED_DB, timeout=10)   # wait up to 10 s if another job is writing


# --- 1 ------------------------------------------------------------------
def save_rows(one_transaction: bool, count: int = 1000) -> float:
    conn = connect()
    conn.execute("CREATE TABLE IF NOT EXISTS small (id INTEGER PRIMARY KEY, amount_cents INTEGER, note TEXT)")
    rows = [(100 + i, f"row {i}") for i in range(count)]
    start = time.perf_counter()
    if one_transaction:
        with conn:                                   # one BEGIN ... one COMMIT
            conn.executemany("INSERT INTO small (amount_cents, note) VALUES (?, ?)", rows)
    else:
        for row in rows:
            with conn:                               # BEGIN ... COMMIT, every row
                conn.execute("INSERT INTO small (amount_cents, note) VALUES (?, ?)", row)
    seconds = time.perf_counter() - start
    conn.close()
    return seconds


# --- 2 ------------------------------------------------------------------
def fill_and_report(rows: int) -> tuple[float, list]:
    """Make `rows` random expenses, then total them by month."""
    conn = connect()
    start = time.perf_counter()
    conn.execute("DROP TABLE IF EXISTS big")
    conn.execute("CREATE TABLE big (id INTEGER PRIMARY KEY, amount_cents INTEGER, spent_on TEXT, note TEXT)")
    with conn:
        conn.execute(FILL_SQL, (rows,))
    report = conn.execute(
        "SELECT substr(spent_on, 1, 7) AS month, COUNT(*) AS n, SUM(amount_cents) AS total "
        "FROM big GROUP BY month ORDER BY total DESC"
    ).fetchall()
    seconds = time.perf_counter() - start
    conn.close()
    return seconds, report


# --- 3 ------------------------------------------------------------------
def big_rows() -> int:
    conn = connect()
    try:
        return conn.execute("SELECT COUNT(*) FROM big").fetchone()[0]
    except sqlite3.OperationalError:     # no table yet
        return 0
    finally:
        conn.close()


def has_index() -> bool:
    conn = connect()
    found = conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'index' AND name = 'idx_big_note'").fetchone()
    conn.close()
    return found is not None


def set_index(on: bool) -> float:
    conn = connect()
    start = time.perf_counter()
    conn.execute("CREATE INDEX IF NOT EXISTS idx_big_note ON big(note)" if on else "DROP INDEX IF EXISTS idx_big_note")
    seconds = time.perf_counter() - start
    conn.close()
    return seconds


def find_note(note: str) -> tuple[int, float, str]:
    conn = connect()
    sql = "SELECT COUNT(*) FROM big WHERE note = ?"
    plan = conn.execute("EXPLAIN QUERY PLAN " + sql, (note,)).fetchone()[3]
    start = time.perf_counter()
    count = conn.execute(sql, (note,)).fetchone()[0]
    seconds = time.perf_counter() - start
    conn.close()
    return count, seconds, plan


def delete_speed_db():
    for suffix in ("", "-journal"):
        SPEED_DB.with_name(SPEED_DB.name + suffix).unlink(missing_ok=True)


# --- UI -----------------------------------------------------------------
def nice_time(seconds: float) -> str:
    if seconds < 0.001:
        return f"{seconds * 1_000_000:.0f} µs"
    if seconds < 1:
        return f"{seconds * 1000:.1f} ms"
    return f"{seconds:.2f} s"


@ft.component
def Heartbeat():
    ticks, set_ticks = ft.use_state(0)
    worst, set_worst = ft.use_state(0.0)

    async def beat():
        last = time.perf_counter()
        while True:
            await asyncio.sleep(0.1)
            now = time.perf_counter()
            late = now - last - 0.1          # how much longer than 0.1 s that took
            last = now
            set_ticks(lambda n: n + 1)
            if late > 0.05:
                set_worst(lambda w: max(w, late))

    ft.use_effect(beat, [])
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=16, vertical=8), bgcolor=ft.Colors.SURFACE_CONTAINER,
        content=ft.Row(controls=[
            ft.Icon(ft.Icons.FAVORITE if ticks % 10 < 5 else ft.Icons.FAVORITE_BORDER, color=ft.Colors.ERROR, size=18),
            ft.Text(f"Longest freeze: {nice_time(worst) if worst else 'none'}", expand=True,
                    weight=ft.FontWeight.BOLD if worst > 0.25 else None,
                    color=ft.Colors.ERROR if worst > 0.25 else ft.Colors.ON_SURFACE_VARIANT),
            ft.TextButton("Reset", on_click=lambda e: set_worst(0.0)),
        ]),
    )


def card(title: str, *controls) -> ft.Card:
    return ft.Card(content=ft.Container(padding=14, content=ft.Column(spacing=10, controls=[
        ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_MEDIUM), *controls])))


def result_text(text: str) -> ft.Text:
    return ft.Text(text, size=13, color=ft.Colors.ON_SURFACE_VARIANT, visible=bool(text))


@ft.component
def App():
    busy, set_busy = ft.use_state(None)              # name of the job running in a thread
    saves, set_saves = ft.use_state({})              # {"each": seconds, "one": seconds}
    rows_choice, set_rows_choice = ft.use_state("1000000")
    fill_result, set_fill_result = ft.use_state("")
    rows_in_big, set_rows_in_big = ft.use_state(big_rows)
    indexed, set_indexed = ft.use_state(has_index)
    find_result, set_find_result = ft.use_state(None)
    size_mb = SPEED_DB.stat().st_size / 1_000_000 if SPEED_DB.exists() else 0

    async def in_thread(name, work, *args):
        set_busy(name)
        try:
            return await asyncio.to_thread(work, *args)
        finally:
            set_busy(None)

    async def run_saves(one: bool):
        seconds = await in_thread("one" if one else "each", save_rows, one)
        set_saves(lambda s: {**s, "one" if one else "each": seconds})

    def show_fill(seconds, report):
        busiest = report[0]
        set_fill_result(f"{int(rows_choice):,} rows made and totalled by month in {nice_time(seconds)}.\n"
                        f"Biggest month: {busiest[0]}, {busiest[1]:,} expenses, ${busiest[2] / 100:,.0f}")
        set_rows_in_big(int(rows_choice))
        set_indexed(False)                           # the table was rebuilt without it
        set_find_result(None)

    def fill_here():
        show_fill(*fill_and_report(int(rows_choice)))   # blocks the event loop

    async def fill_in_thread():
        show_fill(*await in_thread("fill", fill_and_report, int(rows_choice)))

    async def toggle_index():
        seconds = await in_thread("index", set_index, not indexed)
        set_indexed(not indexed)
        set_find_result({"note": f"Index {'built' if not indexed else 'dropped'} in {nice_time(seconds)}."})

    async def find():
        count, seconds, plan = await in_thread("find", find_note, SEARCH_FOR)
        set_find_result({"count": count, "seconds": seconds, "plan": plan})

    def wipe():
        delete_speed_db()
        set_saves({})
        set_fill_result("")
        set_rows_in_big(0)
        set_indexed(False)
        set_find_result(None)

    each, one = saves.get("each"), saves.get("one")
    save_lines = []
    if each is not None:
        save_lines.append(f"Commit each row: {nice_time(each)}  (1,000 commits)")
    if one is not None:
        save_lines.append(f"One transaction: {nice_time(one)}  (1 commit)")
    if each and one:
        save_lines.append(f"One transaction was {each / one:,.0f}× faster.")

    def spinner(name):
        return ft.ProgressRing(width=16, height=16, stroke_width=2, visible=busy == name)

    if find_result is None:
        find_text = ""
    elif "note" in find_result:
        find_text = find_result["note"]
    else:
        find_text = (f"{find_result['count']} rows match, found in {nice_time(find_result['seconds'])}\n"
                     f"Plan: {find_result['plan']}")

    return ft.View(
        route="/",
        padding=0,
        appbar=ft.AppBar(title=ft.Text("Speed lab"), center_title=False),
        controls=[ft.Column(expand=True, spacing=0, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            Heartbeat(),
            ft.ListView(expand=True, padding=10, spacing=4, controls=[
                card(
                    "1. Saving 1,000 rows",
                    ft.Row(wrap=True, controls=[
                        ft.OutlinedButton("Commit each row", disabled=busy is not None, on_click=lambda e: run_saves(False)),
                        ft.FilledButton("One transaction", disabled=busy is not None, on_click=lambda e: run_saves(True)),
                        spinner("each"), spinner("one"),
                    ]),
                    result_text("\n".join(save_lines)),
                ),
                card(
                    "2. A big job",
                    ft.SegmentedButton(
                        selected=[rows_choice], show_selected_icon=False,
                        segments=[ft.Segment(value=v, label=ft.Text(t)) for v, t in
                                  [("200000", "200k"), ("1000000", "1M"), ("3000000", "3M")]],
                        on_change=lambda e: set_rows_choice(e.control.selected[0]),
                    ),
                    ft.Row(wrap=True, controls=[
                        ft.OutlinedButton("Run here", icon=ft.Icons.AC_UNIT, disabled=busy is not None,
                                          on_click=lambda e: fill_here()),
                        ft.FilledButton("Run in a thread", icon=ft.Icons.CALL_SPLIT, disabled=busy is not None,
                                        on_click=lambda e: fill_in_thread()),
                        spinner("fill"),
                    ]),
                    result_text(fill_result),
                ),
                card(
                    "3. Finding one note",
                    ft.Text(f"SELECT COUNT(*) FROM big WHERE note = '{SEARCH_FOR}'", size=12,
                            color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.Row(wrap=True, controls=[
                        ft.FilledButton("Find it", icon=ft.Icons.SEARCH, on_click=lambda e: find(),
                                        disabled=busy is not None or not rows_in_big),
                        ft.OutlinedButton("Drop the index" if indexed else "Add an index", on_click=lambda e: toggle_index(),
                                          disabled=busy is not None or not rows_in_big),
                        spinner("find"), spinner("index"),
                    ]),
                    result_text(find_text if rows_in_big else "Make the big table in card 2 first."),
                ),
                ft.Row(controls=[
                    ft.Text(f"{SPEED_DB.name}: {size_mb:.1f} MB", size=12, color=ft.Colors.ON_SURFACE_VARIANT, expand=True),
                    ft.TextButton("Delete speed.db", icon=ft.Icons.DELETE_OUTLINE, on_click=lambda e: wipe(),
                                  disabled=busy is not None),
                ]),
            ]),
        ])],
    )


def main(page: ft.Page):
    page.title = "Speed lab"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.CYAN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
