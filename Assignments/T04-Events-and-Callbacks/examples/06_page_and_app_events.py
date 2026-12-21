"""
Example 06 - Page and App Events
================================
Not every event comes from a control. The page and the app have their own:

    page.on_resize                       window resized / phone rotated
                                         e.width, e.height
    page.on_platform_brightness_change   the phone switched light/dark mode
                                         page.platform_brightness
    page.on_app_lifecycle_state_change   the app was hidden, paused, resumed...
                                         e.state (ft.AppLifecycleState)
    page.on_disconnect / page.on_close   a web user left (see Module 01)

Lifecycle events matter on phones: users switch apps all the time. Pause
games and timers on HIDE/PAUSE, refresh data on RESUME.

Run it, then: resize the window, switch your computer or phone between
light and dark mode, and switch to another app and back.
    flet run examples/06_page_and_app_events.py
    flet run --android examples/06_page_and_app_events.py   # best on a phone
"""

from datetime import datetime

import flet as ft


def main(page: ft.Page):
    page.title = "Page and App Events"
    page.padding = 16
    page.spacing = 12
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    page.scroll = ft.ScrollMode.AUTO
    page.theme_mode = ft.ThemeMode.SYSTEM  # follow the phone's light/dark setting
    if not page.web:
        page.window.width = 420
        page.window.height = 820

    # ---- Readouts ---------------------------------------------------------------
    size_text = ft.Text(size=28, weight=ft.FontWeight.BOLD)
    orientation_icon = ft.Icon(ft.Icons.STAY_CURRENT_PORTRAIT, size=40)
    orientation_text = ft.Text()
    brightness_icon = ft.Icon(ft.Icons.LIGHT_MODE, size=40)
    brightness_text = ft.Text()
    log_lines = ft.Column(spacing=2)

    def log(text: str):
        stamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{stamp}] {text}")
        log_lines.controls.insert(0, ft.Text(f"{stamp}  {text}", font_family="monospace", size=12))
        del log_lines.controls[12:]

    def show_size(width: float, height: float):
        size_text.value = f"{width:.0f} × {height:.0f}"
        portrait = height >= width
        orientation_icon.icon = ft.Icons.STAY_CURRENT_PORTRAIT if portrait else ft.Icons.STAY_CURRENT_LANDSCAPE
        orientation_text.value = "Portrait" if portrait else "Landscape"

    def show_brightness():
        dark = page.platform_brightness == ft.Brightness.DARK
        brightness_icon.icon = ft.Icons.DARK_MODE if dark else ft.Icons.LIGHT_MODE
        brightness_text.value = "System is in dark mode" if dark else "System is in light mode"

    # ---- Handlers -----------------------------------------------------------------
    def resized(e: ft.PageResizeEvent):
        show_size(e.width, e.height)
        log(f"resize -> {e.width:.0f} x {e.height:.0f}")
        page.update()

    def brightness_changed(e):
        show_brightness()
        log(f"platform brightness -> {page.platform_brightness.name}")
        page.update()

    def lifecycle_changed(e: ft.AppLifecycleStateChangeEvent):
        advice = {
            ft.AppLifecycleState.HIDE: "pause the game / timer",
            ft.AppLifecycleState.PAUSE: "save unsaved work",
            ft.AppLifecycleState.RESUME: "refresh data, resume timers",
        }.get(e.state, "")
        log(f"lifecycle -> {e.state.name}  {advice}")
        page.update()

    def disconnected(e):
        print("A web user disconnected (closed the tab or lost the connection).")

    page.on_resize = resized
    page.on_platform_brightness_change = brightness_changed
    page.on_app_lifecycle_state_change = lifecycle_changed
    page.on_disconnect = disconnected

    def card(*controls: ft.Control) -> ft.Card:
        return ft.Card(
            margin=0,
            content=ft.Container(padding=16, content=ft.Row(spacing=16, controls=list(controls))),
        )

    page.appbar = ft.AppBar(title=ft.Text("Page and App Events"))
    page.add(
        card(orientation_icon, ft.Column(spacing=0, controls=[size_text, orientation_text])),
        card(brightness_icon, brightness_text),
        ft.Text("Event log", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.Container(
            padding=8,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=8,
            content=log_lines,
        ),
    )

    # Show the starting values (no event has happened yet).
    show_size(page.width, page.height)
    show_brightness()
    log("started: resize the window, toggle dark mode, switch apps")
    page.update()


if __name__ == "__main__":
    ft.run(main)
