"""
clock.py - a clock you can wind forward
=======================================
The service never calls datetime.now() itself: it's HANDED a clock,
which is any function that returns a datetime. That's dependency
injection, and it pays off three ways in this app:

    ShedService(repo)                               the real time (the default)
    ShedService(repo, clock=lambda: FRIDAY_NOON)    a check: the time never moves
    ShedService(repo, clock=demo.now)               a demo: "+1 day" winds it forward

DemoClock is the third one. It's the real time plus however many days
you've added, so you can watch loans become due and then overdue
without waiting a week.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Callable


class DemoClock:
    def __init__(self, real: Callable[[], datetime] = datetime.now):
        self._real = real
        self.days = 0                   # how far ahead of the real time

    def now(self) -> datetime:
        return self._real() + timedelta(days=self.days)

    def advance(self, days: int = 1):
        self.days += days
