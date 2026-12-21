"""
service.py - the SERVICE layer: what the app can DO
===================================================
One method per thing a user can do: create an item, receive stock,
issue it, count it, delete it. Each method

    1. checks the rules (raising ValidationError, InsufficientStock...)
    2. works out the new state (a new Item, a Movement that explains it)
    3. asks the repository to save it

It takes typed values (ints, not "12" from a text field) and returns
models. It has no idea whether it's called from a Flet screen, a test or
a script, and no idea whether the repository is a dict or a file.

DEPENDENCY INJECTION: the service doesn't create its repository or read
the clock itself. Both are passed in:

    service = InventoryService(SqliteRepository("inventory.db"))          # the app
    service = InventoryService(MemoryRepository(), clock=lambda: MONDAY)  # a test

so a test can use a fast, empty repository and a clock that never moves.
"""

from __future__ import annotations

import logging
from dataclasses import replace
from datetime import datetime
from typing import Callable

from .errors import InsufficientStock, InventoryError, NotFound, ValidationError
from .models import ADJUST, CREATE, ISSUE, RECEIVE, Item, Movement, Summary, normalize_sku, validate_item
from .repository import ItemRepository

log = logging.getLogger(__name__)          # "inventory.service": Example 08 turns it on


class InventoryService:
    def __init__(self, repo: ItemRepository, clock: Callable[[], datetime] = datetime.now):
        self._repo = repo
        self._clock = clock

    # --- reading -----------------------------------------------------------
    def items(self, query: str = "", category: str = "", low_only: bool = False) -> list[Item]:
        """Items whose name or SKU contains `query`, optionally one category / low ones only."""
        q = query.strip().lower()
        return [
            i for i in self._repo.all()
            if (not q or q in i.name.lower() or q in i.sku.lower())
            and (not category or i.category == category)
            and (not low_only or i.is_low)
        ]

    def item(self, sku: str) -> Item:
        found = self._repo.get(normalize_sku(sku))
        if found is None:
            raise NotFound(normalize_sku(sku))
        return found

    def categories(self) -> list[str]:
        return sorted({i.category for i in self._repo.all()})

    def history(self, sku: str) -> list[Movement]:
        return self._repo.movements(self.item(sku).sku)

    def summary(self) -> Summary:
        items = self._repo.all()
        return Summary(
            items=len(items),
            units=sum(i.quantity for i in items),
            value_cents=sum(i.value_cents for i in items),
            low=sum(1 for i in items if i.is_low),          # the SAME rule the list uses
        )

    def low_stock(self) -> list[Item]:
        """Low items, the furthest below their level first."""
        return sorted((i for i in self._repo.all() if i.is_low), key=lambda i: i.quantity - i.reorder_level)

    # --- changing ------------------------------------------------------------
    def create(self, item: Item) -> Item:
        """Add a new item. Its starting quantity is recorded as a movement."""
        item = replace(item, sku=normalize_sku(item.sku), name=item.name.strip(), category=item.category.strip())
        validate_item(item)
        first = Movement(item.sku, item.quantity, CREATE, "", self._clock()) if item.quantity else None
        self._repo.add(item, first)                     # DuplicateSku comes from the repository
        log.info("created %s %r with %d", item.sku, item.name, item.quantity)
        return item

    def update_details(self, sku: str, name: str, category: str, reorder_level: int, unit_cost_cents: int) -> Item:
        """Change everything except the quantity (that only changes through movements)."""
        changed = replace(self.item(sku), name=name.strip(), category=category.strip(),
                          reorder_level=reorder_level, unit_cost_cents=unit_cost_cents)
        validate_item(changed)
        self._repo.update(changed)
        return changed

    def receive(self, sku: str, quantity: int, note: str = "") -> Item:
        _positive(quantity)
        return self._move(self.item(sku), quantity, RECEIVE, note)

    def issue(self, sku: str, quantity: int, note: str = "") -> Item:
        _positive(quantity)
        item = self.item(sku)
        if quantity > item.quantity:
            log.info("refused: issue %d of %s, only %d in stock", quantity, item.sku, item.quantity)
            raise InsufficientStock(item.sku, item.quantity, quantity)
        return self._move(item, -quantity, ISSUE, note)

    def adjust(self, sku: str, counted: int, reason: str) -> Item:
        """A stock count found `counted` on the shelf. The reason is required."""
        if counted < 0:
            raise ValidationError("quantity", "Can't be negative")
        if not reason.strip():
            raise ValidationError("note", "Say why the count changed")
        item = self.item(sku)
        if counted == item.quantity:
            return item                                  # nothing to record
        return self._move(item, counted - item.quantity, ADJUST, reason)

    def delete(self, sku: str) -> Item:
        """Only an empty item can be deleted, so stock never silently disappears."""
        item = self.item(sku)
        if item.quantity:
            raise InventoryError(f"{item.sku} still has {item.quantity} in stock. Issue or adjust it to 0 first")
        self._repo.delete(item.sku)
        log.info("deleted %s", item.sku)
        return item

    def _move(self, item: Item, change: int, kind: str, note: str) -> Item:
        moved = replace(item, quantity=item.quantity + change)
        self._repo.record(moved, Movement(item.sku, change, kind, note.strip(), self._clock()))
        log.info("%s %s %+d -> %d %s", kind, item.sku, change, moved.quantity, f"({note.strip()})" if note.strip() else "")
        return moved


def _positive(quantity: int):
    if quantity <= 0:
        raise ValidationError("quantity", "Must be at least 1")
