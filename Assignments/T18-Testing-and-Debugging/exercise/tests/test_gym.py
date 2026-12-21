"""
Part A - tests for the booking rules (gym/service.py)
=====================================================
The rules are in gym/service.py's docstring. The code is believed to be
right; your tests are how anyone will KNOW, now and after every change.

Three example tests are done. Write the rest (the TODO list below is a
guide, not a limit), then run the grader:

    python -m pytest              every test, from the exercise folder
    python -m pytest -k cancel    only tests with "cancel" in their name
    python grade.py               Step 2 breaks one rule at a time and checks a test notices

Fixtures (tests/conftest.py): clock, service, add_class. For example:

    def test_something(service, add_class, clock):
        spin = add_class(capacity=2, hours=5)      # starts 5 hours from NOW (Fri 18 Dec 09:00)
        service.book(spin.id, "Ana")
        clock.advance(hours=3)                     # now it's 12:00

Test every limit ON the line and one step past it: a class exactly
7 days away AND 7 days and a minute away; cancelling exactly 2 hours
before AND 1 hour 59 minutes before. That's where bugs hide.
"""

from datetime import timedelta

import pytest

from gym.errors import (AlreadyBooked, BookingClosed, CancelTooLate, NotBooked, NotFound,
                        TooManyBookings, ValidationError)


# --- Examples ---------------------------------------------------------------------------

def test_a_member_gets_a_place(service, add_class):
    spin = add_class(hours=5)

    booking = service.book(spin.id, "Ana")

    assert not booking.waitlisted
    assert service.position(spin.id, "Ana") == 0
    assert service.spots_left(spin.id) == 9


def test_an_unknown_class_is_not_found(service):
    with pytest.raises(NotFound):
        service.book("nope", "Ana")


def test_a_name_is_required(service, add_class):
    spin = add_class(hours=5)
    with pytest.raises(ValidationError, match="name"):
        service.book(spin.id, "   ")


# --- TODO -------------------------------------------------------------------------------
# A1  When booking is open
#       - a class 7 days and 1 minute away can't be booked yet (BookingClosed, "Booking opens ...")
#       - one minute later (exactly 7 days before) it can
#       - a class can't be booked at the moment it starts, or after
#
# A2  No double booking
#       - "Ana" then "ana" (or "  ANA ") on the same class: AlreadyBooked   (parametrize!)
#       - someone on the waitlist can't book the same class again either
#
# A3  Capacity and the waitlist
#       - a class of 2: the 2nd member still gets a place, the 3rd is waitlisted
#       - waitlist positions are 1, 2, 3... in the order people joined (position(); None if not on it)
#
# A4  At most 3 upcoming booked classes
#       - the 4th booking is refused (TooManyBookings), and nothing is saved
#       - waitlist places don't count: 2 booked + 1 waiting, the next booking works
#       - classes that have started don't count (use clock.advance)
#
# A5  Cancelling
#       - exactly 2 hours before is fine; a minute later is CancelTooLate
#       - a waitlist place can be given up after that deadline
#       - cancelling a class you're not on: NotBooked
#
# A6  Moving up from the waitlist
#       - when a booked member cancels, the FIRST to join the waitlist gets the place,
#         and everyone behind them moves up one (join at different times: clock.advance)
#       - when someone leaves the waitlist, nobody gets promoted
