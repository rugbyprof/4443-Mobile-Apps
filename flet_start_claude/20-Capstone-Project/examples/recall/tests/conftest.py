"""
conftest.py - the fixtures every test can ask for (Module 18)
=============================================================
    clock      a FakeClock stopped at Fri 18 Dec 2026 09:00; clock.advance(days=1)
    repo       an empty MemoryRepository
    service    a RecallService on `repo` and `clock`
    deck       the service with one deck, "Big-O", and three new cards
    state      a RecallState on `service`, with a FakeLibrary
    library    the FakeLibrary: decks it offers, and a switch to make it fail
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from recall.errors import LibraryError
from recall.models import Deck, LibraryDeck
from recall.repository import MemoryRepository
from recall.service import RecallService
from recall.state import RecallState

START = datetime(2026, 12, 18, 9, 0)


class FakeClock:
    """A clock that only moves when you tell it to."""

    def __init__(self, start: datetime = START):
        self.time = start

    def now(self) -> datetime:
        return self.time

    def advance(self, **delta):
        self.time += timedelta(**delta)


class FakeLibrary:
    """Stands in for LibraryClient: same two async methods, no network."""

    def __init__(self):
        self.decks_offered = {
            "sql": (LibraryDeck("sql", "SQL basics", "Queries and joins", 2),
                    [("What does SELECT do?", "Reads rows"), ("What does a JOIN do?", "Combines rows of two tables")]),
        }
        self.failure: str = ""            # set it, and every call raises LibraryError(failure)
        self.urls: list[str] = []         # the address each client was made with

    def __call__(self, url: str):         # the state calls library_factory(url)
        self.urls.append(url)
        return self

    async def decks(self):
        if self.failure:
            raise LibraryError(self.failure)
        return [info for info, _ in self.decks_offered.values()]

    async def deck(self, deck_id):
        if self.failure:
            raise LibraryError(self.failure)
        if deck_id not in self.decks_offered:
            raise LibraryError("The library doesn't have that deck (any more)")
        return self.decks_offered[deck_id]


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def repo() -> MemoryRepository:
    return MemoryRepository()


@pytest.fixture
def service(repo, clock) -> RecallService:
    return RecallService(repo, clock=clock.now)


@pytest.fixture
def deck(service) -> Deck:
    """A deck with three new cards."""
    deck = service.create_deck("Big-O", "How running time grows")
    service.add_card(deck.id, "Binary search?", "O(log n)")
    service.add_card(deck.id, "Linear search?", "O(n)")
    service.add_card(deck.id, "Merge sort?", "O(n log n)")
    return deck


@pytest.fixture
def library() -> FakeLibrary:
    return FakeLibrary()


@pytest.fixture
def state(service, library) -> RecallState:
    return RecallState(service, library_factory=library, default_library="http://library.test")
