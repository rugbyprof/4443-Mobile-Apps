"""
Shared fixtures for the gym tests (pytest finds this file by its name).

    clock       a FakeClock standing at Fri 18 Dec 2026, 09:00. Move it:
                    clock.advance(hours=2)     clock.set(some_datetime)
    service     a GymService with no classes, on that clock
    add_class   makes a class that starts some time after NOW:
                    spin = add_class(hours=5)                    in 5 hours, 10 spaces
                    tiny = add_class(capacity=2, days=1)         tomorrow, 2 spaces
                    late = add_class(name="Late yoga", days=6, hours=12)
                    long = add_class(length=90, minutes=30)      90 minutes long, in half an hour
"""

from datetime import datetime, timedelta

import pytest

from gym.repository import MemoryRepository
from gym.service import GymService

NOW = datetime(2026, 12, 18, 9, 0)          # Fri 18 Dec 2026, 09:00


class FakeClock:
    """Call it to get "now", like datetime.now. Only moves when a test moves it."""

    def __init__(self, now: datetime = NOW):
        self.now = now

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **delta) -> None:
        self.now += timedelta(**delta)

    def set(self, moment: datetime) -> None:
        self.now = moment


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def service(clock):
    return GymService(MemoryRepository(), clock=clock)


@pytest.fixture
def add_class(service):
    made = []

    def make(name="Spin", capacity=10, length=45, **starts_in):
        """A class `length` minutes long, starting `starts_in` after NOW
        (timedelta keywords: days, hours, minutes); tomorrow if none given."""
        starts = NOW + (timedelta(**starts_in) if starts_in else timedelta(days=1))
        made.append(name)
        return service.add_class(f"c{len(made)}", name, "Coach", starts, length, capacity)

    return make
