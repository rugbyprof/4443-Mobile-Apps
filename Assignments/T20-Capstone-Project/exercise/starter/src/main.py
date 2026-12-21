"""
main.py - the composition root (Module 15) with the release set-up (Module 19)
=============================================================================
The only file that knows every layer: logging, configuration, the layers,
the theme, and the first screen. Rename PRODUCT, and choose your seed colour.

    flet run src/main.py
    APP_STORAGE=memory flet run src/main.py
"""

import logging
import os
from pathlib import Path

import flet as ft

from app.config import data_dir, load_config
from app.errors import StorageError
from app.repository import MemoryRepository
from app.service import NoteService
from app.sqlite_repository import SqliteRepository
from app.state import AppState
from app.ui.screens import App
from release import AboutButton, setup_logging

PRODUCT = "Notes"                 # TODO: your app's name
log = logging.getLogger("app.main")


def build_state(config) -> AppState:
    if config.storage == "memory":
        repo = MemoryRepository()
    else:
        config.db_path.parent.mkdir(parents=True, exist_ok=True)
        repo = SqliteRepository(config.db_path)
    return AppState(NoteService(repo))


def cannot_start(page: ft.Page, problem: str, log_file: Path):
    page.add(ft.SafeArea(content=ft.Column([
        ft.Icon(ft.Icons.ERROR_OUTLINE, color=ft.Colors.ERROR, size=48),
        ft.Text(f"{PRODUCT} can't start", size=22, weight=ft.FontWeight.BOLD),
        ft.Text(problem),
        ft.Text(f"Details are in {log_file}", size=12, selectable=True),
    ])))


def main(page: ft.Page):
    page.title = PRODUCT
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.dark_theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.theme_mode = ft.ThemeMode.SYSTEM
    if not page.web and page.platform in (ft.PagePlatform.MACOS, ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX):
        page.window.width, page.window.height = 420, 860

    folder = data_dir(os.environ)
    folder.mkdir(parents=True, exist_ok=True)
    log_file = setup_logging(folder)
    log.info("starting on %s (web=%s)", page.platform.value if page.platform else "?", page.web)
    try:
        state = build_state(load_config())
    except (StorageError, ValueError, OSError) as e:
        log.exception("can't start")
        cannot_start(page, str(e), log_file)
        return
    page.render_views(App, state, lambda: [AboutButton(PRODUCT, folder, log_file)])


if __name__ == "__main__":
    ft.run(main)
