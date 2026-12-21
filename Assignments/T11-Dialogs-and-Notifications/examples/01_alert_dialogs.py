"""
Example 01 - Alert Dialogs
==========================
A dialog stops everything and asks for attention. That's its power and
its cost, so use one only when the user must read or decide something
NOW. Its parts:

    ┌──────────────────────────────┐
    │  🗑  (icon, optional)         │
    │  Delete task?        title   │   a question, or what happened
    │  "Buy paper" will be content │   what it means; the consequences
    │  deleted for good.           │
    │          Cancel   [Delete]   │   actions: VERBS, the safe one first
    └──────────────────────────────┘

Show and close one from a handler:

    page = ft.context.page
    page.show_dialog(ft.AlertDialog(title=..., content=..., actions=[...]))
    page.pop_dialog()          # closes the dialog on top

modal=False (the default): tapping outside, or pressing Esc, closes it.
    Good for information: there's nothing to lose.
modal=True: only its buttons close it. Use it when the user must choose.

Keep action labels short. Three long labels don't fit side by side, so
Flutter stacks them, one under another; that's why Example 01's third
dialog says "Cancel" rather than "Keep editing".

on_dismiss fires EVERY time a dialog closes: a button that called
pop_dialog(), a tap outside, Esc. The log at the bottom shows it.

Run it:
    flet run examples/01_alert_dialogs.py
"""

from datetime import datetime

import flet as ft
from tasks import describe_due, priority_icon, sample_tasks

DANGER = ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR)


@ft.component
def App():
    page = ft.context.page
    now = datetime.now()
    tasks, set_tasks = ft.use_state(lambda: sample_tasks(now)[:5])
    log, set_log = ft.use_state(())

    def note(text):
        set_log(lambda current: (current + (f"{datetime.now():%H:%M:%S}  {text}",))[-5:])

    # ---- 1. Information: non-modal, one button --------------------------
    def show_about():
        page.show_dialog(
            ft.AlertDialog(
                icon=ft.Icon(ft.Icons.INFO_OUTLINE),
                title=ft.Text("About Tasks"),
                content=ft.Text("Version 1.0. Tap outside this box, or press OK, to close it."),
                actions=[ft.TextButton("OK", on_click=lambda e: page.pop_dialog())],
                on_dismiss=lambda e: note("About closed (on_dismiss)"),
            )
        )

    # ---- 2. Confirmation: modal, a destructive verb ----------------------
    def ask_delete(task):
        def delete(e):
            page.pop_dialog()
            set_tasks(lambda current: tuple(t for t in current if t.id != task.id))
            note(f"Deleted “{task.title}”")

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                icon=ft.Icon(ft.Icons.DELETE_OUTLINE, color=ft.Colors.ERROR),
                title=ft.Text("Delete task?"),
                content=ft.Text(f"“{task.title}” will be deleted. You can't undo this."),
                actions=[
                    ft.TextButton("Cancel", on_click=lambda e: (page.pop_dialog(), note("Delete cancelled"))),
                    ft.FilledButton("Delete", style=DANGER, on_click=delete),
                ],
            )
        )

    # ---- 3. Three ways out ------------------------------------------------
    def ask_leave():
        def choose(answer):
            page.pop_dialog()
            note(f"Leave the draft: {answer}")

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Save your draft?"),
                content=ft.Text("You've started a new task. Save it before you go?"),
                actions=[
                    ft.TextButton("Discard", on_click=lambda e: choose("discarded")),
                    ft.TextButton("Cancel", on_click=lambda e: choose("cancelled, still editing")),
                    ft.FilledButton("Save", on_click=lambda e: choose("saved")),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
        )

    rows = [
        ft.ListTile(
            leading=priority_icon(t),
            title=ft.Text(t.title),
            subtitle=ft.Text(describe_due(t.due, now)),
            trailing=ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Delete", on_click=lambda e, t=t: ask_delete(t)),
        )
        for t in tasks
    ]

    return ft.View(
        route="/",
        padding=0,
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(
            title=ft.Text("Tasks"),
            center_title=False,
            actions=[ft.IconButton(ft.Icons.INFO_OUTLINE, tooltip="About", on_click=show_about)],
        ),
        controls=[
            ft.ListView(expand=True, controls=rows or [ft.ListTile(title=ft.Text("No tasks left.", color=ft.Colors.ON_SURFACE_VARIANT))]),
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=16, vertical=8),
                content=ft.OutlinedButton("Leave the new-task form", icon=ft.Icons.LOGOUT, on_click=ask_leave),
            ),
            ft.Container(
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                padding=12,
                height=130,
                content=ft.Column(
                    spacing=2,
                    controls=[ft.Text("What happened", weight=ft.FontWeight.BOLD, size=12)]
                    + [ft.Text(line, size=12) for line in log],
                ),
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "Alert dialogs"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_PURPLE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
