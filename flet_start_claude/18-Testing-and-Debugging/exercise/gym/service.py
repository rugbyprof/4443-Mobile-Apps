"""
service.py - the booking rules
==============================
    Booking opens BOOKING_OPENS (7 days) before a class starts, and
    closes when it starts.
    A member can't be on the same class twice (booked or waiting; names
    match ignoring case).
    If there's a space, the member is booked; if not, they join the
    waitlist. The waitlist has no limit.
    A member can have at most MAX_UPCOMING (3) upcoming classes BOOKED.
    Waitlist places don't count, and neither do classes that have started.
    A booked place can be cancelled up to CANCEL_DEADLINE (2 hours)
    before the start: exactly 2 hours before is still fine.
    A waitlist place can be given up any time before the start.
    When a booked place is cancelled, the person who joined the waitlist
    FIRST gets it.

`clock` is a function that returns "now" (datetime.now in the app; a
fake in the tests, so a test can stand at any moment it likes).
"""

from __future__ import annotations

import logging
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Callable

from .errors import (AlreadyBooked, BookingClosed, CancelTooLate, NotBooked, NotFound,
                     TooManyBookings, ValidationError)
from .models import Booking, GymClass, same_member, when
from .repository import MemoryRepository

BOOKING_OPENS = timedelta(days=7)
CANCEL_DEADLINE = timedelta(hours=2)
MAX_UPCOMING = 3

log = logging.getLogger(__name__)


class GymService:
    def __init__(self, repo: MemoryRepository, clock: Callable[[], datetime] = datetime.now):
        self._repo = repo
        self._clock = clock

    # --- the timetable ---------------------------------------------------------------
    def add_class(self, class_id: str, name: str, coach: str, starts: datetime,
                  minutes: int, capacity: int) -> GymClass:
        if not name.strip():
            raise ValidationError("Give the class a name")
        if minutes < 1 or capacity < 1:
            raise ValidationError("A class needs at least 1 minute and 1 space")
        if self._repo.get_class(class_id):
            raise ValidationError(f"There's already a class {class_id}")
        gym_class = GymClass(class_id, name.strip(), coach.strip(), starts, minutes, capacity)
        self._repo.add_class(gym_class)
        return gym_class

    def classes(self) -> list[GymClass]:
        """Every class, soonest first."""
        return sorted(self._repo.all_classes(), key=lambda c: c.starts)

    def get(self, class_id: str) -> GymClass:
        gym_class = self._repo.get_class(class_id)
        if gym_class is None:
            raise NotFound(f"No class {class_id}")
        return gym_class

    def has_started(self, class_id: str) -> bool:
        return self._clock() >= self.get(class_id).starts

    def booking_opens(self, class_id: str) -> datetime:
        return self.get(class_id).starts - BOOKING_OPENS

    # --- who's on a class ------------------------------------------------------------
    def roster(self, class_id: str) -> list[Booking]:
        """The members with a place, in the order they got it."""
        return [b for b in self._repo.bookings_for(class_id) if not b.waitlisted]

    def waitlist(self, class_id: str) -> list[Booking]:
        """The members waiting, first to join first."""
        waiting = [b for b in self._repo.bookings_for(class_id) if b.waitlisted]
        return sorted(waiting, key=lambda b: b.made_at)

    def spots_left(self, class_id: str) -> int:
        return max(0, self.get(class_id).capacity - len(self.roster(class_id)))

    def position(self, class_id: str, member: str) -> int | None:
        """0 if `member` has a place, 1, 2... for their place in the queue, None if neither."""
        if any(same_member(b.member, member) for b in self.roster(class_id)):
            return 0
        for i, b in enumerate(self.waitlist(class_id)):
            if same_member(b.member, member):
                return i + 1
        return None

    def upcoming(self, member: str) -> list[GymClass]:
        """Classes `member` has a place on (not waiting) that haven't started, soonest first."""
        now = self._clock()
        ids = {b.class_id for b in self._repo.bookings_of(member) if not b.waitlisted}
        return [c for c in self.classes() if c.starts > now and c.id in ids]

    # --- booking and cancelling ------------------------------------------------------
    def book(self, class_id: str, member: str) -> Booking:
        """A place if there's one, else a waitlist place. Check .waitlisted on the result."""
        member = member.strip()
        if not member:
            raise ValidationError("Enter your name")
        gym_class = self.get(class_id)
        now = self._clock()
        if now >= gym_class.starts:
            raise BookingClosed("This class has already started")
        opens = gym_class.starts - BOOKING_OPENS
        if now < opens:
            raise BookingClosed(f"Booking opens {when(opens)}")
        if any(same_member(b.member, member) for b in self._repo.bookings_for(class_id)):
            raise AlreadyBooked(f"{member} is already on {gym_class.name}")

        if len(self.roster(class_id)) < gym_class.capacity:
            if len(self.upcoming(member)) >= MAX_UPCOMING:
                raise TooManyBookings(f"{member} already has {MAX_UPCOMING} classes booked")
            booking = Booking(class_id, member, now)
        else:
            booking = Booking(class_id, member, now, waitlisted=True)
        self._repo.add_booking(booking)
        log.info("%s %s on %s", member, "waiting" if booking.waitlisted else "booked", class_id)
        return booking

    def cancel(self, class_id: str, member: str) -> Booking | None:
        """Give up a place. Returns the booking of whoever moved up from the waitlist, if anyone."""
        gym_class = self.get(class_id)
        now = self._clock()
        mine = [b for b in self._repo.bookings_for(class_id) if same_member(b.member, member)]
        if not mine:
            raise NotBooked(f"{member.strip()} isn't on {gym_class.name}")
        booking = mine[0]
        if now >= gym_class.starts:
            raise CancelTooLate("This class has already started")
        deadline = gym_class.starts - CANCEL_DEADLINE
        if not booking.waitlisted and now > deadline:
            raise CancelTooLate(f"Too late to cancel: the deadline was {when(deadline)}")

        self._repo.remove_booking(booking)
        log.info("%s cancelled %s", booking.member, class_id)
        if booking.waitlisted:
            return None
        waiting = self.waitlist(class_id)
        if not waiting:
            return None
        promoted = replace(waiting[0], waitlisted=False)
        self._repo.replace_booking(promoted)
        log.info("%s moved up from the waitlist on %s", promoted.member, class_id)
        return promoted
