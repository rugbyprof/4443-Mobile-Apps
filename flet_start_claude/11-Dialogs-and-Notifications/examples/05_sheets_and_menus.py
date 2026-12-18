"""
Example 05 - Bottom Sheets and Menus
====================================
Two quieter ways to offer choices than a dialog.

Bottom sheet: slides up from the bottom, where a thumb can reach it.
    ft.BottomSheet(content=..., show_drag_handle=True)
  * An ACTION SHEET lists what you can do to one thing (tap a task).
  * A sheet can hold a small FORM (the + button): quicker than a new
    screen, less in the way than a dialog.
  Drag it down, or tap above it, to close it. It's a dialog control, so
  page.show_dialog() and use_dialog() both work; here it's use_dialog(),
  so the form can update as you type (Example 02).

Menu: a short list that drops down from a button.
    ft.PopupMenuButton(items=[ft.PopupMenuItem("Edit", icon=..., on_click=...),
                              ft.PopupMenuItem(),            # a divider
                              ...])
  * The ⋮ on each row: the same actions as the action sheet. Menus suit
    a mouse; sheets suit a thumb. Many apps offer both.
  * PopupMenuItem(checked=True) shows a tick: good for "sort by".

Run it:
    flet run examples/05_sheets_and_menus.py
"""

from dataclasses import replace
from datetime import datetime

import flet as ft
from tasks import PRIORITIES, Task, describe_due, priority_icon, sample_tasks

SORTS = {
    "due": ("Due date", lambda t: (t.due is None, t.due or datetime.max)),
    "priority": ("Priority", lambda t: -PRIORITIES.index(t.priority)),
    "title": ("Title", lambda t: t.title.lower()),
}


@ft.component
def App():
    page = ft.context.page
    now = datetime.now()
    tasks, set_tasks = ft.use_state(lambda: sample_tasks(now)[:6])
    sort_by, set_sort_by = ft.use_state("due")
    acting_on, set_acting_on = ft.use_state(None)   # the task in the action sheet
    adding, set_adding = ft.use_state(False)        # the quick-add sheet
    title, set_title = ft.use_state("")
    priority, set_priority = ft.use_state("normal")

    def snack(text):
        page.show_dialog(ft.SnackBar(ft.Text(text)))

    # ---- actions (used by the sheet AND the menu) --------------------------
    def toggle_done(task):
        set_tasks(lambda current: tuple(replace(t, done=not t.done) if t.id == task.id else t for t in current))
        set_acting_on(None)

    def duplicate(task):
        set_tasks(lambda current: current + (replace(task, id=max(t.id for t in current) + 1, title=task.title + " (copy)"),))
        set_acting_on(None)
        snack(f"Duplicated “{task.title}”")

    def delete(task):
        set_tasks(lambda current: tuple(t for t in current if t.id != task.id))
        set_acting_on(None)
        snack(f"Deleted “{task.title}”")

    def add():
        if not title.strip():
            return
        set_tasks(lambda current: current + (Task(max((t.id for t in current), default=0) + 1, title.strip(), None, priority),))
        snack(f"Added “{title.strip()}”")
        set_title("")
        set_priority("normal")
        set_adding(False)

    # ---- the action sheet ---------------------------------------------------
    def sheet_action(icon, label, on_click, colour=None):
        return ft.ListTile(leading=ft.Icon(icon, color=colour), title=ft.Text(label, color=colour), on_click=on_click)

    ft.use_dialog(
        ft.BottomSheet(
            show_drag_handle=True,
            on_dismiss=lambda e: set_acting_on(None),
            content=ft.Column(
                tight=True,
                spacing=0,
                controls=[
                    ft.Container(
                        padding=ft.Padding.only(left=16, right=16, bottom=8),
                        content=ft.Text(acting_on.title, theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                    ),
                    sheet_action(
                        ft.Icons.REPLAY if acting_on.done else ft.Icons.CHECK_CIRCLE_OUTLINE,
                        "Mark not done" if acting_on.done else "Mark done",
                        lambda e: toggle_done(acting_on),
                    ),
                    sheet_action(ft.Icons.CONTENT_COPY, "Duplicate", lambda e: duplicate(acting_on)),
                    sheet_action(ft.Icons.DELETE_OUTLINE, "Delete", lambda e: delete(acting_on), ft.Colors.ERROR),
                    ft.Container(height=16),
                ],
            ),
        )
        if acting_on
        else None
    )

    # ---- the quick-add sheet: a small form ------------------------------------
    ft.use_dialog(
        ft.BottomSheet(
            show_drag_handle=True,
            on_dismiss=lambda e: set_adding(False),
            content=ft.Container(
                padding=ft.Padding.only(left=20, right=20, bottom=24),
                content=ft.Column(
                    tight=True,
                    spacing=12,
                    controls=[
                        ft.Text("New task", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                        ft.TextField(
                            label="What needs doing?",
                            value=title,
                            autofocus=True,
                            on_change=lambda e: set_title(e.control.value),
                            on_submit=add,
                        ),
                        ft.SegmentedButton(
                            selected=[priority],
                            show_selected_icon=False,
                            segments=[ft.Segment(value=p, label=ft.Text(p.title())) for p in PRIORITIES],
                            on_change=lambda e: set_priority(e.control.selected[0]),
                        ),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.END,
                            controls=[ft.FilledButton("Add", icon=ft.Icons.ADD, disabled=not title.strip(), on_click=add)],
                        ),
                    ],
                ),
            ),
        )
        if adding
        else None
    )

    # ---- the list, each row with a ⋮ menu ---------------------------------------
    def row(t):
        return ft.ListTile(
            leading=priority_icon(t),
            title=ft.Text(t.title, style=ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH) if t.done else None),
            subtitle=ft.Text("Done" if t.done else describe_due(t.due, now)),
            on_click=lambda e: set_acting_on(t),
            trailing=ft.PopupMenuButton(
                icon=ft.Icons.MORE_VERT,
                tooltip="More",
                items=[
                    ft.PopupMenuItem("Mark not done" if t.done else "Mark done", icon=ft.Icons.CHECK_CIRCLE_OUTLINE, on_click=lambda e: toggle_done(t)),
                    ft.PopupMenuItem("Duplicate", icon=ft.Icons.CONTENT_COPY, on_click=lambda e: duplicate(t)),
                    ft.PopupMenuItem(),  # divider
                    ft.PopupMenuItem("Delete", icon=ft.Icons.DELETE_OUTLINE, on_click=lambda e: delete(t)),
                ],
            ),
        )

    label, key = SORTS[sort_by]
    shown = sorted(tasks, key=key)

    return ft.View(
        route="/",
        padding=0,
        appbar=ft.AppBar(
            title=ft.Text("Tasks"),
            center_title=False,
            actions=[
                ft.PopupMenuButton(
                    icon=ft.Icons.SORT,
                    tooltip=f"Sorted by {label.lower()}",
                    items=[
                        ft.PopupMenuItem(name, checked=sort_by == value, on_click=lambda e, v=value: set_sort_by(v))
                        for value, (name, _) in SORTS.items()
                    ],
                ),
            ],
        ),
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD, tooltip="New task", on_click=lambda: set_adding(True)),
        controls=[ft.ListView(expand=True, controls=[row(t) for t in shown])],
    )


def main(page: ft.Page):
    page.title = "Sheets and menus"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_PURPLE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
