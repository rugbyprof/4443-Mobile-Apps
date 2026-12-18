"""
Part B - screen tests for gym_app.py
====================================
Three members have reported bugs (README, Part B). For each one:

    1. Write a test here that does what the member did and checks what
       SHOULD happen.
    2. Run it and watch it FAIL. (If it passes, it isn't testing the bug.)
    3. Fix gym_app.py. Run it again: it passes, and it stays as a guard.

The `app` fixture starts the real app at Fri 18 Dec 09:00 with today's
sample classes. Each card has key="class-<id>":

    card = app.find(key="class-yoga")
    await app.tap(text="Book", within=card)
    app.exists(text="You're booked", within=app.find(key="class-yoga"))   # find the card again after a tap
    app.snack                                                             # the SnackBar's words
    await app.enter_text("Ben", label="Your name")
"""

import pytest

from apptest import AppTester
from gym_app import GymApp, build_service


@pytest.fixture
async def app(clock):
    """The app on today's sample classes, at Fri 18 Dec 09:00. Ana is the member.

    spin     08:50  has started             yoga     12:00  4 of 10 spots left
    hiit     17:00  full, 1 waiting         pilates  Sat 09:00  Ana is booked
    boxing   Sun 27 Dec 18:00, booking hasn't opened
    """
    async with AppTester.start(component=GymApp, args=(build_service(clock),)) as tester:
        yield tester


# --- Example ----------------------------------------------------------------------------

async def test_the_classes_are_listed_soonest_first(app):
    names = [t for t in app.texts() if t in {"Spin", "Yoga", "HIIT", "Pilates", "Boxing"}]
    assert names == ["Spin", "Yoga", "HIIT", "Pilates", "Boxing"]
    assert app.exists(text="1 of 3 classes booked")


# --- TODO -------------------------------------------------------------------------------
# B1  "I booked yoga, then cancelled it. The SnackBar said Cancelled Yoga, but the card
#      still says I'm booked and still shows 3 spots left."
#
# B2  "I tapped Join waitlist on HIIT and it said 'Booked HIIT'. I turned up and I
#      wasn't on the list! It should tell me I'm on the waitlist, and which place I am."
#
# B3  "I tapped Book on the spin class (it had already started) and the whole app turned
#      into a red error screen." (Try Boxing, and Book with no name, too.)
