"""
main.py - the inventory manager, as a standalone app (Module 19 practical)
==========================================================================
The composition root from Module 15, plus what a release needs:

    a log file          release.setup_logging(): every stock change
                        (inventory.service logs them) and every crash
    an About button     version and build number from the build, where
                        the database is, the end of the log
    a safe start        if the database can't be opened, say so on the
                        screen instead of showing a red error

`flet build` starts THIS file: its main(page) is the app. On a phone
there are no environment variables to set, so the defaults must be
right for a release: SQLite, in the app's data folder.

    flet run src/main.py
    flet build apk
"""

import logging
import os
from pathlib import Path

import flet as ft

from inventory.config import data_dir, load_config
from inventory.errors import StorageError
from inventory.repository import MemoryRepository
from inventory.sample import seed
from inventory.service import InventoryService
from inventory.sqlite_repository import SqliteRepository
from inventory.state import InventoryState
from inventory.ui.screens import App
from release import AboutButton, setup_logging

PRODUCT = "Inventory"
log = logging.getLogger("inventory.app")


def build_state(config) -> InventoryState:
    """Plug the layers together (the tests call this too)."""
    if config.storage == "memory":
        repo = MemoryRepository()
    else:
        config.db_path.parent.mkdir(parents=True, exist_ok=True)
        repo = SqliteRepository(config.db_path)
    service = InventoryService(repo)
    if config.demo_data and not service.items():
        seed(service)
        log.info("added the sample items")
    return InventoryState(service)


def cannot_start(page: ft.Page, problem: str, log_file: Path):
    """The screen for "the app can't start": better than a red error screen."""
    page.add(ft.SafeArea(content=ft.Column(spacing=12, controls=[
        ft.Icon(ft.Icons.ERROR_OUTLINE, color=ft.Colors.ERROR, size=48),
        ft.Text("Inventory can't start", size=22, weight=ft.FontWeight.BOLD),
        ft.Text(problem),
        ft.Text(f"Details are in {log_file}", size=12, color=ft.Colors.ON_SURFACE_VARIANT, selectable=True),
    ])))


def main(page: ft.Page):
    page.title = PRODUCT
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE_GREY)
    page.dark_theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE_GREY)
    page.theme_mode = ft.ThemeMode.SYSTEM            # a phone app follows the phone's setting
    if not page.web and page.platform in (ft.PagePlatform.MACOS, ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX):
        page.window.width = 393
        page.window.height = 852

    folder = data_dir(os.environ)
    log_file = setup_logging(folder)
    log.info("starting on %s (web=%s)", page.platform.value if page.platform else "?", page.web)
    try:
        config = load_config()
        state = build_state(config)
    except (StorageError, ValueError, OSError) as e:
        log.exception("can't start")
        cannot_start(page, str(e), log_file)
        return
    log.info("storage: %s %s", config.storage, config.db_path if config.storage == "sqlite" else "")
    page.render_views(App, state, lambda: [AboutButton(PRODUCT, folder, log_file)])


if __name__ == "__main__":
    ft.run(main)
