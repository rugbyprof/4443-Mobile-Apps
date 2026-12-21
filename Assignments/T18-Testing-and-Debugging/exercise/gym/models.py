"""models.py - plain data, no rules about time (those need the clock: service.py)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class GymClass:
    id: str                 # "yoga-1215"
    name: str               # "Yoga"
    coach: str
    starts: datetime
    minutes: int
    capacity: int

    @property
    def ends(self) -> datetime:
        return self.starts + timedelta(minutes=self.minutes)


@dataclass(frozen=True)
class Booking:
    class_id: str
    member: str
    made_at: datetime
    waitlisted: bool = False


def same_member(a: str, b: str) -> bool:
    """Names match ignoring case and spaces at the ends: 'ana ' is 'Ana'."""
    return a.strip().casefold() == b.strip().casefold()


def when(moment: datetime) -> str:
    """datetime(2026, 12, 18, 7, 0) -> 'Fri 18 Dec 07:00'"""
    return f"{moment:%a} {moment.day} {moment:%b %H:%M}"
