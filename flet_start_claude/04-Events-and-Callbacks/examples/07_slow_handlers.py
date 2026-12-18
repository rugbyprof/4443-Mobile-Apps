"""
Example 07 - Slow Handlers: Don't Freeze the App
================================================
A handler should finish quickly. While a normal (def) handler runs, Flet
can't send anything to the screen, so a slow handler FREEZES the app:

    def slow(e):
        status.value = "Working..."
        page.update()          # you'd expect to see this...
        time.sleep(3)          # ...but nothing reaches the screen until
        status.value = "Done"  #    the handler returns
        page.update()

The fix: make the handler `async def` and wait with `await asyncio.sleep()`.
While it waits, Flet carries on: updates go out, other events run.

    async def slow(e):
        status.value = "Working..."
        page.update()          # shown immediately
        await asyncio.sleep(3)
        ...

Here asyncio.sleep stands in for slow work such as a download. Module 13
covers async properly; for now, remember: never time.sleep() in a handler.

Also shown: disable a button while its work runs, so an impatient
double-tap can't start the job twice.

Run it, press a "work" button, then immediately tap "Tap me":
    flet run examples/07_slow_handlers.py
"""

import asyncio
import time

import flet as ft

STEPS = 10
STEP_SECONDS = 0.3


def main(page: ft.Page):
    page.title = "Slow Handlers"
    page.padding = 16
    page.spacing = 12
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    if not page.web:
        page.window.width = 420
        page.window.height = 760

    status = ft.Text("Idle", size=18, weight=ft.FontWeight.W_500)
    progress = ft.ProgressBar(value=0)

    # ---- A quick handler, to test whether the app is responsive -----------------
    taps = 0
    taps_text = ft.Text("Taps: 0")

    def tap_me(e):
        nonlocal taps
        taps += 1
        taps_text.value = f"Taps: {taps}"
        page.update()

    # ---- BAD: a slow normal handler ------------------------------------------------
    def freeze(e):
        status.value = "Working (blocking)..."  # never seen
        page.update()
        for step in range(1, STEPS + 1):
            time.sleep(STEP_SECONDS)  # blocks: no updates, no other events
            progress.value = step / STEPS
            page.update()
        status.value = "Done (blocking). Did you see any progress?"
        page.update()

    # ---- GOOD: an async handler that disables its button while busy ------------------
    async def work(e):
        work_button.disabled = True  # no double starts
        status.value = "Working (async)..."
        progress.value = 0
        page.update()
        for step in range(1, STEPS + 1):
            await asyncio.sleep(STEP_SECONDS)  # waits WITHOUT blocking
            progress.value = step / STEPS
            page.update()
        status.value = "Done (async)."
        work_button.disabled = False
        page.update()

    freeze_button = ft.OutlinedButton("Work: time.sleep (freezes)", icon=ft.Icons.AC_UNIT, on_click=freeze)
    work_button = ft.FilledButton("Work: async (smooth)", icon=ft.Icons.BOLT, on_click=work)

    page.appbar = ft.AppBar(title=ft.Text("Slow Handlers"))
    page.add(
        status,
        progress,
        freeze_button,
        work_button,
        ft.Divider(),
        ft.Text("While a job runs, tap this. Does the count change straight away?"),
        ft.Row([ft.Button("Tap me", icon=ft.Icons.TOUCH_APP, on_click=tap_me), taps_text]),
    )


if __name__ == "__main__":
    ft.run(main)
