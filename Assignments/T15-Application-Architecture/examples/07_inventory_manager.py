"""
Example 07 - The Refactored Inventory Manager (practical application)
=====================================================================
The same app as Example 01, rebuilt in layers. The whole app lives in
the `inventory` package next to this file. THIS file is the
COMPOSITION ROOT: the one place that knows which pieces are used and
plugs them together. Read main() from top to bottom:

    config  = load_config()                          settings from the environment
    repo    = SqliteRepository(config.db_path)       DATA: where items are kept
    service = InventoryService(repo)                 SERVICE: the rules
    state   = InventoryState(service)                VIEW MODEL: what the screens show
    page.render_views(App, state)                    UI: the screens

Each layer is handed the one below it. None of them creates its own
dependencies, so changing a piece means changing ONE line here:

    INVENTORY_STORAGE=memory flet run examples/07_inventory_manager.py

runs the same app on an in-memory repository (nothing is saved).

Compare with Example 01 as you use it:
  * "4 low" in the summary and the Low badges agree (one rule: Item.is_low)
  * a unit cost of 4.35 stays 4.35 (one parser: forms.parse_money)
  * every stock change is in the item's history, with the reason
  * an item with stock can't be deleted (a rule in the service)

Run it:
    flet run examples/07_inventory_manager.py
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
