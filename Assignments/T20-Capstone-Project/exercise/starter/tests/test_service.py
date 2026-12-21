"""The rules (STARTER: replace these with tests of YOUR rules, on the line and one past it)."""

import pytest

from app.errors import ValidationError


def test_a_title_is_cleaned(service):
    assert service.add("  Shopping   list ", "milk").title == "Shopping list"


@pytest.mark.parametrize("length, ok", [(60, True), (61, False)])
def test_a_title_can_have_60_characters(service, length, ok):
    if ok:
        assert service.add("x" * length)
    else:
        with pytest.raises(ValidationError, match="At most 60"):
            service.add("x" * length)


def test_search_finds_every_word(service):
    service.add("Shopping", "milk and eggs")
    service.add("Homework", "maths: page 12")
    assert [n.title for n in service.notes("milk eggs")] == ["Shopping"]
    assert service.notes("milk maths") == []


def test_newest_notes_come_first(service, clock):
    service.add("First")
    clock.advance(minutes=1)
    service.add("Second")
    assert [n.title for n in service.notes()] == ["Second", "First"]
