"""
Tests for 09_bug_hunt.py - The Bill Splitter's Known Bugs
=========================================================
The first few tests pass: that part of the app works. The ones marked

    @pytest.mark.xfail(strict=True, reason="BUG n ...")

describe what SHOULD happen and fail today. pytest reports them as
"xfailed" (x), which is not a red failure: the suite stays green while
everyone knows about the bug.

Fix a bug and its test starts passing. Because of strict=True, pytest
then reports XPASS(strict) as a FAILURE, telling you to delete the mark.
(Without strict, a fixed bug would pass quietly and the mark would stay
forever, hiding the next time it breaks.)

`raises=ZeroDivisionError` on BUG 1 says exactly HOW it fails today. If
it starts failing some other way, that's a real failure, not an xfail.
"""

import importlib

import pytest

from apptest import AppTester

bills = importlib.import_module("09_bug_hunt")     # a file name can't start with a digit in `import`


# --- What works ------------------------------------------------------------------------

@pytest.mark.parametrize("text, cents", [("12", 1200), ("$12.50", 1250), (" 0.5 ", 50), ("0", 0)])
def test_parse_amount_reads_simple_amounts(text, cents):
    assert bills.parse_amount(text) == cents


@pytest.mark.parametrize("text, words", [("", "Enter"), ("lunch", "number"), ("-5", "negative")])
def test_parse_amount_explains_bad_input(text, words):
    with pytest.raises(ValueError, match=words):
        bills.parse_amount(text)


@pytest.mark.parametrize("cents, tip, total", [(10000, 0, 10000), (10000, 15, 11500), (999, 15, 1149)])
def test_with_tip(cents, tip, total):
    assert bills.with_tip(cents, tip) == total


def test_an_even_split():
    assert bills.split(1000, 2) == [500, 500]


async def test_the_screen_shows_the_split():
    async with AppTester.start(component=bills.BillSplitter) as app:
        await app.enter_text("100", label="Bill total")
        assert app.exists(text="Total with tip $115.00")          # 15% is chosen at the start
        assert app.texts().count("$57.50") == 2


# --- The known bugs --------------------------------------------------------------------

@pytest.mark.xfail(raises=ZeroDivisionError, strict=True, reason="BUG 1: split() divides by zero people")
def test_split_refuses_zero_people():
    with pytest.raises(ValueError, match="at least 1"):
        bills.split(1000, 0)


@pytest.mark.xfail(strict=True, reason="BUG 1: the - button still works at 1 person (tap it: crash)")
async def test_the_minus_button_stops_at_one_person():
    async with AppTester.start(component=bills.BillSplitter) as app:
        await app.enter_text("40", label="Bill total")
        await app.tap(tooltip="One fewer")                     # 2 -> 1

        assert app.exists(text="Person 1") and not app.exists(text="Person 2")
        assert app.find(tooltip="One fewer").disabled           # so there's no way to reach 0


@pytest.mark.xfail(strict=True, reason="BUG 2: float maths turns 4.35 into 434 cents")
@pytest.mark.parametrize("text, cents", [("4.35", 435), ("0.29", 29), ("19.99", 1999), ("1.15", 115)])
def test_parse_amount_is_exact_to_the_cent(text, cents):
    assert bills.parse_amount(text) == cents


@pytest.mark.xfail(strict=True, reason="BUG 3: the remainder cents are dropped")
@pytest.mark.parametrize("total, people", [(10000, 3), (1001, 2), (5, 4), (11500, 7)])
def test_the_shares_add_up_to_the_total(total, people):
    shares = bills.split(total, people)
    assert sum(shares) == total                     # nobody pays less than the bill
    assert max(shares) - min(shares) <= 1           # and it's as fair as cents allow


@pytest.mark.xfail(strict=True, reason="BUG 4: choosing a tip recalculates with the OLD tip")
async def test_choosing_a_tip_updates_the_total():
    async with AppTester.start(component=bills.BillSplitter) as app:
        await app.enter_text("100", label="Bill total")
        await app.choose("20")
        assert app.exists(text="Total with tip $120.00")
