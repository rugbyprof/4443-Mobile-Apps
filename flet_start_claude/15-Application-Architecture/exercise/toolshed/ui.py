"""
ui.py - the Flet layer: two screens, their pieces, and App()
============================================================
    /               ToolsScreen   search, filter, the list, add a tool
    /tools/:code    ToolScreen    one tool: its loan, lend / return / renew, history

Every screen gets the ShedState from ShedContext and talks ONLY to it.
This file never imports the service, a repository, json or datetime.now:
if you find yourself wanting to, the thing you want belongs in the view
model (state.py) or the model (models.py).

The four TODO functions are plain functions: data and callbacks in,
controls out. No state, no rules. "Can this loan be renewed?" arrives
as `renew_problem`, worked out by the model, so the button and the
service always agree.

Example 07's inventory/ui/ is built the same way: borrow from it.
"""

from __future__ import annotations

from datetime import datetime

import flet as ft

from .models import Loan, Summary, Tool
from .state import ShedState, ToolRow, due_text

ShedContext = ft.create_context(None)

CATEGORY_ICONS = {
    "Power tools": ft.Icons.ELECTRIC_BOLT,
    "Hand tools": ft.Icons.HANDYMAN,
    "Electronics": ft.Icons.MEMORY,
    "Measuring": ft.Icons.STRAIGHTEN,
    "Garden": ft.Icons.GRASS,
}


def category_icon(category: str) -> ft.IconData:
    return CATEGORY_ICONS.get(category, ft.Icons.BUILD_OUTLINED)


def todo(text: str) -> ft.Control:
    """A red box that stands where a TODO's controls will go."""
    return ft.Container(padding=10, border_radius=8, border=ft.Border.all(1, ft.Colors.ERROR),
                        bgcolor=ft.Colors.ERROR_CONTAINER,
                        content=ft.Text(text, color=ft.Colors.ON_ERROR_CONTAINER, size=12))


# ---------------------------------------------------------------------------
# Part B: the pieces
# ---------------------------------------------------------------------------
def tool_tile(row: ToolRow, now: datetime, on_open) -> ft.Control:
    """TODO B1: one tool in the list. Tapping it calls on_open(row.tool.code).

        leading     the category's icon (category_icon) in a round SECONDARY_CONTAINER
        title       the tool's name;  subtitle  "DR-01 · Power tools"
        trailing    on the shelf: "Available" in PRIMARY
                    on loan: the member's name, and due_text() under it,
                    in ERROR if the loan is overdue (ask the loan: is_overdue(now))
    """
    return ft.ListTile(title=ft.Text(row.tool.name), subtitle=todo("TODO B1: tool_tile()"),
                       on_click=lambda e: on_open(row.tool.code))


def filter_bar(summary: Summary, show: str, on_show) -> ft.Control:
    """TODO B2: a SegmentedButton with three segments, values "all", "out", "overdue":

        "All 12"    "On loan 5"    "Overdue 1"       (the numbers come from summary)

    `show` is the selected one; choosing another calls on_show(value).
    """
    return todo("TODO B2: filter_bar()")


def loan_card(tool: Tool, loan: Loan | None, now: datetime, renew_problem: str | None,
              on_lend, on_return, on_renew) -> ft.Control:
    """TODO B3: a Card saying where the tool is, with what can be done about it.

        on the shelf:  the category icon, "On the shelf", and a "Lend" FilledButton -> on_lend()
        on loan:       "With Ana Lopez"
                       "Out Mon 8 Dec · due Mon 15 Dec"   (f"{d:%a %d %b}")
                       due_text(), in ERROR if overdue; "Renewed once" if loan.renewals
                       a "Return" FilledButton -> on_return()
                       a "Renew" OutlinedButton -> on_renew(), disabled when renew_problem
                       isn't None, with renew_problem shown as a small line under the buttons
    """
    return todo("TODO B3: loan_card()")


def lend_dialog(tool: Tool, member: str, error: str, members, on_member, on_lend, on_cancel) -> ft.AlertDialog:
    """TODO B4: an AlertDialog to lend `tool`.

        title     "Lend Cordless drill"
        content   a "Member" TextField showing `member`, with `error` under it (None when "";
                  error_max_lines=2 lets a long one wrap), autofocus; typing calls
                  on_member(text); Enter calls on_lend()
                  then a Chip for each of the first 6 `members` (people who borrowed before):
                  tapping one calls on_member(that name)
        actions   "Cancel" -> on_cancel(),  "Lend" (FilledButton) -> on_lend()
        on_dismiss -> on_cancel()   (tapping outside closes it: Module 11)
    """
    return ft.AlertDialog(title=ft.Text("TODO B4: lend_dialog()"), content=todo("TODO B4: lend_dialog()"),
                          actions=[ft.TextButton("Close", on_click=lambda e: on_cancel())],
                          on_dismiss=lambda e: on_cancel())


# ---------------------------------------------------------------------------
# Provided: the rest of the screens
# ---------------------------------------------------------------------------
def snack(text: str):
    ft.context.page.show_dialog(ft.SnackBar(ft.Text(text), behavior=ft.SnackBarBehavior.FLOATING))


def go(route: str):
    ft.context.page.navigate(route)


def loan_tile(loan: Loan, now: datetime) -> ft.Control:
    """One past (or current) loan in a tool's history."""
    if loan.is_open:
        when = f"Out {loan.out:%a %d %b} · {due_text(loan, now).lower()}"
    else:
        late = loan.days_late(now)
        when = f"{loan.out:%d %b} – {loan.returned:%d %b}" + (f" · {late} day{'s' if late > 1 else ''} late" if late else "")
    return ft.ListTile(
        dense=True,
        leading=ft.Icon(ft.Icons.OUTBOX if loan.is_open else ft.Icons.CHECK_CIRCLE_OUTLINE,
                        color=ft.Colors.PRIMARY if loan.is_open else ft.Colors.ON_SURFACE_VARIANT),
        title=ft.Text(loan.member),
        subtitle=ft.Text(when, size=12),
        trailing=ft.Text("renewed", size=11, color=ft.Colors.ON_SURFACE_VARIANT) if loan.renewals else None,
    )


def add_tool_dialog(fields: dict, errors: dict, on_field, on_save, on_cancel) -> ft.AlertDialog:
    def field(name, label, **kw):
        return ft.TextField(label=label, value=fields.get(name, ""), error=errors.get(name) or None, error_max_lines=2,
                            dense=True, on_change=lambda e: on_field(name, e.control.value),
                            on_submit=lambda e: on_save(), **kw)

    return ft.AlertDialog(
        title=ft.Text("New tool"),
        content=ft.Column(tight=True, width=320, spacing=12, controls=[
            field("code", "Code", hint_text="DR-03", autofocus=True, capitalization=ft.TextCapitalization.CHARACTERS),
            field("name", "Name"),
            field("category", "Category"),
            ft.Row(wrap=True, spacing=6, run_spacing=6, controls=[
                ft.Chip(label=ft.Text(c, size=12), selected=fields.get("category") == c, show_checkmark=False,
                        on_select=lambda e, c=c: on_field("category", c))
                for c in CATEGORY_ICONS
            ]),
            ft.Text(errors.get("form", ""), color=ft.Colors.ERROR, visible=bool(errors.get("form"))),
        ]),
        actions=[ft.TextButton("Cancel", on_click=lambda e: on_cancel()),
                 ft.FilledButton("Add", on_click=lambda e: on_save())],
        on_dismiss=lambda e: on_cancel(),
    )


def app_bar(state: ShedState, title: str, actions=()) -> ft.AppBar:
    """The title, today's date, and (with the demo clock) a +1 day button."""
    ahead = f"  (+{state.days_ahead} day{'s' if state.days_ahead != 1 else ''})" if state.days_ahead else ""
    return ft.AppBar(
        center_title=False,
        title=ft.Column(spacing=0, tight=True, controls=[
            ft.Text(title, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            ft.Text(f"{state.today:%a %d %b}{ahead}", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ]),
        actions=[*actions, *([ft.TextButton("+1 day", icon=ft.Icons.FAST_FORWARD, tooltip="Demo clock",
                                            on_click=lambda e: state.next_day())] if state.time_travel else [])],
    )


@ft.component
def ToolsScreen():
    state = ft.use_context(ShedContext)
    draft, set_draft = ft.use_state(None)          # None, or {field: text} while adding
    errors, set_errors = ft.use_state({})

    def open_add():
        set_errors({})
        set_draft({"code": "", "name": "", "category": ""})

    def change(name, value):
        set_draft(lambda d: {**d, name: value} if d else d)
        set_errors(lambda e: {k: v for k, v in e.items() if k not in (name, "form")})

    def save():
        outcome = state.add_tool(draft["code"], draft["name"], draft["category"])
        if outcome.ok:
            set_draft(None)
            snack(outcome.message)
        else:
            set_errors(outcome.errors)

    ft.use_dialog(add_tool_dialog(draft, errors, on_field=change, on_save=save,
                                  on_cancel=lambda: set_draft(None)) if draft is not None else None)

    empty = "Nothing matches." if state.query or state.show != "all" else "No tools yet. Press + to add one."
    return ft.View(
        route=ft.use_view_path(),
        padding=0,
        appbar=app_bar(state, "Tool shed"),
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD, tooltip="New tool",
                                                       on_click=lambda e: open_add()),
        controls=[ft.Column(expand=True, spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            ft.Container(padding=ft.Padding.only(left=12, right=12, top=8), content=ft.TextField(
                hint_text="Search tools", prefix_icon=ft.Icons.SEARCH, dense=True, value=state.query,
                border=ft.OutlineInputBorder(border_radius=24), on_change=lambda e: state.search(e.control.value))),
            ft.Container(padding=ft.Padding.symmetric(horizontal=12),
                         content=filter_bar(state.summary, state.show, state.choose)),
            ft.ListView(expand=True, padding=ft.Padding.only(bottom=80), controls=[
                tool_tile(row, state.today, on_open=lambda code: go(f"/tools/{code}")) for row in state.rows
            ] or [ft.Container(padding=24, content=ft.Text(empty, text_align=ft.TextAlign.CENTER,
                                                           color=ft.Colors.ON_SURFACE_VARIANT))]),
        ])],
    )


@ft.component
def ToolScreen():
    state = ft.use_context(ShedContext)
    code = ft.use_route_params().get("code", "")
    lending, set_lending = ft.use_state(None)      # None, or the member's name being typed
    error, set_error = ft.use_state("")

    tool = state.tool(code)
    loan = state.current_loan(code)
    now = state.today

    def show(outcome):
        if outcome.ok:
            snack(outcome.message)
        else:
            snack(" ".join(outcome.errors.values()))

    def lend():
        outcome = state.lend(code, lending)
        if outcome.ok:
            set_lending(None)
            snack(outcome.message)
        else:
            set_error(" ".join(outcome.errors.values()))

    def type_member(text):
        set_lending(text)
        set_error("")

    def open_lend():
        set_error("")
        set_lending("")

    ft.use_dialog(lend_dialog(tool, lending, error, state.members, on_member=type_member, on_lend=lend,
                              on_cancel=lambda: set_lending(None)) if lending is not None and tool else None)

    if tool is None:
        return ft.View(route=ft.use_view_path(), appbar=ft.AppBar(title=ft.Text(code or "Tool")), controls=[
            ft.Text(f"There's no tool {code}.", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.TextButton("All tools", on_click=lambda e: go("/")),
        ])

    history = state.history(code)
    return ft.View(
        route=ft.use_view_path(),
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=app_bar(state, tool.name),
        controls=[
            ft.Text(f"{tool.code} · {tool.category}", color=ft.Colors.ON_SURFACE_VARIANT),
            loan_card(tool, loan, now, state.renew_problem(loan) if loan else None,
                      on_lend=open_lend, on_return=lambda: show(state.give_back(code)),
                      on_renew=lambda: show(state.renew(code))),
            ft.Text("History", theme_style=ft.TextThemeStyle.TITLE_SMALL, color=ft.Colors.PRIMARY),
            *([loan_tile(item, now) for item in history]
              or [ft.Text("Never lent yet.", color=ft.Colors.ON_SURFACE_VARIANT)]),
        ],
    )


@ft.component
def NotFoundScreen():
    return ft.View(route=ft.use_view_path(), appbar=ft.AppBar(title=ft.Text("Not found")), controls=[
        ft.TextButton("All tools", on_click=lambda e: go("/"))])


ROUTES = [
    ft.Route(path="/", component=ToolsScreen, children=[
        ft.Route(path="tools/:code", component=ToolScreen),
    ]),
]


@ft.component
def App(state: ShedState):
    return ShedContext(state, lambda: ft.Router(ROUTES, not_found=NotFoundScreen, manage_views=True))
