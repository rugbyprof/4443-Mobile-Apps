"""
Example 03 - Wait for an Answer
===============================
In Example 01 the "what happens next" code lives inside the dialog's
button handlers. With two or three questions in a row, the logic ends up
spread across nested functions. It's easier to read if asking is ONE
line that waits for the answer:

    if await confirm(page, "Delete 3 completed tasks?", "Delete", danger=True):
        delete_them()

confirm() shows a dialog and waits. Its buttons put the answer into an
asyncio Future, and `await future` hands it back. Until then, the
handler is paused; the app keeps working (Flet runs it on the event
loop, Module 13).

    future = asyncio.get_running_loop().create_future()
    ...a button does:      future.set_result(True); page.pop_dialog()
    ...tapping outside:    on_dismiss sets the result to None (if not set)
    return await future

Three helpers, three kinds of question:
    confirm(...)   yes or no                          -> True / False
    choose(...)    one of a list                      -> the value / None
    ask_text(...)  type something                     -> the text / None
None means "cancelled". Always handle it: it's what a tap outside gives.

"Archive old tasks" asks two questions in a row, and still reads top
to bottom: choose the age, see how many, confirm, done.

Run it:
    flet run examples/03_await_an_answer.py
"""

import asyncio
from dataclasses import replace
from datetime import datetime, timedelta

import flet as ft
from tasks import describe_due, priority_icon, sample_tasks

DANGER = ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR)


# ===========================================================================
# The helpers: each shows a dialog and returns the answer
# ===========================================================================


def _answer(page, future, value):
    """Set the answer (once) and close the dialog."""
    if not future.done():
        future.set_result(value)
    page.pop_dialog()


def _cancelled(future):
    """on_dismiss: closed without an answer (tap outside, Esc)."""
    if not future.done():
        future.set_result(None)


async def confirm(page, question, yes="OK", *, details=None, danger=False) -> bool:
    future = asyncio.get_running_loop().create_future()
    page.show_dialog(
        ft.AlertDialog(
            modal=True,
            title=ft.Text(question),
            content=ft.Text(details) if details else None,
            actions=[
                ft.TextButton("Cancel", on_click=lambda e: _answer(page, future, False)),
                ft.FilledButton(yes, style=DANGER if danger else None, on_click=lambda e: _answer(page, future, True)),
            ],
            on_dismiss=lambda e: _cancelled(future),
        )
    )
    return bool(await future)


async def choose(page, title, options):
    """options: [(value, label, icon), ...]. Returns the value, or None."""
    future = asyncio.get_running_loop().create_future()
    page.show_dialog(
        ft.AlertDialog(
            title=ft.Text(title),
            content_padding=ft.Padding.symmetric(vertical=8),
            content=ft.Column(
                tight=True,
                spacing=0,
                controls=[
                    ft.ListTile(leading=ft.Icon(icon), title=ft.Text(label), on_click=lambda e, v=value: _answer(page, future, v))
                    for value, label, icon in options
                ],
            ),
            on_dismiss=lambda e: _cancelled(future),
        )
    )
    return await future


async def ask_text(page, title, label, value=""):
    future = asyncio.get_running_loop().create_future()
    field = ft.TextField(label=label, value=value, autofocus=True)

    def ok(e):
        if not (field.value or "").strip():
            field.error = "Type something, or press Cancel"
            field.update()  # this dialog isn't part of a component, so update it directly
            return
        _answer(page, future, field.value.strip())

    def typed(e):
        if field.error:  # clear the error as soon as they type
            field.error = None
            field.update()

    field.on_submit = ok
    field.on_change = typed
    page.show_dialog(
        ft.AlertDialog(
            modal=True,
            title=ft.Text(title),
            content=field,
            actions=[ft.TextButton("Cancel", on_click=lambda e: _answer(page, future, None)), ft.FilledButton("OK", on_click=ok)],
            on_dismiss=lambda e: _cancelled(future),
        )
    )
    return await future


# ===========================================================================
# The app
# ===========================================================================

AGES = [
    (timedelta(hours=1), "Due over an hour ago", ft.Icons.SCHEDULE),
    (timedelta(days=1), "Due over a day ago", ft.Icons.TODAY),
    (timedelta(days=7), "Due over a week ago", ft.Icons.DATE_RANGE),
]


@ft.component
def App():
    page = ft.context.page
    now = datetime.now()
    tasks, set_tasks = ft.use_state(lambda: tuple(replace(t, done=t.id in (2, 7)) for t in sample_tasks(now)))
    list_name, set_list_name = ft.use_state("My tasks")
    message, set_message = ft.use_state("")

    async def clear_completed():
        done = [t for t in tasks if t.done]
        if not done:
            set_message("Nothing completed yet.")
            return
        if await confirm(page, f"Delete {len(done)} completed task{'s' if len(done) != 1 else ''}?", "Delete",
                         details="They'll be gone for good.", danger=True):
            set_tasks(lambda current: tuple(t for t in current if not t.done))
            set_message(f"Deleted {len(done)}.")
        else:
            set_message("Kept them.")

    async def archive_old():
        age = await choose(page, "Archive tasks…", AGES)        # question 1
        if age is None:
            set_message("Archive cancelled.")
            return
        old = [t for t in tasks if t.due and t.due < now - age]
        if not old:
            set_message("Nothing that old.")
            return
        if not await confirm(page, f"Archive {len(old)} task{'s' if len(old) != 1 else ''}?", "Archive"):   # question 2
            set_message("Archive cancelled.")
            return
        ids = {t.id for t in old}
        set_tasks(lambda current: tuple(t for t in current if t.id not in ids))
        set_message(f"Archived: {', '.join(t.title for t in old)}.")

    async def rename():
        name = await ask_text(page, "Rename list", "List name", list_name)
        if name:
            set_list_name(name)
            set_message(f"Renamed to “{name}”.")

    def toggle(task):
        set_tasks(lambda current: tuple(replace(t, done=not t.done) if t.id == task.id else t for t in current))

    return ft.View(
        route="/",
        padding=0,
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(
            title=ft.Text(list_name),
            center_title=False,
            actions=[ft.IconButton(ft.Icons.DRIVE_FILE_RENAME_OUTLINE, tooltip="Rename list", on_click=rename)],
        ),
        controls=[
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=16, vertical=8),
                content=ft.Row(
                    wrap=True,
                    controls=[
                        ft.OutlinedButton("Clear completed", icon=ft.Icons.DELETE_SWEEP_OUTLINED, on_click=clear_completed),
                        ft.OutlinedButton("Archive old…", icon=ft.Icons.ARCHIVE_OUTLINED, on_click=archive_old),
                    ],
                ),
            ),
            ft.ListView(
                expand=True,
                controls=[
                    ft.ListTile(
                        leading=ft.Checkbox(value=t.done, on_change=lambda e, t=t: toggle(t)),
                        title=ft.Text(t.title, style=ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH) if t.done else None),
                        subtitle=ft.Text(describe_due(t.due, now)),
                        trailing=priority_icon(t),
                    )
                    for t in tasks
                ],
            ),
            ft.Container(
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                padding=ft.Padding.symmetric(horizontal=16, vertical=12),
                content=ft.Text(message or "Answers show up here.", color=ft.Colors.ON_SURFACE_VARIANT),
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "Wait for an answer"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_PURPLE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
