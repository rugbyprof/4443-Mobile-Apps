"""
Example 04 - Dependency Injection: Choose the Parts at Run Time
===============================================================
The bottom half of the screen is ONE component, StockPanel. It never
changes. What changes is what it's HANDED. The top half is a tiny
composition root: pick a repository and it builds

    repo    = ...one of three...
    service = InventoryService(repo)
    state   = InventoryState(service)

and passes `state` down through StateContext. StockPanel asks the
context for "the state" and uses it. It has no idea which repository
is underneath, and it doesn't import one.

    SQLite file   a real file: change some counts, switch away, come back -> still there
    Memory        a dict: every time you pick it you get a fresh copy of the sample data
    Flaky         memory that refuses every 2nd save, like a full disk or a dropped network

Things to notice:
  * Flaky: the error shows up in the panel as a message, the app keeps
    running, and the count doesn't change. Each layer did its job:
    the repository raised StorageError, the service let it through,
    InventoryState turned it into an Outcome, the panel showed it.
  * StockPanel gets key=choice. A new key means a NEW panel, so its own
    use_state (the last message) starts fresh with the new parts.
  * Nothing in the inventory package changed to make any of this work.

Run it:
    flet run examples/04_dependency_injection.py
"""

import os

import flet as ft

from inventory.config import data_dir
from inventory.errors import StorageError
from inventory.forms import money
from inventory.models import ISSUE, RECEIVE
from inventory.repository import ItemRepository, MemoryRepository
from inventory.sample import seed
from inventory.service import InventoryService
from inventory.sqlite_repository import SqliteRepository
from inventory.state import InventoryState
from inventory.ui.components import category_icon, stock_badge, summary_card
from inventory.ui.context import StateContext


class FlakyRepository:
    """Wraps a repository; every `fail_every`-th save raises StorageError. Reads always work."""

    def __init__(self, inner: ItemRepository, fail_every: int = 2):
        self._inner = inner
        self._fail_every = fail_every
        self._saves = 0

    def _save(self, name, *args):
        self._saves += 1
        if self._saves % self._fail_every == 0:
            raise StorageError("Couldn't save the inventory (disk not responding)")
        return getattr(self._inner, name)(*args)

    def get(self, sku):                 return self._inner.get(sku)
    def all(self):                      return self._inner.all()
    def movements(self, sku):           return self._inner.movements(sku)
    def add(self, item, movement=None): return self._save("add", item, movement)
    def update(self, item):             return self._save("update", item)
    def record(self, item, movement):   return self._save("record", item, movement)
    def delete(self, sku):              return self._save("delete", sku)


CHOICES = {
    "sqlite": ("SQLite file", ft.Icons.SAVE, 'SqliteRepository("di_demo.db")'),
    "memory": ("Memory", ft.Icons.MEMORY, "MemoryRepository()"),
    "flaky": ("Flaky", ft.Icons.WARNING_AMBER, "FlakyRepository(MemoryRepository())"),
}


def build_state(choice: str):
    """The composition root. Returns the state and the repository (so it can be closed)."""
    if choice == "sqlite":
        folder = data_dir(os.environ)
        folder.mkdir(parents=True, exist_ok=True)
        repo = SqliteRepository(folder / "di_demo.db")
    elif choice == "memory":
        repo = MemoryRepository()
    else:
        inner = MemoryRepository()
        seed(InventoryService(inner))           # fill it BEFORE the flakiness starts
        repo = FlakyRepository(inner)
    service = InventoryService(repo)
    if not service.items():
        seed(service)
    return InventoryState(service), repo


# ---------------------------------------------------------------------------
# The panel: knows the view model, nothing below it
# ---------------------------------------------------------------------------
@ft.component
def StockPanel():
    state = ft.use_context(StateContext)
    last, set_last = ft.use_state(None)         # the last Outcome; fresh for each new key

    def move(sku, kind):
        set_last(state.move(sku, kind, "1", "Example 04"))

    def row(item):
        return ft.ListTile(
            dense=True,
            content_padding=ft.Padding.only(left=12, right=4),
            leading=ft.Icon(category_icon(item.category), color=ft.Colors.PRIMARY),
            title=ft.Row(spacing=6, controls=[
                ft.Text(item.name, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, expand=True),
                stock_badge(item),
            ]),
            subtitle=ft.Text(f"{item.sku} · {money(item.unit_cost_cents)}"),
            trailing=ft.Row(tight=True, spacing=0, controls=[
                ft.IconButton(ft.Icons.REMOVE, tooltip="Issue 1", disabled=item.is_out,
                              on_click=lambda e, s=item.sku: move(s, ISSUE)),
                ft.Text(str(item.quantity), width=32, size=16, text_align=ft.TextAlign.CENTER,
                        weight=ft.FontWeight.W_500),
                ft.IconButton(ft.Icons.ADD, tooltip="Receive 1",
                              on_click=lambda e, s=item.sku: move(s, RECEIVE)),
            ]),
        )

    if last is None:
        status = ft.Text("Tap − or + to change a count.", color=ft.Colors.ON_SURFACE_VARIANT)
    elif last.ok:
        status = ft.Row(controls=[ft.Icon(ft.Icons.CHECK_CIRCLE, color=ft.Colors.PRIMARY, size=18),
                                  ft.Text(last.message, expand=True)])
    else:
        status = ft.Row(controls=[ft.Icon(ft.Icons.ERROR, color=ft.Colors.ERROR, size=18),
                                  ft.Text(" ".join(last.errors.values()), color=ft.Colors.ERROR, expand=True)])

    return ft.Column(expand=True, spacing=4, controls=[
        ft.Container(padding=ft.Padding.symmetric(horizontal=8),
                     content=summary_card(state.summary, state.low_only, on_low=state.show_low_only)),
        ft.Container(padding=ft.Padding.symmetric(horizontal=16, vertical=4), content=status),
        ft.ListView(expand=True, controls=[row(item) for item in state.items]),
    ])


# ---------------------------------------------------------------------------
# The root: chooses the parts, builds them, hands them down
# ---------------------------------------------------------------------------
@ft.component
def App():
    choice, set_choice = ft.use_state("sqlite")
    state, repo = ft.use_memo(lambda: build_state(choice), [choice])

    def close_old():
        return getattr(repo, "close", None)     # cleanup: runs when `choice` changes or the app closes

    ft.use_effect(close_old, [repo])

    label, icon, code = CHOICES[choice]
    wiring = (f"repo = {code}\n"
              f"service = InventoryService(repo)\n"
              f"state = InventoryState(service)\n"
              f"StateContext(state, StockPanel)")

    return ft.View(
        route="/",
        padding=0,
        appbar=ft.AppBar(title=ft.Text("Dependency injection"), center_title=False),
        controls=[ft.Column(expand=True, spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            ft.Container(padding=ft.Padding.only(left=12, right=12, top=8), content=ft.Column(
                spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
                ft.SegmentedButton(
                    selected=[choice],
                    segments=[ft.Segment(value=key, label=ft.Text(text), icon=ft.Icon(ic))
                              for key, (text, ic, _) in CHOICES.items()],
                    on_change=lambda e: set_choice(e.control.selected[0]),
                ),
                ft.Container(
                    padding=10, border_radius=8, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    content=ft.Text(wiring, size=11, font_family="monospace"),
                ),
            ])),
            StateContext(state, lambda: StockPanel(key=choice)),
        ])],
    )


def main(page: ft.Page):
    page.title = "Dependency injection"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE_GREY)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
