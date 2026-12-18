"""
Example 01 - First Tests
========================
A test is a function whose name starts with `test_`, in a file whose
name starts with `test_`. It does something and `assert`s what should
be true. That's all pytest needs: no classes, no special asserts.

    pytest examples/tests/test_01_first_tests.py         this file
    pytest examples -v                                   every test, one line each
    pytest examples -k low                               only tests with "low" in the name
    pytest examples -x                                   stop at the first failure

Read a failure from the BOTTOM: pytest shows the assert that failed and
the values on each side of it. Make one fail on purpose: delete the
@pytest.mark.skip line above test_this_one_fails_on_purpose and run again.
"""

import pytest

from inventory.forms import money
from inventory.models import Item, item_problems, normalize_sku


def test_an_item_at_its_reorder_level_is_low():
    item = Item("ELC-101", "Arduino Uno", "Electronics", quantity=4, reorder_level=4)
    assert item.is_low


def test_an_item_above_its_reorder_level_is_not_low():
    item = Item("ELC-101", "Arduino Uno", "Electronics", quantity=5, reorder_level=4)
    assert not item.is_low


def test_value_is_quantity_times_unit_cost():
    item = Item("ELC-101", "Arduino Uno", "Electronics", quantity=8, unit_cost_cents=2450)
    assert item.value_cents == 19600


def test_sku_is_tidied():
    assert normalize_sku("  elc-101 ") == "ELC-101"


def test_money_puts_commas_and_two_decimals():
    assert money(123456) == "$1,234.56"
    assert money(5) == "$0.05"


def test_a_blank_item_breaks_three_rules():
    problems = item_problems(Item("", "", ""))
    # A message after the comma is shown when the assert fails: say what you expected and why.
    assert set(problems) == {"sku", "name", "category"}, f"every required field should complain: {problems}"


@pytest.mark.skip(reason="delete this line to see what a failure looks like")
def test_this_one_fails_on_purpose():
    item = Item("PRT-201", "PLA filament", "3D printing", quantity=2, reorder_level=3, unit_cost_cents=2199)
    assert item.value_cents == 4400        # 2 x 21.99 is 43.98: pytest will show 4398 == 4400
