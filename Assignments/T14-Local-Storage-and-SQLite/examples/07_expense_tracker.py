"""
Example 07 - Expense Tracker (the module's practical application)
=================================================================
Everything from this module in one app:

  * expenses.db (SQLite, through expense_store.py) holds every expense,
    the categories and the monthly budgets
  * SharedPreferences (Module 07) holds one setting: the currency symbol
  * a CSV export is written to the app's data folder, in a thread

What to look for:

  READ WHILE RENDERING, BUMP AFTER WRITING
    App() asks the store for this month's expenses every time it
    renders: each query takes well under a millisecond. After every
    write (add, edit, delete, undo, budget, sample data, delete all)
    the handler calls refresh(), which bumps a `version` number in
    state. The bump makes App render again, and the new render reads
    the new data. Nothing is copied into state, so nothing can go stale.

  UNDO WITHOUT KEEPING DELETED ROWS AROUND
    store.delete(id) returns the Expense it removed. The SnackBar's
    Undo puts it back with store.restore(expense), with the same id.

  SWIPE TO DELETE
    Dismissible rows (Module 10), keyed by expense.id.

  MONEY
    Typed amounts go through parse_amount() ("12.5" -> 1250 cents) and
    are shown with format_money(). No floats anywhere.

  BIG JOBS IN A THREAD
    "Export CSV" runs store.export_csv with asyncio.to_thread (Example 06).

Run it:
    flet run examples/07_expense_tracker.py
"""

import asyncio
from dataclasses import dataclass, replace
from datetime import date, datetime
from itertools import groupby

import flet as ft
from app_files import data_dir
from expense_store import Expense, ExpenseStore, format_money, parse_amount

STORE = ExpenseStore(data_dir() / "expenses.db")
CURRENCY_KEY = "expense_tracker.currency"
CURRENCIES = ["$", "€", "£", "₹"]


@dataclass(frozen=True)
class Draft:
    """What the add/edit dialog is holding. id is None for a new expense."""
    id: int | None
    amount: str
    category_id: int
    spent_on: date
    note: str


def icon_of(name: str) -> ft.IconData:
    return getattr(ft.Icons, name, ft.Icons.LABEL)


def month_name(ym: tuple[int, int]) -> str:
    return date(ym[0], ym[1], 1).strftime("%B %Y")


def shift_month(ym: tuple[int, int], step: int) -> tuple[int, int]:
    index = ym[0] * 12 + ym[1] - 1 + step
    return index // 12, index % 12 + 1


# ----------------------------------------------------------------------
# Plain functions that build pieces of the screen
# ----------------------------------------------------------------------
def summary_card(totals, total: int, count: int, money) -> ft.Card:
    budget = sum(c.budget_cents for c, _ in totals)
    rows = []
    for category, spent in totals:
        if not spent and not category.budget_cents:
            continue
        over = category.budget_cents and spent > category.budget_cents
        rows.append(ft.Column(spacing=3, controls=[
            ft.Row(controls=[
                ft.Icon(icon_of(category.icon), size=18, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Text(category.name, expand=True),
                ft.Text(money(spent), weight=ft.FontWeight.W_500, color=ft.Colors.ERROR if over else None),
                ft.Text(f"/ {money(category.budget_cents)}" if category.budget_cents else "", size=12,
                        color=ft.Colors.ON_SURFACE_VARIANT),
            ]),
            ft.ProgressBar(value=min(1, spent / category.budget_cents) if category.budget_cents else 0,
                           bar_height=5, border_radius=3, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                           color=ft.Colors.ERROR if over else ft.Colors.PRIMARY,
                           visible=bool(category.budget_cents)),
        ]))
    return ft.Card(content=ft.Container(padding=16, content=ft.Column(spacing=12, controls=[
        ft.Row(vertical_alignment=ft.CrossAxisAlignment.END, controls=[
            ft.Column(spacing=0, expand=True, controls=[
                ft.Text("Spent this month", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Text(money(total), theme_style=ft.TextThemeStyle.HEADLINE_MEDIUM),
            ]),
            ft.Column(spacing=0, horizontal_alignment=ft.CrossAxisAlignment.END, controls=[
                ft.Text(f"of {money(budget)} budget" if budget else "no budgets set", size=12,
                        color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Text(f"{count} expense{'s' if count != 1 else ''}", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ]),
        ]),
        *rows,
    ])))


def expense_row(expense: Expense, money, on_open, on_delete) -> ft.Dismissible:
    return ft.Dismissible(
        key=expense.id,
        dismiss_direction=ft.DismissDirection.END_TO_START,
        background=ft.Container(
            bgcolor=ft.Colors.ERROR_CONTAINER, alignment=ft.Alignment.CENTER_RIGHT,
            padding=ft.Padding.only(right=24),
            content=ft.Icon(ft.Icons.DELETE_OUTLINE, color=ft.Colors.ON_ERROR_CONTAINER),
        ),
        on_dismiss=lambda e: on_delete(expense),
        content=ft.ListTile(
            leading=ft.Container(
                width=40, height=40, border_radius=20, bgcolor=ft.Colors.SECONDARY_CONTAINER,
                alignment=ft.Alignment.CENTER,
                content=ft.Icon(icon_of(expense.icon), size=20, color=ft.Colors.ON_SECONDARY_CONTAINER),
            ),
            title=ft.Text(expense.note or expense.category, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            subtitle=ft.Text(expense.category) if expense.note else None,
            trailing=ft.Text(money(expense.amount_cents), weight=ft.FontWeight.W_500, size=15),
            on_click=lambda e: on_open(expense),
        ),
    )


def day_groups(expenses: list[Expense], money, on_open, on_delete) -> list[ft.Control]:
    controls = []
    for day, items in groupby(expenses, key=lambda e: e.spent_on):   # already sorted by day
        items = list(items)
        controls.append(ft.Container(
            padding=ft.Padding.only(left=16, right=16, top=14, bottom=2),
            content=ft.Row(controls=[
                ft.Text("Today" if day == date.today() else day.strftime("%a %d %b"),
                        theme_style=ft.TextThemeStyle.LABEL_LARGE, color=ft.Colors.PRIMARY, expand=True),
                ft.Text(money(sum(e.amount_cents for e in items)), theme_style=ft.TextThemeStyle.LABEL_LARGE,
                        color=ft.Colors.ON_SURFACE_VARIANT),
            ]),
        ))
        controls += [expense_row(e, money, on_open, on_delete) for e in items]
    return controls


def editor_dialog(draft: Draft, categories, currency: str, error: str,
                  on_change, on_pick_date, on_save, on_delete, on_close) -> ft.AlertDialog:
    return ft.AlertDialog(
        title=ft.Text("New expense" if draft.id is None else "Edit expense"),
        content=ft.Column(tight=True, width=340, spacing=14, controls=[
            ft.TextField(
                label="Amount", value=draft.amount, prefix=currency, autofocus=draft.id is None,
                keyboard_type=ft.KeyboardType.NUMBER, error=error or None,
                on_change=lambda e: on_change(amount=e.control.value),
                on_submit=lambda e: on_save(),
            ),
            ft.Row(wrap=True, spacing=6, run_spacing=6, controls=[
                ft.Chip(
                    label=ft.Text(c.name), leading=ft.Icon(icon_of(c.icon), size=18),
                    selected=c.id == draft.category_id, show_checkmark=False,
                    on_select=lambda e, cid=c.id: on_change(category_id=cid),
                )
                for c in categories
            ]),
            ft.OutlinedButton(
                draft.spent_on.strftime("%A %d %B %Y"), icon=ft.Icons.CALENDAR_MONTH,
                on_click=lambda e: on_pick_date(),
            ),
            ft.TextField(label="Note (optional)", value=draft.note, max_length=60,
                         on_change=lambda e: on_change(note=e.control.value),
                         on_submit=lambda e: on_save()),
        ]),
        actions=[
            *([ft.TextButton("Delete", style=ft.ButtonStyle(color=ft.Colors.ERROR), on_click=lambda e: on_delete())]
              if draft.id is not None else []),
            ft.TextButton("Cancel", on_click=lambda e: on_close()),
            ft.FilledButton("Save", on_click=lambda e: on_save()),
        ],
        on_dismiss=lambda e: on_close(),
    )


def settings_sheet(categories, currency: str, count: int, exporting: bool, last_export: str,
                   on_currency, on_budget, on_export, on_wipe, on_close) -> ft.BottomSheet:
    def budget_field(c):
        return ft.TextField(
            value=f"{c.budget_cents // 100}" if c.budget_cents else "", hint_text="none", prefix=currency,
            width=120, dense=True, keyboard_type=ft.KeyboardType.NUMBER, text_align=ft.TextAlign.RIGHT,
            on_blur=lambda e: on_budget(c, e.control.value), on_submit=lambda e: on_budget(c, e.control.value),
        )

    def heading(text):
        return ft.Text(text, theme_style=ft.TextThemeStyle.TITLE_SMALL, color=ft.Colors.PRIMARY)

    return ft.BottomSheet(
        show_drag_handle=True, scrollable=True, on_dismiss=lambda e: on_close(),
        content=ft.Container(padding=ft.Padding.only(left=20, right=20, bottom=20), content=ft.Column(
            tight=True, spacing=6, controls=[
                ft.Row(controls=[
                    ft.Text("Settings", theme_style=ft.TextThemeStyle.TITLE_LARGE, expand=True),
                    ft.IconButton(ft.Icons.CLOSE, tooltip="Close", on_click=lambda e: on_close()),
                ]),
                heading("Currency"),
                ft.SegmentedButton(
                    selected=[currency], show_selected_icon=False,
                    segments=[ft.Segment(value=c, label=ft.Text(c)) for c in CURRENCIES],
                    on_change=lambda e: on_currency(e.control.selected[0]),
                ),
                heading("Monthly budgets"),
                *[ft.Row(controls=[ft.Icon(icon_of(c.icon), size=20, color=ft.Colors.ON_SURFACE_VARIANT),
                                   ft.Text(c.name, expand=True), budget_field(c)])
                  for c in categories],
                heading("Your data"),
                ft.Text(f"{count} expenses in {STORE.path.name}", size=13),
                ft.Text(str(STORE.path.parent), size=11, color=ft.Colors.ON_SURFACE_VARIANT, selectable=True),
                ft.Row(wrap=True, controls=[
                    ft.OutlinedButton("Export CSV", icon=ft.Icons.DOWNLOAD, disabled=exporting or not count,
                                      on_click=lambda e: on_export()),
                    ft.ProgressRing(width=16, height=16, stroke_width=2, visible=exporting),
                    ft.TextButton("Delete all", icon=ft.Icons.DELETE_FOREVER, disabled=not count,
                                  style=ft.ButtonStyle(color=ft.Colors.ERROR), on_click=lambda e: on_wipe()),
                ]),
                ft.Text(last_export, size=12, color=ft.Colors.ON_SURFACE_VARIANT, visible=bool(last_export)),
            ],
        )),
    )


# ----------------------------------------------------------------------
# The app
# ----------------------------------------------------------------------
@ft.component
def App(saved_currency: str, prefs: ft.SharedPreferences):
    today = date.today()
    ym, set_ym = ft.use_state((today.year, today.month))
    _version, set_version = ft.use_state(0)          # bumped after every write
    currency, set_currency = ft.use_state(saved_currency)
    draft, set_draft = ft.use_state(None)
    amount_error, set_amount_error = ft.use_state("")
    picking, set_picking = ft.use_state(False)
    settings_open, set_settings_open = ft.use_state(False)
    confirm_wipe, set_confirm_wipe = ft.use_state(False)
    exporting, set_exporting = ft.use_state(False)
    last_export, set_last_export = ft.use_state("")

    # --- read (every render) ---
    categories = STORE.categories()
    expenses = STORE.month(*ym)
    totals = STORE.month_totals(*ym)
    count_all = STORE.count()

    def money(cents):
        return format_money(cents, currency)

    def refresh():
        set_version(lambda v: v + 1)

    def snack(text, undo=None):
        ft.context.page.show_dialog(ft.SnackBar(
            ft.Text(text), action="Undo" if undo else None, on_action=undo,
            behavior=ft.SnackBarBehavior.FLOATING, duration=4000,
        ))

    # --- add / edit ---
    def open_new():
        day = today if ym == (today.year, today.month) else date(ym[0], ym[1], 1)
        set_amount_error("")
        set_draft(Draft(None, "", categories[0].id, day, ""))

    def open_edit(expense: Expense):
        set_amount_error("")
        set_draft(Draft(expense.id, f"{expense.amount_cents / 100:.2f}", expense.category_id,
                        expense.spent_on, expense.note))

    def change_draft(**changes):
        if "amount" in changes:
            set_amount_error("")
        set_draft(lambda d: replace(d, **changes) if d else d)

    def save():
        try:
            cents = parse_amount(draft.amount)
        except ValueError as e:
            set_amount_error(str(e))
            return
        if draft.id is None:
            STORE.add(cents, draft.category_id, draft.spent_on, draft.note)
        else:
            STORE.update(draft.id, cents, draft.category_id, draft.spent_on, draft.note)
        category = next(c.name for c in categories if c.id == draft.category_id)
        set_draft(None)
        set_ym((draft.spent_on.year, draft.spent_on.month))       # show the month it went into
        refresh()
        snack(f"Saved {money(cents)} for {category}")

    def date_picked(e):
        set_picking(False)
        if e.control.value:
            change_draft(spent_on=e.control.value.astimezone().date())

    # --- delete + undo ---
    def delete(expense: Expense):
        gone = STORE.delete(expense.id)
        refresh()

        def undo(e):
            STORE.restore(gone)
            refresh()

        snack(f"Deleted {money(gone.amount_cents)} · {gone.note or gone.category}", undo)

    def delete_from_editor():
        expense = STORE.get(draft.id)
        set_draft(None)
        delete(expense)

    # --- settings ---
    async def choose_currency(symbol):
        set_currency(symbol)
        await prefs.set(CURRENCY_KEY, symbol)

    def save_budget(category, text):
        try:
            cents = parse_amount(text) if text.strip() else 0
        except ValueError as e:
            snack(f"{category.name} budget: {e}")
            return
        if cents != category.budget_cents:
            STORE.set_budget(category.id, cents)
            refresh()

    async def export():
        set_exporting(True)
        path = data_dir() / f"expenses-{datetime.now():%Y%m%d-%H%M%S}.csv"
        try:
            n = await asyncio.to_thread(STORE.export_csv, path)
            set_last_export(f"Exported {n} expenses to {path.name}")
        except OSError as e:
            set_last_export(f"Export failed: {e}")
        finally:
            set_exporting(False)

    def wipe():
        n = STORE.delete_all()
        set_confirm_wipe(False)
        set_settings_open(False)
        refresh()
        snack(f"Deleted {n} expenses")

    def add_sample():
        n = STORE.seed_sample(months=3)
        refresh()
        snack(f"Added {n} sample expenses and some budgets")

    # --- dialogs (Module 11: use_dialog shows whatever you pass, None hides it) ---
    ft.use_dialog(editor_dialog(
        draft, categories, currency, amount_error,
        on_change=change_draft, on_pick_date=lambda: set_picking(True), on_save=save,
        on_delete=delete_from_editor, on_close=lambda: set_draft(None),
    ) if draft else None)

    ft.use_dialog(ft.DatePicker(
        value=datetime.combine(draft.spent_on, datetime.min.time()),
        first_date=datetime(2020, 1, 1), last_date=datetime.combine(today, datetime.min.time()),
        on_change=date_picked, on_dismiss=lambda e: set_picking(False),
    ) if draft and picking else None)

    ft.use_dialog(settings_sheet(
        categories, currency, count_all, exporting, last_export,
        on_currency=choose_currency, on_budget=save_budget, on_export=export,
        on_wipe=lambda: set_confirm_wipe(True), on_close=lambda: set_settings_open(False),
    ) if settings_open else None)

    ft.use_dialog(ft.AlertDialog(
        title=ft.Text(f"Delete all {count_all} expenses?"),
        content=ft.Text("This can't be undone. Export a CSV first if you want a copy."),
        actions=[ft.TextButton("Cancel", on_click=lambda e: set_confirm_wipe(False)),
                 ft.FilledButton("Delete all", style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR),
                                 on_click=lambda e: wipe())],
        on_dismiss=lambda e: set_confirm_wipe(False),
    ) if confirm_wipe else None)

    # --- the screen ---
    if count_all == 0:
        body = [ft.Container(padding=32, content=ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=12, controls=[
                ft.Icon(ft.Icons.SAVINGS_OUTLINED, size=72, color=ft.Colors.PRIMARY),
                ft.Text("No expenses yet", theme_style=ft.TextThemeStyle.TITLE_LARGE),
                ft.Text("Add one with the + button, or fill in three months of sample data to explore.",
                        text_align=ft.TextAlign.CENTER, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.FilledTonalButton("Add sample data", icon=ft.Icons.AUTO_AWESOME, on_click=lambda e: add_sample()),
            ]))]
    else:
        body = [
            ft.Container(padding=ft.Padding.symmetric(horizontal=8), content=summary_card(
                totals, sum(e.amount_cents for e in expenses), len(expenses), money)),
            *(day_groups(expenses, money, open_edit, delete) if expenses else [ft.Container(
                padding=32, content=ft.Text(f"Nothing spent in {month_name(ym)}.", text_align=ft.TextAlign.CENTER,
                                            color=ft.Colors.ON_SURFACE_VARIANT))]),
            ft.Container(height=80),                     # room to scroll past the + button
        ]

    return ft.View(
        route="/",
        padding=0,
        appbar=ft.AppBar(
            title=ft.Text(month_name(ym)), center_title=False,
            actions=[
                ft.IconButton(ft.Icons.CHEVRON_LEFT, tooltip="Previous month", on_click=lambda e: set_ym(shift_month(ym, -1))),
                ft.IconButton(ft.Icons.CHEVRON_RIGHT, tooltip="Next month", disabled=ym >= (today.year, today.month),
                              on_click=lambda e: set_ym(shift_month(ym, 1))),
                ft.IconButton(ft.Icons.SETTINGS_OUTLINED, tooltip="Settings", on_click=lambda e: set_settings_open(True)),
            ],
        ),
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD, tooltip="Add expense",
                                                       on_click=lambda e: open_new()),
        controls=[ft.ListView(expand=True, padding=ft.Padding.only(top=8), controls=body)],
    )


async def main(page: ft.Page):
    page.title = "Expenses"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.CYAN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    prefs = ft.SharedPreferences()
    saved = await prefs.get(CURRENCY_KEY)
    page.render_views(App, saved if saved in CURRENCIES else "$", prefs)


if __name__ == "__main__":
    ft.run(main)
