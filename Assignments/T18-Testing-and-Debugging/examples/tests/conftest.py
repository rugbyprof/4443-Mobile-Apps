"""
conftest.py - fixtures every test file in this folder can use
=============================================================
pytest reads this file by itself; nothing imports it. A test asks for a
fixture by NAMING it as a parameter:

    def test_receive(service, arduino):       # pytest builds `service` and `arduino` first
        ...

Each test gets FRESH ones, so no test can spoil another's data.
Fixtures can use other fixtures: `arduino` needs `service`, which needs
`repo` and `clock`. pytest works out the order.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from inventory.models import Item
from inventory.repository import MemoryRepository
from inventory.service import InventoryService
from inventory.state import InventoryState

NOON = datetime(2026, 12, 17, 12, 0)


class FakeClock:
    """A clock that only moves when you tell it to."""

    def __init__(self, start: datetime = NOON):
        self.time = start

    def now(self) -> datetime:
        return self.time

    def advance(self, **delta):
        self.time += timedelta(**delta)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def repo() -> MemoryRepository:
    return MemoryRepository()


@pytest.fixture
def service(repo, clock) -> InventoryService:
    """A service on an empty in-memory repository, with a clock stopped at NOON."""
    return InventoryService(repo, clock=clock.now)


@pytest.fixture
def arduino(service) -> Item:
    """The service, with one item in it: 8 Arduinos, reorder at 4, $24.50 each."""
    return service.create(Item("ELC-101", "Arduino Uno", "Electronics", 8, 4, 2450))


@pytest.fixture
def stocked(service, arduino) -> InventoryService:
    """The service with three items: one fine, one low, one out."""
    service.create(Item("ELC-103", "Breadboard", "Electronics", 3, 4, 575))
    service.create(Item("SAF-301", "Safety glasses", "Safety", 0, 10, 499))
    return service


@pytest.fixture
def state(stocked) -> InventoryState:
    """The view model over the stocked service."""
    return InventoryState(stocked)
