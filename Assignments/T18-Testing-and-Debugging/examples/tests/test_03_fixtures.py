"""
Example 03 - Fixtures: Fresh Parts for Every Test
=================================================
The service needs a repository and a clock. Instead of building them in
every test, conftest.py has FIXTURES that build them; a test names the
ones it wants as parameters:

    def test_receive_adds(service, arduino):
        ...

Each test gets brand-new ones, so tests can run in any order, alone or
together, and never see each other's items. That's the most important
property a test suite has: a test that passes alone but fails after
another one is worse than no test.

Every test here has the same three parts (Arrange, Act, Assert):

    arrange    set up the situation        (often done by the fixtures)
    act        do ONE thing                (one service call)
    assert     check what should be true   (the result, and what's saved)

The clock is a FakeClock (conftest.py): Module 15's dependency injection
is what makes "every movement is stamped with the time" testable.
"""

import pytest

from inventory.errors import DuplicateSku, InsufficientStock, InventoryError, NotFound, ValidationError
from inventory.models import CREATE, ISSUE, RECEIVE, Item


def test_receive_adds_to_the_quantity(service, arduino):
    item = service.receive("ELC-101", 4, "Order #1042")       # act

    assert item.quantity == 12                                 # the answer...
    assert service.item("ELC-101").quantity == 12              # ...and what was SAVED


def test_issuing_more_than_there_is_is_refused_and_saves_nothing(service, arduino):
    with pytest.raises(InsufficientStock) as caught:
        service.issue("ELC-101", 9)

    assert caught.value.available == 8
    assert service.item("ELC-101").quantity == 8               # nothing changed
    assert [m.kind for m in service.history("ELC-101")] == [CREATE]


@pytest.mark.parametrize("quantity", [0, -1])
def test_you_must_move_at_least_one(service, arduino, quantity):
    with pytest.raises(ValidationError, match="at least 1"):
        service.receive("ELC-101", quantity)


def test_an_unknown_sku_is_not_found(service):
    with pytest.raises(NotFound):
        service.issue("XYZ-999", 1)


def test_a_used_sku_is_refused(service, arduino):
    with pytest.raises(DuplicateSku):
        service.create(Item("elc-101", "Another Arduino", "Electronics"))      # same SKU, other case


def test_every_change_is_in_the_history_newest_first(service, arduino, clock):
    clock.advance(minutes=5)
    service.receive("ELC-101", 4, "Order #1042")
    clock.advance(hours=2)
    service.issue("ELC-101", 2, "Robotics club")

    history = service.history("ELC-101")

    assert [(m.kind, m.change, m.note) for m in history] == [
        (ISSUE, -2, "Robotics club"), (RECEIVE, 4, "Order #1042"), (CREATE, 8, "")]
    assert [m.at.strftime("%H:%M") for m in history] == ["14:05", "12:05", "12:00"]   # the fake clock's times


def test_a_count_needs_a_reason(service, arduino):
    with pytest.raises(ValidationError) as caught:
        service.adjust("ELC-101", 7, "   ")
    assert caught.value.field == "note"


def test_counting_the_same_number_records_nothing(service, arduino):
    service.adjust("ELC-101", 8, "Stock count")
    assert len(service.history("ELC-101")) == 1


def test_only_an_empty_item_can_be_deleted(service, arduino):
    with pytest.raises(InventoryError, match="still has 8"):
        service.delete("ELC-101")

    service.adjust("ELC-101", 0, "Lent to the robotics lab")
    service.delete("ELC-101")

    assert service.items() == []


def test_summary_counts_with_the_same_low_rule_as_the_items(stocked):
    summary = stocked.summary()

    assert (summary.items, summary.units, summary.low) == (3, 11, 2)
    assert summary.low == sum(1 for item in stocked.items() if item.is_low)


def test_filters_combine(stocked):
    assert [i.sku for i in stocked.items(category="Electronics", low_only=True)] == ["ELC-103"]
    assert [i.sku for i in stocked.items(query="saf")] == ["SAF-301"]


def test_the_fixtures_are_fresh_for_every_test(service):
    # Other tests added items to THEIR service. If any leaked in here, this would fail.
    assert service.items() == []
