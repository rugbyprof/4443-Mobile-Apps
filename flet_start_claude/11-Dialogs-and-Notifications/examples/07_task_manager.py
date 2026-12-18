"""
Example 07 - Practical: Task Manager
====================================
Everything from this module in one app, each piece doing the job it's
best at:

    Bottom sheet     the add / edit form (tap a task, or +)
    Pickers          the due date and time, inside that sheet
    Menu (⋮)         Edit / Delete on each row; Clear completed
    SnackBar + Undo  after Delete, and after "Mark done" on the banner
    Awaited confirm  "Clear completed?" (Example 03's helper)
    Banner           "N tasks are overdue": stays until you act
    Reminder         a SnackBar 15 min before a task is due, with Snooze
    Inbox + Badge    every reminder is ALSO kept in the inbox (the bell),
                     because a SnackBar can be replaced or missed

Reminders vs the banner: a reminder says "coming up soon" (once per
task, unless you snooze it); the banner says "already late".

THE DEMO CLOCK. Waiting 15 minutes for a reminder makes a dull demo, so
the strip under the app bar shows the app's clock and a "+15 min"
button that moves it forward. Press it once: "Book a study room" is
now due in 5 minutes and its reminder fires. Press it again: it's late,
and the banner says so. A real app would use the real clock only.

The clock also ticks by itself (every 30 s), so due times stay fresh.
That's an async use_effect: a loop that sleeps and bumps a counter.
Module 13 is all about work like that.

Run it:
    flet run examples/07_task_manager.py
"""

import asyncio
from dataclasses import dataclass, replace
from datetime import datetime, time, timedelta

import flet as ft
from tasks import PRIORITIES, Task, describe_due, priority_icon, sample_tasks

REMIND_BEFORE = timedelta(minutes=15)
SNOOZE = timedelta(minutes=5)
TICK_SECONDS = 30
INBOX_SHOWN = 8  # newest first; older ones aren't shown
DANGER = ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR)


@dataclass(frozen=True)
class Note:
    """One entry in the notification inbox."""

    text: str
    at: datetime
    read: bool = False


# ===========================================================================
# Plain functions: the rules, with no Flet in them
# ===========================================================================


def is_overdue(task: Task, now: datetime) -> bool:
    return not task.done and task.due is not None and task.due < now


def needs_reminder(task: Task, now: datetime, quiet_until: dict) -> bool:
    """Due within REMIND_BEFORE, not late yet, and not reminded/snoozed."""
    if task.done or task.due is None:
        return False
    in_window = task.due - REMIND_BEFORE <= now < task.due
    return in_window and now >= quiet_until.get(task.id, datetime.min)


def in_order(tasks):
    """Soonest first; no due date last."""
    return sorted(tasks, key=lambda t: (t.due is None, t.due or datetime.max))


def overdue_text(late):
    if len(late) == 1:
        return f"“{late[0].title}” is overdue."
    return f"{len(late)} tasks are overdue."


# ===========================================================================
# Example 03's awaited confirm()
# ===========================================================================


async def confirm(page, question, yes="OK", *, details=None, danger=False) -> bool:
    future = asyncio.get_running_loop().create_future()

    def answer(value):
        if not future.done():
            future.set_result(value)
        page.pop_dialog()

    def dismissed(e):
        if not future.done():
            future.set_result(None)

    page.show_dialog(
        ft.AlertDialog(
            modal=True,
            title=ft.Text(question),
            content=ft.Text(details) if details else None,
            actions=[
                ft.TextButton("Cancel", on_click=lambda e: answer(False)),
                ft.FilledButton(yes, style=DANGER if danger else None, on_click=lambda e: answer(True)),
            ],
            on_dismiss=dismissed,
        )
    )
    return bool(await future)


# ===========================================================================
# Dialog builders: plain functions (use_dialog needs the dialog itself)
# ===========================================================================


def form_sheet(is_new, title, priority, due, now, on_title, on_priority, on_pick, on_clear_due, on_save, on_dismiss):
    ok = bool(title.strip())
    return ft.BottomSheet(
        show_drag_handle=True,
        on_dismiss=on_dismiss,
        content=ft.Container(
            padding=ft.Padding.only(left=20, right=20, bottom=24),
            content=ft.Column(
                tight=True,
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Text("New task" if is_new else "Edit task", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                    ft.TextField(
                        label="What needs doing?",
                        value=title,
                        autofocus=is_new,
                        max_length=60,
                        on_change=lambda e: on_title(e.control.value),
                        on_submit=lambda e: on_save() if ok else None,
                    ),
                    ft.SegmentedButton(
                        selected=[priority],
                        show_selected_icon=False,
                        segments=[ft.Segment(value=p, label=ft.Text(p.title())) for p in PRIORITIES],
                        on_change=lambda e: on_priority(e.control.selected[0]),
                    ),
                    ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.EVENT, color=ft.Colors.ON_SURFACE_VARIANT),
                            ft.Text(
                                f"{due:%a %d %b, %H:%M}" if due else "No due date",
                                expand=True,
                                color=ft.Colors.ERROR if due and due < now else None,
                            ),
                            ft.IconButton(ft.Icons.EDIT_CALENDAR, tooltip="Pick a date", on_click=lambda: on_pick("date")),
                            ft.IconButton(ft.Icons.SCHEDULE, tooltip="Pick a time", disabled=due is None, on_click=lambda: on_pick("time")),
                            ft.IconButton(ft.Icons.CLEAR, tooltip="No due date", disabled=due is None, on_click=on_clear_due),
                        ]
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.END,
                        controls=[ft.FilledButton("Add" if is_new else "Save", disabled=not ok, on_click=on_save)],
                    ),
                ],
            ),
        ),
    )


def inbox_sheet(notes, now, on_clear, on_dismiss):
    if notes:
        body = [
            ft.ListTile(
                leading=ft.Icon(ft.Icons.NOTIFICATIONS_ACTIVE if not n.read else ft.Icons.NOTIFICATIONS_NONE, color=ft.Colors.PRIMARY if not n.read else None),
                title=ft.Text(n.text, weight=ft.FontWeight.BOLD if not n.read else None),
                subtitle=ft.Text(f"{n.at:%H:%M}"),
            )
            for n in notes[:INBOX_SHOWN]
        ]
    else:
        body = [ft.Container(padding=24, content=ft.Text("No notifications.", color=ft.Colors.ON_SURFACE_VARIANT))]
    return ft.BottomSheet(
        show_drag_handle=True,
        on_dismiss=on_dismiss,
        content=ft.Column(
            tight=True,
            spacing=0,
            controls=[
                ft.Container(
                    padding=ft.Padding.only(left=16, right=8),
                    content=ft.Row(
                        controls=[
                            ft.Text("Notifications", theme_style=ft.TextThemeStyle.TITLE_MEDIUM, expand=True),
                            ft.TextButton("Clear all", disabled=not notes, on_click=on_clear),
                        ]
                    ),
                ),
                *body,
                ft.Container(height=16),
            ],
        ),
    )


# ===========================================================================
# The app
# ===========================================================================


@ft.component
def TaskRow(task: Task, now: datetime, on_toggle, on_edit, on_delete):
    late = is_overdue(task, now)
    return ft.ListTile(
        leading=ft.Checkbox(value=task.done, on_change=lambda e: on_toggle(task)),
        title=ft.Text(
            task.title,
            style=ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH) if task.done else None,
            color=ft.Colors.ON_SURFACE_VARIANT if task.done else None,
        ),
        subtitle=ft.Row(
            spacing=6,
            controls=[
                priority_icon(task),
                ft.Text(
                    "Done" if task.done else describe_due(task.due, now),
                    color=ft.Colors.ERROR if late else None,
                    weight=ft.FontWeight.BOLD if late else None,
                ),
            ],
        ),
        on_click=lambda e: on_edit(task),
        trailing=ft.PopupMenuButton(
            icon=ft.Icons.MORE_VERT,
            tooltip="More",
            items=[
                ft.PopupMenuItem("Edit", icon=ft.Icons.EDIT_OUTLINED, on_click=lambda e: on_edit(task)),
                ft.PopupMenuItem(),
                ft.PopupMenuItem("Delete", icon=ft.Icons.DELETE_OUTLINE, on_click=lambda e: on_delete(task)),
            ],
        ),
    )


@ft.component
def App():
    page = ft.context.page

    # ---- the clock ---------------------------------------------------------
    started = ft.use_ref(lambda: datetime.now().replace(second=0, microsecond=0)).current
    skipped, set_skipped = ft.use_state(0)      # demo: minutes moved forward
    _, set_tick = ft.use_state(0)               # bumped every TICK_SECONDS

    async def tick():
        while True:
            await asyncio.sleep(TICK_SECONDS)
            set_tick(lambda n: n + 1)

    ft.use_effect(tick, [])
    now = datetime.now() + timedelta(minutes=skipped)

    # ---- the data ------------------------------------------------------------
    tasks, set_tasks = ft.use_state(lambda: sample_tasks(started))
    showing, set_showing = ft.use_state("todo")          # "todo" or "done"
    notes, set_notes = ft.use_state(())                  # the inbox, newest first
    quiet_until, set_quiet_until = ft.use_state({})      # task id -> no reminder before
    hidden_late, set_hidden_late = ft.use_state(frozenset())  # banner dismissed for these

    # ---- dialogs as state ---------------------------------------------------------
    editing, set_editing = ft.use_state(None)    # None, "new" or the Task
    draft_title, set_draft_title = ft.use_state("")
    draft_priority, set_draft_priority = ft.use_state("normal")
    draft_due, set_draft_due = ft.use_state(None)
    picking, set_picking = ft.use_state(None)    # None, "date" or "time"
    draft_day, set_draft_day = ft.use_state(None)
    inbox_open, set_inbox_open = ft.use_state(False)

    def snack(text, action=None, on_action=None, duration=4000):
        page.show_dialog(ft.SnackBar(ft.Text(text), action=action, on_action=on_action, duration=duration))

    # ---- actions -----------------------------------------------------------------
    def toggle(task):
        set_tasks(lambda cur: tuple(replace(t, done=not t.done) if t.id == task.id else t for t in cur))

    def delete(task):
        set_tasks(lambda cur: tuple(t for t in cur if t.id != task.id))
        snack(f"Deleted “{task.title}”", "Undo", lambda e: set_tasks(lambda cur: cur + (task,)))

    def open_form(task):
        set_draft_title("" if task == "new" else task.title)
        set_draft_priority("normal" if task == "new" else task.priority)
        set_draft_due(None if task == "new" else task.due)
        set_editing(task)

    def save():
        title = draft_title.strip()
        if editing == "new":
            new = Task(max((t.id for t in tasks), default=0) + 1, title, draft_due, draft_priority)
            set_tasks(lambda cur: cur + (new,))
            snack(f"Added “{title}”")
        else:
            changed = replace(editing, title=title, priority=draft_priority, due=draft_due)
            set_tasks(lambda cur: tuple(changed if t.id == changed.id else t for t in cur))
            if changed.due != editing.due:  # a new due time earns a new reminder
                set_quiet_until(lambda q: {k: v for k, v in q.items() if k != changed.id})
        set_editing(None)

    async def clear_completed():
        done = [t for t in tasks if t.done]
        if not done:
            snack("Nothing to clear.")
            return
        noun = "task" if len(done) == 1 else "tasks"
        if await confirm(page, f"Clear {len(done)} completed {noun}?", "Clear", details="You can't undo this.", danger=True):
            set_tasks(lambda cur: tuple(t for t in cur if not t.done))
            snack(f"Cleared {len(done)} {noun}.")

    def mark_done(late):
        ids = {t.id for t in late}
        set_tasks(lambda cur: tuple(replace(t, done=True) if t.id in ids else t for t in cur))

        def undo(e):
            set_tasks(lambda cur: tuple(replace(t, done=False) if t.id in ids else t for t in cur))
            # The banner's on_dismiss ran when it closed (it runs on EVERY close),
            # so these tasks are in hidden_late. Undo should bring the banner back.
            set_hidden_late(lambda hidden: hidden - ids)

        snack(f"Marked {len(ids)} done", "Undo", undo)

    def snooze(task):
        set_quiet_until(lambda q: {**q, task.id: now + SNOOZE})
        snack(f"Snoozed “{task.title}” for {SNOOZE.seconds // 60} min")

    # ---- reminders: an effect that runs when the minute or the tasks change --------
    minute = now.replace(second=0, microsecond=0)

    def check_reminders():
        coming = [t for t in in_order(tasks) if needs_reminder(t, now, quiet_until)]
        if not coming:
            return
        set_quiet_until(lambda q: {**q, **{t.id: datetime.max for t in coming}})
        set_notes(lambda cur: tuple(Note(f"“{t.title}” {describe_due(t.due, now).lower()}", now) for t in coming) + cur)
        first = coming[0]
        more = f" (+{len(coming) - 1} more)" if len(coming) > 1 else ""
        snack(
            f"Reminder: “{first.title}” {describe_due(first.due, now).lower()}{more}",
            "Snooze",
            lambda e: snooze(first),
            duration=8000,
        )

    ft.use_effect(check_reminders, [minute, tasks, quiet_until])

    # ---- the dialogs ------------------------------------------------------------------
    late = [t for t in in_order(tasks) if is_overdue(t, now)]
    late_ids = frozenset(t.id for t in late)
    show_banner = bool(late_ids - hidden_late)  # something late that wasn't dismissed

    ft.use_dialog(
        ft.Banner(
            leading=ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color=ft.Colors.ERROR),
            content=ft.Text(overdue_text(late)),
            actions=[
                ft.TextButton("Dismiss", on_click=lambda: set_hidden_late(late_ids)),
                ft.TextButton("Mark done", on_click=lambda: mark_done(late)),
            ],
            on_dismiss=lambda e: set_hidden_late(late_ids),
        )
        if show_banner
        else None
    )

    ft.use_dialog(
        form_sheet(
            editing == "new",
            draft_title,
            draft_priority,
            draft_due,
            now,
            on_title=set_draft_title,
            on_priority=set_draft_priority,
            on_pick=set_picking,
            on_clear_due=lambda: set_draft_due(None),
            on_save=save,
            on_dismiss=lambda e: set_editing(None),
        )
        if editing
        else None
    )

    def date_picked(e):
        set_draft_day(e.control.value.astimezone().date())  # UTC -> local (Example 06)
        set_picking("time")

    ft.use_dialog(
        ft.DatePicker(
            value=draft_due if draft_due and draft_due > now else now,
            first_date=now,
            last_date=now + timedelta(days=365),
            on_change=date_picked,
            on_dismiss=lambda e: set_picking(None),
        )
        if picking == "date"
        else None
    )

    def time_picked(e):
        set_picking(None)
        day = draft_day or (draft_due or now).date()
        set_draft_due(datetime.combine(day, e.control.value))
        set_draft_day(None)

    ft.use_dialog(
        ft.TimePicker(
            value=draft_due.time() if draft_due else time(9, 0),
            on_change=time_picked,
            on_dismiss=lambda e: (set_picking(None), set_draft_day(None)),
        )
        if picking == "time"
        else None
    )

    def close_inbox(e):
        set_inbox_open(False)
        set_notes(lambda cur: tuple(replace(n, read=True) for n in cur))

    ft.use_dialog(inbox_sheet(notes, now, on_clear=lambda: set_notes(()), on_dismiss=close_inbox) if inbox_open else None)

    # ---- the page --------------------------------------------------------------------
    unread = sum(not n.read for n in notes)
    todo = [t for t in in_order(tasks) if not t.done]
    done = [t for t in tasks if t.done]
    shown = todo if showing == "todo" else done

    def row(t):
        return TaskRow(t, now, on_toggle=toggle, on_edit=open_form, on_delete=delete, key=t.id)

    if shown:
        body = ft.ListView(expand=True, controls=[row(t) for t in shown])
    else:
        body = ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            content=ft.Text(
                "Nothing to do. Enjoy it." if showing == "todo" else "Nothing done yet.",
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
        )

    return ft.View(
        route="/",
        padding=0,
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(
            title=ft.Text("Tasks"),
            center_title=False,
            actions=[
                ft.IconButton(
                    icon=ft.Icon(ft.Icons.NOTIFICATIONS_OUTLINED, badge=ft.Badge(label=str(unread)) if unread else None),
                    tooltip=f"Notifications ({unread} new)" if unread else "Notifications",
                    on_click=lambda: set_inbox_open(True),
                ),
                ft.PopupMenuButton(
                    icon=ft.Icons.MORE_VERT,
                    items=[ft.PopupMenuItem("Clear completed", icon=ft.Icons.CLEANING_SERVICES_OUTLINED, on_click=clear_completed)],
                ),
            ],
        ),
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD, tooltip="New task", on_click=lambda: open_form("new")),
        controls=[
            # the demo clock
            ft.Container(
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                padding=ft.Padding.only(left=16, right=8),
                content=ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.SCHEDULE, size=18, color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text(
                            f"{now:%H:%M}" + (f"  (demo clock, +{skipped} min)" if skipped else ""),
                            expand=True,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                        ft.TextButton("+15 min", icon=ft.Icons.FAST_FORWARD, on_click=lambda: set_skipped(skipped + 15)),
                    ]
                ),
            ),
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=16, vertical=8),
                content=ft.SegmentedButton(
                    selected=[showing],
                    show_selected_icon=False,
                    segments=[
                        ft.Segment(value="todo", label=ft.Text(f"To do ({len(todo)})")),
                        ft.Segment(value="done", label=ft.Text(f"Done ({len(done)})")),
                    ],
                    on_change=lambda e: set_showing(e.control.selected[0]),
                ),
            ),
            body,
        ],
    )


def main(page: ft.Page):
    page.title = "Task manager"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_PURPLE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
