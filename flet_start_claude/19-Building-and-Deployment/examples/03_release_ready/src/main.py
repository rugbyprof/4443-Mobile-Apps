"""
Example 03 - Release Ready: a Log File and an About Sheet
=========================================================
A tiny app with release.py plugged in. Try, in a built app or with
`flet run src/main.py`:

    1. Tap "Log a line" a few times, then (i) > Show log.
    2. Tap "Crash on purpose". The app shows Flet's red error screen.
       (On a phone, the user would now close the app.)
    3. Start the app again and open (i) > Show log: the crash is there,
       with its traceback, kept in the app's data folder.
    4. (i) > Copy details, and paste it somewhere: that's what a bug
       report from a user should contain.

    cd examples/03_release_ready
    flet run src/main.py
    flet build apk          then: adb install -r build/apk/release-ready.apk
"""

import logging
from pathlib import Path

import flet as ft

from release import AboutButton, data_dir, setup_logging

PRODUCT = "Release ready"
DATA = data_dir(fallback=Path(__file__).resolve().parent / ".flet" / "storage" / "data")
LOG_FILE = setup_logging(DATA)
log = logging.getLogger("release_ready")


@ft.component
def Demo():
    taps, set_taps = ft.use_state(0)

    def log_a_line():
        set_taps(taps + 1)
        log.info("the user tapped 'Log a line' (%d)", taps + 1)

    def crash():
        log.info("about to divide by zero, on purpose")
        return 1 / 0

    return ft.Column(spacing=16, controls=[
        ft.Text("Every line goes into a file in the app's data folder.", color=ft.Colors.ON_SURFACE_VARIANT),
        ft.Text(str(LOG_FILE), size=12, selectable=True),
        ft.FilledButton(f"Log a line ({taps})", icon=ft.Icons.EDIT_NOTE, on_click=lambda e: log_a_line()),
        ft.OutlinedButton("Crash on purpose", icon=ft.Icons.WARNING_AMBER, on_click=lambda e: crash(),
                          style=ft.ButtonStyle(color=ft.Colors.ERROR)),
    ])


@ft.component
def App():
    return ft.View(route="/", padding=16, controls=[Demo()],
                   appbar=ft.AppBar(title=ft.Text(PRODUCT), actions=[AboutButton(PRODUCT, DATA, LOG_FILE)]))


def main(page: ft.Page):
    page.title = PRODUCT
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_ORANGE)
    page.theme_mode = ft.ThemeMode.LIGHT
    log.info("started on %s (web=%s)", page.platform.value if page.platform else "?", page.web)
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
