"""sample.py - a believable day at the gym, around whatever time it is now."""

from __future__ import annotations

from datetime import datetime, timedelta

from .models import Booking
from .service import GymService

REGULARS = ["Ben", "Chloe", "Dev", "Ema", "Femi", "Gus", "Hana", "Ivan"]


def seed(service: GymService, now: datetime, member: str = "Ana") -> None:
    """Five classes: one that has started, two later today (one full), tomorrow, and one not open yet."""
    base = now.replace(second=0, microsecond=0) - timedelta(minutes=now.minute % 5)
    tomorrow_9 = (base + timedelta(days=1)).replace(hour=9, minute=0)
    next_week = (base + timedelta(days=9)).replace(hour=18, minute=0)

    service.add_class("spin", "Spin", "Marco", base - timedelta(minutes=10), 45, 12)
    service.add_class("yoga", "Yoga", "Priya", base + timedelta(hours=3), 60, 10)
    service.add_class("hiit", "HIIT", "Jordan", base + timedelta(hours=8), 30, 4)
    service.add_class("pilates", "Pilates", "Sam", tomorrow_9, 50, 8)
    service.add_class("boxing", "Boxing", "Lee", next_week, 60, 10)

    for name in REGULARS[:6]:
        service.book("yoga", name)
    for name in REGULARS[:5]:              # 4 places, so the 5th is waiting
        service.book("hiit", name)
    for name in REGULARS[6:]:
        service.book("pilates", name)
    service.book("pilates", member)

    # The spin class started before "now", so the rules won't take bookings for it:
    # its riders go straight into the repository.
    for minutes_ago, name in enumerate(REGULARS[:7], start=60):
        service._repo.add_booking(Booking("spin", name, base - timedelta(minutes=minutes_ago)))
