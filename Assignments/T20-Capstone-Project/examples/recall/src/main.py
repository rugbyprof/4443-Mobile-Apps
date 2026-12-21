"""
main.py - Recall's composition root (Module 15) and its release set-up (Module 19)
==================================================================================
The only file that knows every layer. It:

    1. starts the log file          release.setup_logging() in the data folder
    2. reads the configuration      recall.config.load_config()
    3. builds the layers            repository -> service -> state
    4. adds the sample decks        on the very first start only
    5. shows the app                App(state), with the About button in the app bar

If the database can't be opened, the user gets a screen that says so,
not a red error.

    flet run src/main.py
    RECALL_STORAGE=memory flet run src/main.py          nothing is saved
    flet build apk                                       Module 19
"""

import logging
import os
from pathlib import Path

import flet as ft

from recall.config import data_dir, load_config
from recall.errors import StorageError
from recall.repository import MemoryRepository
from recall.sample import seed
from recall.service import RecallService
from recall.sqlite_repository import SqliteRepository
from recall.state import RecallState
from recall.ui.screens import App
from release import AboutButton, setup_logging

PRODUCT = "Recall"
log = logging.getLogger("recall.app")


def build_state(config) -> RecallState:
    """Plug the layers together (the tests call this too)."""
    if config.storage == "memory":
        repo = MemoryRepository()
    else:
        config.db_path.parent.mkdir(parents=True, exist_ok=True)
        repo = SqliteRepository(config.db_path)
    service = RecallService(repo)
    if config.samples and not service.overview():
        log.info("first start: added %d sample cards", seed(service))
    return RecallState(service, default_library=config.library_url)


def cannot_start(page: ft.Page, problem: str, log_file: Path):
    page.add(ft.SafeArea(content=ft.Column(spacing=12, controls=[
        ft.Icon(ft.Icons.ERROR_OUTLINE, color=ft.Colors.ERROR, size=48),
        ft.Text("Recall can't start", size=22, weight=ft.FontWeight.BOLD),
        ft.Text(problem),
        ft.Text(f"Details are in {log_file}", size=12, color=ft.Colors.ON_SURFACE_VARIANT, selectable=True),
    ])))


def main(page: ft.Page):
    page.title = PRODUCT
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_PURPLE)
    page.dark_theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_PURPLE)
    page.theme_mode = ft.ThemeMode.SYSTEM
    if not page.web and page.platform in (ft.PagePlatform.MACOS, ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX):
        page.window.width = 420
        page.window.height = 860

    folder = data_dir(os.environ)
    folder.mkdir(parents=True, exist_ok=True)
    log_file = setup_logging(folder)
    log.info("starting on %s (web=%s)", page.platform.value if page.platform else "?", page.web)
    try:
        config = load_config()
        state = build_state(config)
    except (StorageError, ValueError, OSError) as e:
        log.exception("can't start")
        cannot_start(page, str(e), log_file)
        return
    page.render_views(App, state, lambda: [AboutButton(PRODUCT, folder, log_file)])


if __name__ == "__main__":
    ft.run(main)
