"""
inventory_app.py - the inventory manager from Module 15 (the app under test)
============================================================================
The composition root: settings -> repository -> service -> view model -> screens.
Every test in tests/ checks one of those layers, or (tests/test_06_screens.py)
all of them together.

    flet run examples/inventory_app.py
    INVENTORY_STORAGE=memory flet run examples/inventory_app.py      nothing is saved
"""

import flet as ft

from inventory.config import load_config
from inventory.repository import MemoryRepository
from inventory.sample import seed
from inventory.service import InventoryService
from inventory.sqlite_repository import SqliteRepository
from inventory.state import InventoryState
from inventory.ui.screens import App


def build_state(config) -> InventoryState:
    """Plug the layers together (no Flet page needed, so tests can call it too)."""
    if config.storage == "memory":
        repo = MemoryRepository()
    else:
        config.db_path.parent.mkdir(parents=True, exist_ok=True)
        repo = SqliteRepository(config.db_path)
    service = InventoryService(repo)
    if config.demo_data and not service.items():
        seed(service)
    return InventoryState(service)


def main(page: ft.Page):
    page.title = "Inventory"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE_GREY)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App, build_state(load_config()))


if __name__ == "__main__":
    ft.run(main)
