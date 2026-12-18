"""
Example 05 - System Notifications and Other Phone Services
==========================================================
Module 11 showed IN-APP messages: SnackBars, Banners, badges. They only
work while the user is looking at your app. A SYSTEM notification
(flet-notifications) appears in the phone's notification shade, or the
computer's notification centre, even when your app is in the background.

  NOTIFICATIONS
    request_permissions()    ask once, from a tap, after saying why
    show(id, title=, body=, payload=)
                             right now. The same id again REPLACES that notification
    schedule(id, when=timedelta(seconds=10), ...)
                             the SYSTEM delivers it later, even if your app has been
                             closed. Android, iOS, macOS, Windows only (not web, not Linux)
    on_tap                   the user tapped one: e.payload says which
    cancel_all()

  "Tell me when it's done" shows the most common use: start a long job,
  switch to another app, and get a notification when the job finishes.
  (Python must still be running for that: show() is called by YOUR code.)

  OTHER SERVICES (all in core Flet)
    HapticFeedback   little vibrations: light, medium, heavy, selection, vibrate
    Share            the system share sheet: text, links, files
    Clipboard        copy and paste text
    Wakelock         keep the screen on (a recipe, a map, a boarding pass)

Things to notice:
  * Nothing asks for notification permission at startup. The card says
    why, and the request happens when you press the button.
  * Scheduled notifications need nothing from your code later: try
    "In 10 seconds", then close the app.
  * In a browser, notifications need a secure page (https, or
    localhost: flet run --web counts).

Run it:
    flet run examples/05_notifications_and_services.py
    flet run --web examples/05_notifications_and_services.py
    flet run --android examples/05_notifications_and_services.py
"""

import asyncio
from datetime import datetime, timedelta

import flet as ft
import flet_notifications as ftn

from device import support

FAILED = object()                                         # what attempt() returns when a call raised


def section(title: str, subtitle: str, *controls) -> ft.Card:
    return ft.Card(content=ft.Container(padding=14, content=ft.Column(tight=True, spacing=8, controls=[
        ft.Column(tight=True, spacing=0, controls=[
            ft.Text(title, weight=ft.FontWeight.BOLD, size=16),
            ft.Text(subtitle, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ]),
        *controls,
    ])))


@ft.component
def App():
    page = ft.context.page
    s = support(page)
    can_schedule = not page.web and page.platform != ft.PagePlatform.LINUX

    log, set_log = ft.use_state([])                       # newest first
    allowed, set_allowed = ft.use_state(None)             # None: don't know yet
    job, set_job = ft.use_state(None)                     # None, or seconds left
    next_id = ft.use_ref(1)
    awake, set_awake = ft.use_state(False)

    def note(text: str):
        set_log(lambda old: [f"{datetime.now():%H:%M:%S}  {text}"] + old[:7])

    def tapped(e: ftn.NotificationEvent):
        note(f"Opened from a notification: payload={e.payload!r}")

    notifications = ft.use_ref(lambda: ftn.Notifications(on_tap=tapped)).current
    haptics = ft.use_ref(lambda: ft.HapticFeedback()).current
    share = ft.use_ref(lambda: ft.Share()).current
    clipboard = ft.use_ref(lambda: ft.Clipboard()).current
    wakelock = ft.use_ref(lambda: ft.Wakelock()).current

    async def check_enabled():
        try:
            set_allowed(await notifications.are_notifications_enabled())
        except Exception as ex:
            note(f"are_notifications_enabled: {type(ex).__name__}: {ex}")

    ft.use_effect(check_enabled, [])                       # checking never prompts

    async def attempt(name: str, job):
        """Run one service call. A refusal (no permission, not on this platform) is
        logged instead of crashing the handler, and FAILED comes back."""
        try:
            return await job
        except Exception as ex:
            note(f"{name}: {type(ex).__name__}: {ex}")
            return FAILED

    def new_id() -> int:
        next_id.current += 1
        return next_id.current

    async def ask(e):
        ok = await notifications.request_permissions()
        set_allowed(ok)
        note(f"request_permissions() -> {ok}")

    async def show_now(e):
        n = new_id()
        await notifications.show(n, title="Hello from Flet", body=f"Notification #{n}, sent {datetime.now():%H:%M:%S}",
                                 payload=f"hello:{n}")
        note(f"show({n}, ...)")

    async def replace_last(e):
        n = next_id.current
        await notifications.show(n, title="Hello again", body=f"#{n} was replaced at {datetime.now():%H:%M:%S}",
                                 payload=f"hello:{n}")
        note(f"show({n}, ...) again: same id, so it replaces #{n}")

    async def in_ten(e):
        n = new_id()
        await notifications.schedule(n, when=timedelta(seconds=10), title="Ten seconds later",
                                     body="The system delivered this one. Your app could be closed.",
                                     payload=f"scheduled:{n}")
        note(f"schedule({n}, when=10 s): close the app and wait")

    async def long_job(e):
        """A pretend upload. Switch to another app or tab while it runs."""
        for left in range(8, 0, -1):
            set_job(left)
            await asyncio.sleep(1)
        set_job(None)
        n = new_id()
        await notifications.show(n, title="Upload finished", body="All 8 photos are safe.", payload="upload:done")
        note("job finished -> show()")

    async def clear(e):
        await notifications.cancel_all()
        note("cancel_all()")

    async def buzz(e, kind: str):
        await attempt(kind, getattr(haptics, kind)())
        note(f"haptics.{kind}()" + ("" if s.haptics else "  (nothing happens on this client)"))

    async def share_text(e):
        result = await attempt("share_text", share.share_text("Meet me by the library at 3?", subject="Study group"))
        if result is not FAILED:
            note(f"share_text -> {result.status.name}")

    async def copy(e):
        if await attempt("clipboard.set", clipboard.set("33.87420° N, 98.52140° W")) is not FAILED:
            text = await attempt("clipboard.get", clipboard.get())
            if text is not FAILED:
                note(f"clipboard.set(...) then clipboard.get() -> {text!r}")

    async def keep_awake(on: bool):
        if await attempt("wakelock", wakelock.enable() if on else wakelock.disable()) is not FAILED:
            note(f"wakelock.{'enable' if on else 'disable'}()")
        set_awake(await attempt("wakelock.is_enabled", wakelock.is_enabled()) is True)

    permission_row = (
        ft.Row([ft.ProgressRing(width=16, height=16, stroke_width=2), ft.Text("Checking...")]) if allowed is None else
        ft.Row([ft.Icon(ft.Icons.NOTIFICATIONS_ACTIVE, color=ft.Colors.PRIMARY), ft.Text("Notifications allowed")]) if allowed else
        ft.Column(tight=True, controls=[
            ft.Text("This demo sends notifications when you press its buttons, and when a job finishes."),
            ft.FilledButton("Allow notifications", icon=ft.Icons.NOTIFICATIONS, on_click=ask),
        ])
    )

    return ft.View(
        route="/",
        appbar=ft.AppBar(title=ft.Text("Notifications & services"), center_title=False),
        scroll=ft.ScrollMode.AUTO, padding=12,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            section(
                "System notifications", "flet-notifications",
                permission_row,
                ft.Row(wrap=True, spacing=8, controls=[
                    ft.FilledButton("Show now", icon=ft.Icons.NOTIFICATIONS_OUTLINED, on_click=show_now, disabled=not allowed),
                    ft.OutlinedButton("Replace it", icon=ft.Icons.SWAP_HORIZ, on_click=replace_last, disabled=not allowed),
                    ft.OutlinedButton("In 10 seconds", icon=ft.Icons.SCHEDULE, on_click=in_ten,
                                      disabled=not allowed, visible=can_schedule),
                    ft.OutlinedButton("Clear all", icon=ft.Icons.CLEAR_ALL, on_click=clear, disabled=not allowed),
                ]),
                ft.Text("Scheduling isn't available in a browser or on Linux.", size=12,
                        color=ft.Colors.ON_SURFACE_VARIANT, visible=not can_schedule),
                ft.Divider(),
                ft.Text("Tell me when it's done", weight=ft.FontWeight.BOLD),
                ft.Row([
                    ft.FilledTonalButton("Start an 8-second job", icon=ft.Icons.CLOUD_UPLOAD, on_click=long_job,
                                         disabled=job is not None or not allowed),
                    ft.Text("" if job is None else f"{job} s left: switch to another app now",
                            color=ft.Colors.ON_SURFACE_VARIANT, expand=True),
                ]),
            ),
            section(
                "Haptic feedback", "HapticFeedback" + ("" if s.haptics else " · only a phone vibrates"),
                ft.Row(wrap=True, spacing=8, controls=[
                    ft.OutlinedButton(label, on_click=lambda e, k=kind: buzz(e, k))
                    for label, kind in [("Light", "light_impact"), ("Medium", "medium_impact"),
                                        ("Heavy", "heavy_impact"), ("Selection", "selection_click"),
                                        ("Vibrate", "vibrate")]
                ]),
            ),
            section(
                "Share, copy, stay awake", "Share · Clipboard · Wakelock",
                ft.Row(wrap=True, spacing=8, controls=[
                    ft.OutlinedButton("Share text", icon=ft.Icons.SHARE, on_click=share_text),
                    ft.OutlinedButton("Copy a location", icon=ft.Icons.COPY, on_click=copy),
                ]),
                ft.Switch(label="Keep the screen on", value=awake, on_change=lambda e: keep_awake(e.control.value)),
            ),
            ft.Container(
                padding=12, border_radius=8, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                content=ft.Column(tight=True, spacing=2, controls=[
                    ft.Text(line, font_family="monospace", size=12, selectable=True) for line in log
                ] or [ft.Text("Press a button.", size=12)]),
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "Notifications"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BROWN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
