"""
Example 01 - Where Am I?
========================
The same code can run in four very different places. This app shows
which one it's in, and where its files go there.

    cd examples/01_where_am_i
    flet run src/main.py                    1. desktop window, Python on your computer
    flet run --web src/main.py              2. a browser tab, Python still on your computer
    flet publish src/main.py                3. a static website: Python runs IN the browser
    flet serve dist                            (open http://localhost:8000)
    flet build apk                          4. an Android app: Python inside the APK
    adb install -r build/apk/where-am-i.apk    (then open "Where am I" on the phone)

Compare the screens. In particular:
  * sys.platform: darwin/win32/linux on a computer, emscripten in the
    browser (3), android or ios on a phone (4).
  * "Launched": a counter kept in a file in the data folder. Close the
    app and open it again. Which places remember it?
  * print(): tap "Print a line". On a computer it goes to the terminal.
    In a built app there is no terminal: it goes to console.log
    (FLET_APP_CONSOLE), which this app can show you. On Android it also
    goes to the phone's log:   adb logcat -s flet.python
  * The app's version: only a BUILT app knows its own version and build
    number (from pyproject.toml). Otherwise you see the Flet client's.
"""

import os
import platform
import sys
import tempfile
from pathlib import Path

import flet as ft


def data_dir() -> Path:
    """Where files that must survive restarts go (Module 14).

    flet run and every built app set FLET_APP_STORAGE_DATA. Run any other
    way (python main.py, flet publish), it isn't set, and we fall back to
    a folder next to this file (in the browser, that folder is in memory).
    """
    folder = os.environ.get("FLET_APP_STORAGE_DATA")
    path = Path(folder) if folder else Path(__file__).resolve().parent / ".flet" / "storage" / "data"
    path.mkdir(parents=True, exist_ok=True)
    return path


def count_launch() -> int:
    """Add one to the number in launches.txt, and return it."""
    counter = data_dir() / "launches.txt"
    try:
        launches = int(counter.read_text()) + 1
    except (FileNotFoundError, ValueError):
        launches = 1
    counter.write_text(str(launches))
    return launches


def where_python_runs(page: ft.Page) -> str:
    if sys.platform == "emscripten":
        return "In the browser (Pyodide): there is no server"
    if sys.platform in ("android", "ios"):
        return "Inside the app, on the phone"
    if os.environ.get("FLET_APP_CONSOLE"):
        return "Inside a built desktop app"
    if page.web:
        return "On a computer; the browser only draws the screen"
    return "On a computer; the window only draws the screen"


def row(label: str, value) -> ft.Control:
    return ft.Column(spacing=0, controls=[
        ft.Text(label, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ft.Text(str(value) if value not in (None, "") else "(not set)", selectable=True),
    ])


def section(title: str, rows: list) -> ft.Control:
    return ft.Card(content=ft.Container(padding=14, content=ft.Column(spacing=8, controls=[
        ft.Text(title, weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY), *rows])))


@ft.component
def WhereAmI():
    page = ft.context.page
    launches = ft.use_ref(lambda: count_launch()).current        # once per start, not per render
    package, set_package = ft.use_state(None)
    console, set_console = ft.use_state("")
    printed, set_printed = ft.use_state(0)

    async def load_package_info():
        try:
            set_package(await page.get_package_info())
        except Exception as ex:
            set_package(f"{type(ex).__name__}: {ex}")

    ft.use_effect(load_package_info, [])

    def print_a_line():
        set_printed(printed + 1)
        print(f"Hello from print() number {printed + 1}")        # where does this go?
        sys.stdout.flush()

    def show_console():
        log = os.environ.get("FLET_APP_CONSOLE")
        if not log:
            set_console("No console.log here: print() goes to the terminal you started the app from.")
            return
        try:
            lines = Path(log).read_text(encoding="utf-8", errors="replace").splitlines()
            set_console("\n".join(lines[-8:]) or "(console.log is empty)")
        except OSError as ex:
            set_console(f"Can't read it: {ex}")

    if isinstance(package, ft.PackageInfo):
        app_rows = [row("Name", package.app_name), row("Package", package.package_name),
                    row("Version (build)", f"{package.version} ({package.build_number})")]
    else:
        app_rows = [row("Package info", package or "asking...")]

    return ft.SafeArea(expand=True, content=ft.Column(scroll=ft.ScrollMode.AUTO, spacing=12,
                                                       horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
        ft.Text("Where am I?", size=26, weight=ft.FontWeight.BOLD),
        ft.Text(where_python_runs(page), size=16),
        section("Where Python runs", [
            row("sys.platform", sys.platform),
            row("Python", f"{platform.python_version()} ({platform.machine() or '?'})"),
            row("Flet", ft.__version__),
        ]),
        section("What draws the screen", [
            row("page.platform", page.platform.value if page.platform else None),
            row("page.web", page.web),
            row("Window", f"{page.width:.0f} × {page.height:.0f}" if page.width else None),
        ]),
        section("This app (from the build)", app_rows),
        section("Files", [
            row("Launched", f"{launches} time{'s' if launches != 1 else ''}"),
            row("Data folder (FLET_APP_STORAGE_DATA)", os.environ.get("FLET_APP_STORAGE_DATA")),
            row("Used for launches.txt", data_dir()),
            row("Temp folder", os.environ.get("FLET_APP_STORAGE_TEMP") or tempfile.gettempdir()),
            row("This file", Path(__file__).resolve()),
            row("Current folder", os.getcwd()),
        ]),
        section("Where print() goes", [
            row("console.log (FLET_APP_CONSOLE)", os.environ.get("FLET_APP_CONSOLE")),
            ft.Row(wrap=True, controls=[
                ft.OutlinedButton(f"Print a line ({printed})", on_click=lambda e: print_a_line()),
                ft.OutlinedButton("Show console.log", on_click=lambda e: show_console()),
            ]),
            ft.Text(console, font_family="monospace", size=12, selectable=True) if console else ft.Container(),
        ]),
    ]))


def main(page: ft.Page):
    page.title = "Where am I?"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 16
    page.render(WhereAmI)


if __name__ == "__main__":
    ft.run(main)
