"""
conftest.py - fixtures for every test (Module 18)
=================================================
    clock     a FakeClock stopped at Fri 18 Dec 2026 09:00
    repo      an empty MemoryRepository
    service   a NoteService on `repo` and `clock`
    state     an AppState on `service`

Add a fixture for each fake your app needs (a fake API client, a fake
location...), and one that fills the service with a little sample data.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from app.repository import MemoryRepository
from app.service import NoteService
from app.state import AppState


class FakeClock:
    def __init__(self, start: datetime = datetime(2026, 12, 18, 9, 0)):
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
def service(repo, clock) -> NoteService:
    return NoteService(repo, clock=clock.now)


@pytest.fixture
def state(service) -> AppState:
    return AppState(service)
