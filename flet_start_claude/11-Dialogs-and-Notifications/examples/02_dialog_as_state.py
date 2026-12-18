"""
Example 02 - A Dialog Is State
==============================
Example 01 showed dialogs from handlers: "show this now". The component
way says WHEN a dialog is open, the same way it says everything else:

    editing, set_editing = ft.use_state(None)        # the task being edited, or None
    ft.use_dialog(ft.AlertDialog(...) if editing else None)

use_dialog() shows the dialog while you pass it one, and closes it when
you pass None. Opening is set_editing(task); closing is set_editing(None).

Why bother?
  * The dialog re-renders with the component. Type in the title box and
    the error message and the Save button update as you type. A dialog
    from page.show_dialog() is drawn once, when it opens.
  * It can open because of DATA, not only because of a tap.
  * One place says what's on screen, dialogs included.

The trap
    A non-modal dialog closes when the user taps outside it. The dialog
    is gone, but your state still says it's open, so the button that
    sets it to "open" again changes nothing, and nothing appears. Fix:
        on_dismiss=lambda e: set_showing(False)
    Turn the switch off, open Tips, tap outside, then try to open it again.

Run it:
    flet run examples/02_dialog_as_state.py
"""

from dataclasses import replace
from datetime import datetime

import flet as ft
from tasks import PRIORITIES, describe_due, priority_icon, sample_tasks


@ft.component
def App():
    now = datetime.now()
    tasks, set_tasks = ft.use_state(lambda: sample_tasks(now)[:5])
    editing, set_editing = ft.use_state(None)          # a Task, or None
    title, set_title = ft.use_state("")                # the dialog's draft
    priority, set_priority = ft.use_state("normal")
    showing_tips, set_showing_tips = ft.use_state(False)
    reset_on_dismiss, set_reset_on_dismiss = ft.use_state(True)

    def start_edit(task):
        set_title(task.title)
        set_priority(task.priority)
        set_editing(task)

    error = None
    if not title.strip():
        error = "A task needs a title"
    elif len(title.strip()) > 40:
        error = f"Too long: {len(title.strip())}/40"

    def save():
        if error:
            return
        set_tasks(lambda current: tuple(replace(t, title=title.strip(), priority=priority) if t.id == editing.id else t for t in current))
        set_editing(None)

    # ---- the edit dialog: open while `editing` is a task -----------------
    ft.use_dialog(
        ft.AlertDialog(
            modal=True,
            title=ft.Text("Edit task"),
            content=ft.Column(
                tight=True,
                width=320,
                controls=[
                    ft.TextField(
                        label="Title",
                        value=title,
                        autofocus=True,
                        error=error,
                        on_change=lambda e: set_title(e.control.value),
                        on_submit=save,
                    ),
                    ft.Text("Priority", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.SegmentedButton(
                        selected=[priority],
                        show_selected_icon=False,
                        segments=[ft.Segment(value=p, label=ft.Text(p.title())) for p in PRIORITIES],
                        on_change=lambda e: set_priority(e.control.selected[0]),
                    ),
                ],
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda: set_editing(None)),
                ft.FilledButton("Save", disabled=error is not None, on_click=save),
            ],
        )
        if editing
        else None
    )

    # ---- the tips dialog: non-modal, so a tap outside closes it ----------
    ft.use_dialog(
        ft.AlertDialog(
            title=ft.Text("Tips"),
            content=ft.Text("Tap a task to edit it. Tap outside this box to close it."),
            on_dismiss=(lambda e: set_showing_tips(False)) if reset_on_dismiss else None,
        )
        if showing_tips
        else None
    )

    return ft.View(
        route="/",
        padding=0,
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(
            title=ft.Text("Tasks"),
            center_title=False,
            actions=[ft.IconButton(ft.Icons.LIGHTBULB_OUTLINE, tooltip="Tips", on_click=lambda: set_showing_tips(True))],
        ),
        controls=[
            ft.ListView(
                expand=True,
                controls=[
                    ft.ListTile(
                        leading=priority_icon(t),
                        title=ft.Text(t.title),
                        subtitle=ft.Text(describe_due(t.due, now)),
                        trailing=ft.Icon(ft.Icons.EDIT_OUTLINED, size=18),
                        on_click=lambda e, t=t: start_edit(t),
                    )
                    for t in tasks
                ],
            ),
            ft.Container(
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                padding=12,
                content=ft.Column(
                    spacing=4,
                    controls=[
                        ft.Switch(
                            label="Tips: reset state in on_dismiss",
                            value=reset_on_dismiss,
                            on_change=lambda e: set_reset_on_dismiss(e.control.value),
                        ),
                        ft.Text(
                            f"showing_tips = {showing_tips}",
                            color=ft.Colors.ERROR if showing_tips and not reset_on_dismiss else ft.Colors.ON_SURFACE_VARIANT,
                        ),
                        ft.TextButton("Reset showing_tips to False", on_click=lambda: set_showing_tips(False)),
                    ],
                ),
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "A dialog is state"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_PURPLE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
