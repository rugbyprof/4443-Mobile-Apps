"""
state.py - the VIEW MODEL: what the screens show, and what they can ask for
==========================================================================
Screens shouldn't call the service directly. Between them sits a view
model: an object that holds the SCREEN's state (the search text, the
filters, the items currently listed, the totals) and offers COMMANDS
that take what the user typed and come back with an Outcome:

    outcome = state.move("ELC-101", "issue", "5", "Robotics club")
    outcome.ok           True, or False with...
    outcome.errors       {"quantity": "Only 3 of ELC-101 in stock (you asked for 5)"}
    outcome.message      "Issued 5 × Arduino Uno" (for a SnackBar)

The view model turns text into values (forms.py), calls the service, and
turns InventoryError into field errors, so the screens contain no rules
and no try/except: they draw state and pass on what the user did.

@ft.observable (Module 05) makes every screen that reads this object
re-render when one of its fields changes. That decorator is the ONLY
reason this file imports flet; you can still use it without a page:
Example 06 tests it in the terminal.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

import flet as ft

from .errors import InsufficientStock, InventoryError, NotFound, ValidationError
from .forms import FieldError, item_from_fields, parse_whole
from .models import ADJUST, ISSUE, RECEIVE, Item, Movement, Summary
from .service import InventoryService

log = logging.getLogger(__name__)          # "inventory.state"


@dataclass(frozen=True)
class Outcome:
    message: str = ""                                  # for a SnackBar when it worked
    errors: dict = field(default_factory=dict)         # field -> message; "form" = not about one field

    @property
    def ok(self) -> bool:
        return not self.errors


@ft.observable
class InventoryState:
    def __init__(self, service: InventoryService):
        self._service = service           # starts with _ : private, and not watched
        self.query = ""
        self.category = ""
        self.low_only = False
        self.items: tuple = ()
        self.summary = Summary()
        self.categories: tuple = ()
        self.revision = 0                 # goes up after every change, so screens always redraw
        self.refresh()

    # --- what the screens read ---------------------------------------------
    def refresh(self):
        self.items = tuple(self._service.items(self.query, self.category, self.low_only))
        self.summary = self._service.summary()
        self.categories = tuple(self._service.categories())
        self.revision += 1

    def item(self, sku: str) -> Item | None:
        try:
            return self._service.item(sku)
        except NotFound:
            return None

    def history(self, sku: str) -> list[Movement]:
        try:
            return self._service.history(sku)
        except NotFound:
            return []

    # --- filters -----------------------------------------------------------
    def search(self, text: str):
        self.query = text
        self.refresh()

    def choose_category(self, category: str):
        self.category = category
        self.refresh()

    def show_low_only(self, on: bool):
        self.low_only = on
        self.refresh()

    # --- commands ----------------------------------------------------------
    def create(self, fields: dict) -> Outcome:
        item, errors = item_from_fields(fields)
        if errors:
            return Outcome(errors=errors)
        return self._run(lambda: self._service.create(item), lambda i: f"Added {i.sku} · {i.name}")

    def edit(self, sku: str, fields: dict) -> Outcome:
        item, errors = item_from_fields({**fields, "sku": sku, "quantity": "0"})
        if errors:
            return Outcome(errors=errors)
        return self._run(
            lambda: self._service.update_details(sku, item.name, item.category, item.reorder_level, item.unit_cost_cents),
            lambda i: f"Saved {i.sku}",
        )

    def move(self, sku: str, kind: str, quantity_text: str, note: str = "") -> Outcome:
        """kind is RECEIVE, ISSUE or ADJUST. For ADJUST, the quantity is what was counted."""
        try:
            quantity = parse_whole(quantity_text, "quantity")
        except FieldError as e:
            return Outcome(errors={e.field: e.message})
        action = {RECEIVE: self._service.receive, ISSUE: self._service.issue, ADJUST: self._service.adjust}[kind]
        words = {RECEIVE: f"Received {quantity}", ISSUE: f"Issued {quantity}", ADJUST: f"Counted {quantity}"}[kind]
        return self._run(lambda: action(sku, quantity, note), lambda i: f"{words} × {i.name}")

    def delete(self, sku: str) -> Outcome:
        return self._run(lambda: self._service.delete(sku), lambda i: f"Deleted {i.sku} · {i.name}")

    def _run(self, action, describe) -> Outcome:
        """Run a service call; turn its errors into an Outcome; refresh after a change."""
        try:
            result = action()
        except InventoryError as e:
            log.debug("command refused: %s %r", type(e).__name__, e.message)
            return self._outcome_for(e)
        self.refresh()
        log.debug("command done, %d items listed", len(self.items))
        return Outcome(message=describe(result))

    @staticmethod
    def _outcome_for(e: InventoryError) -> Outcome:
        """Put the message under the field it's about."""
        if isinstance(e, InsufficientStock):
            return Outcome(errors={"quantity": e.message})
        if isinstance(e, ValidationError):
            return Outcome(errors={e.field: e.message})
        return Outcome(errors={"form": e.message})      # NotFound, StorageError, a broken rule
