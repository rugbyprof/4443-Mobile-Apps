"""
Example 06 - Pickers and Progress Dialogs
=========================================
Two more kinds of dialog you'll use all the time.

Pickers: let the user CHOOSE a date or time instead of typing one.
    ft.DatePicker(value=..., first_date=..., last_date=..., on_change=...)
    ft.TimePicker(value=datetime.time(9, 0), on_change=...)
  They are dialog controls, so they open with use_dialog (or
  page.show_dialog) like any other. "Set due date" chains two of them:
  pick a day, and the time picker opens next.

  One state, picking = None / "date" / "time", says which is open.
  OK fires on_change; Cancel (or a tap outside) fires on_dismiss.

  Two traps, both handled here:
  * Move picking on in on_change. If it still says "time" after you
    chose a time, the next re-render opens the time picker AGAIN.
  * The DatePicker gives back a datetime in UTC: local midnight on the
    19th, written as UTC. West of Greenwich that's still the 19th; east
    of it, it's the evening of the 18th. Convert it to your time zone
    BEFORE taking the date:  e.control.value.astimezone().date()

Progress dialogs: for work the user has to wait for.
    modal=True              no closing it by tapping outside mid-job
    ft.ProgressRing()       "working...", no idea how long (sync)
    ft.ProgressBar(value=)  "3 of 7", when you can count the steps (export)
    Cancel                  must really STOP the work: keep the
                            asyncio task in a ref and call .cancel()

Run it:
    flet run examples/06_pickers_and_progress.py
"""

import asyncio
from datetime import datetime, time, timedelta

import flet as ft

EXPORT_COUNT = 7


def progress_dialog(job, on_cancel):
    """A plain function, not a component: use_dialog needs the dialog itself."""
    title, step, total = job
    if total is None:  # can't count the steps: a spinner
        body = ft.Row(spacing=16, controls=[ft.ProgressRing(width=28, height=28), ft.Text("Talking to the server…")])
    else:              # can count them: a bar that fills up
        body = ft.Column(
            tight=True,
            spacing=12,
            controls=[ft.ProgressBar(value=step / total), ft.Text(f"{step} of {total} done")],
        )
    return ft.AlertDialog(
        modal=True,
        title=ft.Text(title),
        content=body,
        actions=[ft.TextButton("Cancel", on_click=on_cancel)],
    )


@ft.component
def App():
    page = ft.context.page
    now = datetime.now()

    due, set_due = ft.use_state(None)                      # the chosen datetime
    picking, set_picking = ft.use_state(None)              # None, "date" or "time"
    day, set_day = ft.use_state(None)                      # step 1's answer

    job, set_job = ft.use_state(None)                      # (title, step, total) or None
    worker = ft.use_ref(None)                              # the running asyncio task

    def snack(text):
        page.show_dialog(ft.SnackBar(ft.Text(text)))

    # ---- step 1: the day ------------------------------------------------------
    def date_picked(e):
        set_day(e.control.value.astimezone().date())  # UTC -> your time zone (trap 2)
        set_picking("time")                           # on to step 2

    ft.use_dialog(
        ft.DatePicker(
            value=due if due and due > now else now,
            first_date=now,
            last_date=now + timedelta(days=365),
            help_text="Due on which day?",
            on_change=date_picked,
            on_dismiss=lambda e: set_picking(None),
        )
        if picking == "date"
        else None
    )

    # ---- step 2: the time -----------------------------------------------------
    def time_picked(e):
        set_picking(None)  # close it ourselves (trap 1)
        set_due(datetime.combine(day, e.control.value))

    ft.use_dialog(
        ft.TimePicker(
            value=due.time() if due else time(9, 0),
            help_text="Due at what time?",
            on_change=time_picked,
            on_dismiss=lambda e: set_picking(None),
        )
        if picking == "time"
        else None
    )

    # ---- long jobs --------------------------------------------------------------
    def start(title, total, seconds_per_step):
        async def work():
            try:
                for step in range(total or 1):
                    set_job((title, step, total))
                    await asyncio.sleep(seconds_per_step)
                if total:
                    set_job((title, total, total))  # let the bar reach the end
                    await asyncio.sleep(0.4)
                set_job(None)
                snack(f"{title}: done")
            except asyncio.CancelledError:
                set_job(None)
                snack(f"{title}: cancelled")
                raise  # let the task finish as "cancelled"

        set_job((title, 0, total))  # show the dialog straight away
        worker.current = asyncio.create_task(work())

    def cancel():
        if worker.current:
            worker.current.cancel()

    ft.use_dialog(progress_dialog(job, cancel) if job else None)

    # ---- the page -----------------------------------------------------------------
    def section(text):
        return ft.Text(text, theme_style=ft.TextThemeStyle.TITLE_SMALL, color=ft.Colors.PRIMARY)

    return ft.View(
        route="/",
        padding=20,
        spacing=12,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(title=ft.Text("Pickers and progress"), center_title=False),
        controls=[
            section("Due date"),
            ft.ListTile(
                content_padding=0,
                leading=ft.Icon(ft.Icons.EVENT),
                title=ft.Text("Submit the lab report"),
                subtitle=ft.Text(f"{due:%A %d %B, %H:%M}" if due else "No due date"),
            ),
            ft.Row(
                controls=[
                    ft.OutlinedButton("Set due date", icon=ft.Icons.EDIT_CALENDAR, on_click=lambda: set_picking("date")),
                    ft.TextButton("Clear", disabled=due is None, on_click=lambda: set_due(None)),
                ]
            ),
            ft.Divider(height=24),
            section("Long jobs"),
            ft.Text("Both dialogs are modal: tapping outside does nothing. Cancel stops the work."),
            ft.FilledTonalButton("Sync now", icon=ft.Icons.SYNC, on_click=lambda: start("Syncing", None, 3)),
            ft.FilledTonalButton(
                f"Export {EXPORT_COUNT} tasks",
                icon=ft.Icons.DOWNLOAD,
                on_click=lambda: start("Exporting", EXPORT_COUNT, 0.6),
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "Pickers and progress"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_PURPLE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
