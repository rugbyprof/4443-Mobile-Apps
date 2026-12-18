"""
Example 05 - Testing the View Model
===================================
InventoryState is what the screens read and what their buttons call
(Module 15). Testing it is almost as good as testing the screens, and
much simpler: commands take TEXT (what the user typed) and return an
Outcome. No page, no clicks.

    outcome = state.move("ELC-101", ISSUE, "50")
    outcome.errors == {"quantity": "Only 8 in stock"}

Check three things for every command:
    the Outcome            ok, the message for the SnackBar, or the errors by field
    the screen data        items, summary: did they refresh (or rightly not)?
    what was saved         ask the service: is the change really there?
"""

import pytest

from inventory.forms import fields_from_item
from inventory.models import ADJUST, ISSUE, RECEIVE


def test_a_good_command_says_what_happened_and_refreshes(state):
    before = state.revision

    outcome = state.move("ELC-101", RECEIVE, "4", "Order #1042")

    assert outcome.ok
    assert outcome.message == "Received 4 × Arduino Uno"
    assert state.revision == before + 1
    assert state.summary.units == 15


@pytest.mark.parametrize("kind, text, note, errors", [
    (ISSUE, "two", "", {"quantity": "Enter a whole number"}),          # forms stopped it
    (ISSUE, "50", "", {"quantity": "Only 8 in stock"}),               # the service stopped it
    (ISSUE, "0", "", {"quantity": "Must be at least 1"}),
    (ADJUST, "7", "", {"note": "Say why the count changed"}),         # a different field
])
def test_a_refused_command_puts_the_message_under_the_right_field(state, kind, text, note, errors):
    before = (state.revision, state.summary)

    outcome = state.move("ELC-101", kind, text, note)

    assert outcome.errors == errors
    assert (state.revision, state.summary) == before            # nothing refreshed, nothing changed


def test_a_problem_that_isnt_about_a_field_goes_under_the_form(state):
    outcome = state.delete("ELC-101")
    assert list(outcome.errors) == ["form"]
    assert "still has 8" in outcome.errors["form"]


def test_a_new_item_form_reports_every_problem(state):
    outcome = state.create({"sku": "x", "name": "", "category": "Tools", "quantity": "lots"})
    assert set(outcome.errors) == {"sku", "name", "quantity"}


def test_editing_keeps_the_quantity_and_the_exact_cost(state, stocked):
    item = stocked.item("ELC-101")

    outcome = state.edit("ELC-101", {**fields_from_item(item), "unit_cost": "4.35", "quantity": "999"})

    assert outcome.ok
    saved = stocked.item("ELC-101")
    assert (saved.unit_cost_cents, saved.quantity) == (435, 8)      # Module 15's monolith said 434


def test_search_and_filters_refresh_the_list(state):
    state.search("board")
    assert [i.sku for i in state.items] == ["ELC-103"]

    state.search("")
    state.show_low_only(True)
    assert [i.sku for i in state.items] == ["ELC-103", "SAF-301"]

    state.choose_category("Safety")
    assert [i.sku for i in state.items] == ["SAF-301"]


def test_an_unknown_sku_is_none_not_a_crash(state):
    assert state.item("NOP-000") is None
    assert state.history("NOP-000") == []


def test_a_bug_is_not_hidden_as_a_message(state):
    # The view model catches InventoryError only. A real bug must still blow up loudly.
    with pytest.raises(ZeroDivisionError):
        state._run(lambda: 1 / 0, str)
