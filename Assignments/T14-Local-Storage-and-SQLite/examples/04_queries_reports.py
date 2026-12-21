"""
Example 04 - Reports: Letting SQL Do the Counting
=================================================
A month of expenses, summarised five ways. Each card runs ONE query and
shows the SQL under "Show the SQL", plus how long it took and how many
rows came back.

The lesson: don't load every row into Python and loop over it to add
things up. Ask the database for the answer:

    COUNT / SUM / AVG / MAX ....... one row of totals
    GROUP BY category_id .......... one row per category
    GROUP BY spent_on ............. one row per day
    ORDER BY amount DESC LIMIT 5 .. the five biggest
    LIMIT 10 OFFSET 20 ............ one page at a time ("Load more")

A LEFT JOIN keeps categories with no spending (they show 0 instead of
disappearing). strftime('%w', spent_on) turns a 'YYYY-MM-DD' text date
into a weekday number, 0 = Sunday.

Every query filters with  spent_on >= ? AND spent_on < ?  using the
first day of the month and the first day of the NEXT month. Because the
dates are 'YYYY-MM-DD' text, that comparison is correct, and it can use
the index on spent_on.

The data is made up (seed_sample) and lives in its own reports_demo.db,
so playing here never touches Example 07's expenses.

Run it:
    flet run examples/04_queries_reports.py
"""

import calendar
import textwrap
import time
from datetime import date

import flet as ft
from app_files import data_dir
from expense_store import ExpenseStore, format_money, month_range

STORE = ExpenseStore(data_dir() / "reports_demo.db")
if STORE.count() == 0:
    STORE.seed_sample(months=4)

SUMMARY = """
SELECT COUNT(*) AS n,
       COALESCE(SUM(amount_cents), 0) AS total,
       COALESCE(MAX(amount_cents), 0) AS biggest
FROM expenses
WHERE spent_on >= ? AND spent_on < ?
"""

BY_CATEGORY = """
SELECT c.name, c.budget_cents,
       COALESCE(SUM(e.amount_cents), 0) AS spent,
       COUNT(e.id) AS n
FROM categories AS c
LEFT JOIN expenses AS e
       ON e.category_id = c.id
      AND e.spent_on >= ? AND e.spent_on < ?
GROUP BY c.id
ORDER BY spent DESC
"""

BY_DAY = """
SELECT spent_on, SUM(amount_cents) AS total
FROM expenses
WHERE spent_on >= ? AND spent_on < ?
GROUP BY spent_on
ORDER BY spent_on
"""

BY_WEEKDAY = """
SELECT strftime('%w', spent_on) AS weekday,
       SUM(amount_cents) AS total
FROM expenses
WHERE spent_on >= ? AND spent_on < ?
GROUP BY weekday
"""

TOP_FIVE = """
SELECT e.spent_on, e.note, c.name, e.amount_cents
FROM expenses AS e
JOIN categories AS c ON c.id = e.category_id
WHERE e.spent_on >= ? AND e.spent_on < ?
ORDER BY e.amount_cents DESC
LIMIT 5
"""

PAGE = """
SELECT e.spent_on, e.note, c.name, e.amount_cents
FROM expenses AS e
JOIN categories AS c ON c.id = e.category_id
WHERE e.spent_on >= ? AND e.spent_on < ?
ORDER BY e.spent_on DESC, e.id DESC
LIMIT ? OFFSET ?
"""

PAGE_SIZE = 10
WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]


def run(sql: str, *params):
    """(rows, milliseconds). The lock: the store's connection is shared."""
    start = time.perf_counter()
    with STORE.lock:
        rows = STORE.conn.execute(sql, params).fetchall()
    return rows, (time.perf_counter() - start) * 1000


def query_card(title: str, sql: str, timing: tuple, body: ft.Control) -> ft.Card:
    rows, ms = timing
    return ft.Card(content=ft.Container(padding=ft.Padding.only(left=14, right=14, top=12), content=ft.Column(spacing=8, controls=[
        ft.Row(controls=[
            ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_MEDIUM, expand=True),
            ft.Text(f"{len(rows)} row{'s' if len(rows) != 1 else ''} · {ms:.2f} ms", size=11,
                    color=ft.Colors.ON_SURFACE_VARIANT),
        ]),
        body,
        ft.ExpansionTile(
            title=ft.Text("Show the SQL", size=13, color=ft.Colors.PRIMARY),
            tile_padding=0, dense=True, expanded_cross_axis_alignment=ft.CrossAxisAlignment.STRETCH, shape=ft.RoundedRectangleBorder(), collapsed_shape=ft.RoundedRectangleBorder(),
            controls=[ft.Container(
                padding=10, margin=ft.Margin.only(bottom=12), border_radius=6, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                content=ft.Text(textwrap.dedent(sql).strip(), size=11, selectable=True),
            )],
        ),
    ])))


def expense_line(row) -> ft.Control:
    return ft.Row(controls=[
        ft.Text(row["spent_on"][5:], size=12, color=ft.Colors.ON_SURFACE_VARIANT, width=44),
        ft.Text(f"{row['note']} · {row['name']}", size=13, expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
        ft.Text(format_money(row["amount_cents"]), size=13, weight=ft.FontWeight.W_500),
    ])


@ft.component
def PagedList(year: int, month: int):
    """Loads PAGE_SIZE rows at a time. Keyed by month, so a new month starts over."""
    start, after = month_range(year, month)
    pages, set_pages = ft.use_state(lambda: [run(PAGE, start, after, PAGE_SIZE, 0)])
    rows = [r for page_rows, _ in pages for r in page_rows]
    last_rows, last_ms = pages[-1]
    total = run(SUMMARY, start, after)[0][0]["n"]

    def load_more():
        set_pages([*pages, run(PAGE, start, after, PAGE_SIZE, len(rows))])

    return query_card(
        "Every expense, a page at a time", PAGE, (last_rows, last_ms),
        ft.Column(spacing=6, controls=[
            *[expense_line(r) for r in rows],
            ft.Row(controls=[
                ft.Text(f"Showing {len(rows)} of {total}. Next query: LIMIT {PAGE_SIZE} OFFSET {len(rows)}",
                        size=12, color=ft.Colors.ON_SURFACE_VARIANT, expand=True),
                ft.TextButton("Load more", on_click=lambda e: load_more(), disabled=len(rows) >= total),
            ]),
        ]),
    )


def daily_chart(day_rows, year: int, month: int) -> ft.Control:
    days = calendar.monthrange(year, month)[1]
    by_day = {int(r["spent_on"][8:]): r["total"] for r in day_rows}
    peak = max(by_day.values(), default=1)
    bars = [
        ft.Container(
            expand=True, height=max(2, 80 * by_day.get(d, 0) / peak), border_radius=2,
            bgcolor=ft.Colors.PRIMARY if d in by_day else ft.Colors.OUTLINE_VARIANT,
            tooltip=f"{month}/{d}: {format_money(by_day.get(d, 0))}",
        )
        for d in range(1, days + 1)
    ]
    return ft.Column(spacing=2, controls=[
        ft.Row(controls=bars, spacing=2, vertical_alignment=ft.CrossAxisAlignment.END, height=82),
        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
            ft.Text("1", size=10, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(f"Busiest day: {month}/{max(by_day, key=by_day.get)} ({format_money(peak)})" if by_day else "",
                    size=11, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(str(days), size=10, color=ft.Colors.ON_SURFACE_VARIANT),
        ]),
    ])


@ft.component
def App():
    months = STORE.months()
    index, set_index = ft.use_state(0)
    year, month = months[index]
    start, after = month_range(year, month)

    summary = run(SUMMARY, start, after)
    by_category = run(BY_CATEGORY, start, after)
    by_day = run(BY_DAY, start, after)
    by_weekday = run(BY_WEEKDAY, start, after)
    top = run(TOP_FIVE, start, after)

    s = summary[0][0]
    today = date.today()
    days_so_far = today.day if (year, month) == (today.year, today.month) else calendar.monthrange(year, month)[1]

    def stat(label, value):
        return ft.Column(spacing=0, expand=True, controls=[
            ft.Text(value, theme_style=ft.TextThemeStyle.TITLE_LARGE),
            ft.Text(label, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ])

    category_rows = []
    for r in by_category[0]:
        budget, spent = r["budget_cents"], r["spent"]
        over = budget and spent > budget
        category_rows.append(ft.Column(spacing=2, controls=[
            ft.Row(controls=[
                ft.Text(r["name"], size=13, expand=True),
                ft.Text(format_money(spent) + (f" of {format_money(budget)}" if budget else ""), size=13,
                        color=ft.Colors.ERROR if over else None),
            ]),
            ft.ProgressBar(value=min(1, spent / budget) if budget else 0, border_radius=4, bar_height=6,
                           color=ft.Colors.ERROR if over else ft.Colors.PRIMARY,
                           bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST),
        ]))

    week_totals = {int(r["weekday"]): r["total"] for r in by_weekday[0]}
    week_peak = max(week_totals.values(), default=1)

    return ft.View(
        route="/",
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(
            title=ft.Text(date(year, month, 1).strftime("%B %Y")), center_title=False,
            actions=[
                ft.IconButton(ft.Icons.CHEVRON_LEFT, tooltip="Earlier month", disabled=index == len(months) - 1,
                              on_click=lambda e: set_index(index + 1)),
                ft.IconButton(ft.Icons.CHEVRON_RIGHT, tooltip="Later month", disabled=index == 0,
                              on_click=lambda e: set_index(index - 1)),
            ],
        ),
        controls=[
            query_card("Summary", SUMMARY, summary, ft.Row(controls=[
                stat("spent", format_money(s["total"])),
                stat("per day", format_money(s["total"] // max(1, days_so_far))),
                stat(f"biggest of {s['n']}", format_money(s["biggest"])),
            ])),
            query_card("By category", BY_CATEGORY, by_category, ft.Column(spacing=8, controls=category_rows)),
            query_card("By day", BY_DAY, by_day, daily_chart(by_day[0], year, month)),
            query_card("By weekday", BY_WEEKDAY, by_weekday, ft.Row(spacing=6, controls=[
                ft.Column(expand=True, spacing=2, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ft.Container(height=60, alignment=ft.Alignment.BOTTOM_CENTER, content=ft.Container(
                        width=22, height=max(2, 60 * week_totals.get(d, 0) / week_peak), border_radius=3,
                        bgcolor=ft.Colors.TERTIARY)),
                    ft.Text(WEEKDAYS[d], size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                ])
                for d in range(7)
            ])),
            query_card("Five biggest", TOP_FIVE, top, ft.Column(spacing=6, controls=[expense_line(r) for r in top[0]])),
            PagedList(year, month, key=f"{year}-{month}"),
        ],
    )


def main(page: ft.Page):
    page.title = "Reports"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.CYAN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
