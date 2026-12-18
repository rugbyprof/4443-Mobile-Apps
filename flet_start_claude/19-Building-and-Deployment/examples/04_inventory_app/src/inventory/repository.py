"""
repository.py - the DATA layer's contract, and an in-memory version
===================================================================
A REPOSITORY is the only part of the app that knows where data is kept.
Everything above it asks for Items and gets Items, whether they come
from a dict, a SQLite file or (one day) a server.

ItemRepository is a typing.Protocol: a list of the methods a repository
must have. It's a contract, not code. Any class with these methods
counts as an ItemRepository, without inheriting from anything:

    MemoryRepository      below: a dict. Fast, forgets everything. Tests, demos
    SqliteRepository      sqlite_repository.py: a file. The real app
    LoggingRepository     Example 03: wraps another one and prints every call
    FlakyRepository       Example 04: wraps another one and fails on purpose

The methods are shaped around what the SERVICE needs, not around SQL.
record() saves a new quantity AND the movement that explains it, together:
the repository decides how to make that all-or-nothing.

The contract also says what happens when things go wrong:
    add() of an existing SKU raises DuplicateSku
    any storage failure raises StorageError
so the layers above never see a storage library's own exceptions.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Protocol

from .errors import DuplicateSku
from .models import Item, Movement


class ItemRepository(Protocol):
    def get(self, sku: str) -> Item | None:
        """The item, or None."""

    def all(self) -> list[Item]:
        """Every item, by name (A to Z, ignoring capitals)."""

    def add(self, item: Item, movement: Movement | None = None) -> None:
        """A new item (and its first movement). DuplicateSku if the SKU exists."""

    def update(self, item: Item) -> None:
        """Save changed details (name, category, levels, cost) of an existing item."""

    def record(self, item: Item, movement: Movement) -> None:
        """Save the item's new quantity AND the movement, all or nothing."""

    def delete(self, sku: str) -> None:
        """Remove the item and its movements."""

    def movements(self, sku: str) -> list[Movement]:
        """The item's movements, newest first."""


class MemoryRepository:
    """An ItemRepository that keeps everything in a dict. Nothing is saved."""

    def __init__(self):
        self._items: dict[str, Item] = {}
        self._movements: list[Movement] = []
        self._next_id = 1

    def get(self, sku: str) -> Item | None:
        return self._items.get(sku)

    def all(self) -> list[Item]:
        return sorted(self._items.values(), key=lambda i: i.name.lower())

    def add(self, item: Item, movement: Movement | None = None) -> None:
        if item.sku in self._items:
            raise DuplicateSku(item.sku)
        self._items[item.sku] = item
        if movement:
            self._log(movement)

    def update(self, item: Item) -> None:
        self._items[item.sku] = item

    def record(self, item: Item, movement: Movement) -> None:
        self._items[item.sku] = item
        self._log(movement)

    def delete(self, sku: str) -> None:
        self._items.pop(sku, None)
        self._movements = [m for m in self._movements if m.sku != sku]

    def movements(self, sku: str) -> list[Movement]:
        return [m for m in reversed(self._movements) if m.sku == sku]

    def _log(self, movement: Movement):
        self._movements.append(replace(movement, id=self._next_id))
        self._next_id += 1
