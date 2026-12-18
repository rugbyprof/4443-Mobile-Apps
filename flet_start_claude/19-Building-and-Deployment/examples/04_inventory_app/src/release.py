"""
release.py - what a released app needs that `flet run` gave you for free
========================================================================
On your computer you have a terminal: print() and tracebacks appear in
it. On a phone there's no terminal. When a user says "it crashed", you
need two things the app must keep for itself:

    setup_logging(folder)   a log FILE in the app's data folder, kept small
                            (RotatingFileHandler), that also catches Flet's
                            own "Unhandled error in handler" tracebacks
    AboutButton(...)        an About sheet: name, version and build number
                            (from the build), where the data is, the end of
                            the log, and "Copy details" for a bug report

Copy this file into your own app's src/ folder: an app can only import
what's inside src/ once it's built.
"""

from __future__ import annotations

import logging
import os
import platform
import sys
from dataclasses import dataclass
from logging.handlers import RotatingFileHandler
from pathlib import Path

import flet as ft

FLET_LOGGERS = ("flet", "flet_components", "flet_controls", "flet_object_patch", "flet_transport", "flet_web")
log = logging.getLogger(__name__)


def data_dir(fallback: Path) -> Path:
    """The app's data folder: FLET_APP_STORAGE_DATA (flet run, built apps), else `fallback`."""
    folder = os.environ.get("FLET_APP_STORAGE_DATA")
    path = Path(folder) if folder else fallback
    path.mkdir(parents=True, exist_ok=True)
    return path


def setup_logging(folder: Path, level: int = logging.INFO) -> Path:
    """Log to folder/app.log (at most 3 files of 256 KB). Safe to call twice. Returns the file."""
    path = folder / "app.log"
    root = logging.getLogger()
    if not any(getattr(h, "release_log", False) for h in root.handlers):
        handler = RotatingFileHandler(path, maxBytes=256_000, backupCount=2, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s",
                                               "%Y-%m-%d %H:%M:%S"))
        handler.release_log = True
        root.addHandler(handler)
        root.setLevel(level)
        for name in FLET_LOGGERS:                        # Flet's errors yes, its chatter no
            logging.getLogger(name).setLevel(logging.WARNING)
    return path


def tail(path: Path, lines: int = 30) -> str:
    """The last `lines` lines of a text file ('' if there's no file yet)."""
    try:
        return "\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:])
    except FileNotFoundError:
        return ""


@dataclass(frozen=True)
class Diagnostics:
    product: str
    version: str
    build: str
    package: str
    platform: str
    python: str
    flet: str
    data_folder: str

    def as_text(self) -> str:
        """For "Copy details": paste it into a bug report."""
        return "\n".join([
            f"{self.product} {self.version} (build {self.build})",
            f"Package: {self.package}",
            f"Platform: {self.platform}",
            f"Python {self.python}, Flet {self.flet}",
            f"Data: {self.data_folder}",
        ])


async def read_diagnostics(page: ft.Page, data_folder: Path, product: str) -> Diagnostics:
    try:
        info = await page.get_package_info()
        version, build, package = info.version, info.build_number or "?", info.package_name
    except Exception as ex:                              # a platform that can't tell
        log.warning("no package info: %s", ex)
        version, build, package = "?", "?", "?"
    where = page.platform.value if page.platform else "?"
    if page.web:
        where += " (web)"
    if sys.platform != where:                            # e.g. web: the screen on macos, Python on linux
        where += f", Python on {sys.platform}"
    return Diagnostics(product, version, build, package, where,
                       platform.python_version(), ft.__version__, str(data_folder))


def about_dialog(d: Diagnostics, shown_log: str | None, copied: bool,
                 on_copy, on_toggle_log, on_close) -> ft.AlertDialog:
    """The About sheet. A plain function: use_dialog needs an AlertDialog, not a component."""
    def line(label, value):
        return ft.Row([ft.Text(label, width=80, color=ft.Colors.ON_SURFACE_VARIANT),
                       ft.Text(value, expand=True, selectable=True)],
                      vertical_alignment=ft.CrossAxisAlignment.START)

    return ft.AlertDialog(
        title=ft.Text(f"About {d.product}"),
        on_dismiss=lambda e: on_close(),
        content=ft.Column(tight=True, width=360, spacing=8, controls=[
            line("Version", f"{d.version} (build {d.build})"),
            line("Package", d.package),
            line("Platform", d.platform),
            line("Python", f"{d.python} · Flet {d.flet}"),
            line("Data", d.data_folder),
            ft.Row(wrap=True, controls=[
                ft.OutlinedButton("Copied ✓" if copied else "Copy details", icon=ft.Icons.COPY,
                                  on_click=lambda e: on_copy()),
                ft.OutlinedButton("Hide log" if shown_log is not None else "Show log", icon=ft.Icons.RECEIPT_LONG,
                                  on_click=lambda e: on_toggle_log()),
            ]),
            ft.Container(bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST, padding=8, border_radius=8, height=260,
                         content=ft.Column(scroll=ft.ScrollMode.AUTO, auto_scroll=True, controls=[
                             ft.Text(shown_log, size=11, font_family="monospace", selectable=True)]))
            if shown_log is not None else ft.Container(),
        ]),
        actions=[ft.TextButton("Close", on_click=lambda e: on_close())],
    )


@ft.component
def AboutButton(product: str, data_folder: Path, log_file: Path):
    """An (i) button for the app bar. It owns the About sheet's state."""
    page = ft.context.page
    about, set_about = ft.use_state(None)              # Diagnostics while the sheet is open
    shown_log, set_shown_log = ft.use_state(None)
    copied, set_copied = ft.use_state(False)

    async def open_about():
        set_shown_log(None)
        set_copied(False)
        set_about(await read_diagnostics(page, data_folder, product))

    async def copy():
        await ft.Clipboard().set(about.as_text() + "\n\n" + tail(log_file, 30))
        set_copied(True)

    def toggle_log():
        set_shown_log(None if shown_log is not None else tail(log_file, 30) or "(the log is empty)")

    ft.use_dialog(about_dialog(about, shown_log, copied, copy, toggle_log, lambda: set_about(None))
                  if about else None)
    return ft.IconButton(ft.Icons.INFO_OUTLINE, tooltip="About", on_click=lambda e: open_about())
