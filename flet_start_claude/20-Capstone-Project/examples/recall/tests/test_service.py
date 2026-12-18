"""The rules, on a memory repository and a fake clock (Module 18: fixtures and fakes)."""

from datetime import date

import pytest

from recall.errors import DuplicateName, LibraryError, ValidationError
from recall.models import AGAIN, EASY, GOOD, HARD, LibraryDeck
from recall.sample import seed


def test_deck_names_are_cleaned_and_checked(service):
    deck = service.create_deck("  Big   O  ", "")
    assert deck.name == "Big O"
    with pytest.raises(DuplicateName):
        service.create_deck("big o")
    with pytest.raises(ValidationError, match="name"):
        service.create_deck("   ")


@pytest.mark.parametrize("length, ok", [(40, True), (41, False)])
def test_a_deck_name_can_have_40_characters(service, length, ok):
    if ok:
        assert service.create_deck("x" * length)
    else:
        with pytest.raises(ValidationError, match="At most 40"):
            service.create_deck("x" * length)


def test_the_same_question_cannot_be_in_a_deck_twice(service, deck):
    with pytest.raises(ValidationError, match="already has that question"):
        service.add_card(deck.id, "binary SEARCH?", "Something else")
    other = service.create_deck("Other")
    assert service.add_card(other.id, "Binary search?", "O(log n)")       # another deck is fine


def test_editing_a_card_may_keep_its_own_question(service, deck):
    card = service.cards(deck.id)[0]
    assert service.edit_card(card.id, card.front, "O(log₂ n)").back == "O(log₂ n)"


def test_search_finds_every_word_in_the_question_or_the_answer(service, deck):
    assert [c.front for c in service.cards(deck.id, "log")] == ["Binary search?", "Merge sort?"]
    assert [c.front for c in service.cards(deck.id, "sort n")] == ["Merge sort?"]


def test_a_new_deck_offers_its_new_cards(service, deck):
    [summary] = service.overview()
    assert (summary.total, summary.new, summary.due) == (3, 3, 0)
    assert [c.front for c in service.study_queue(deck.id)] == ["Binary search?", "Linear search?", "Merge sort?"]


def test_new_cards_per_day_are_limited_and_the_limit_resets_tomorrow(service, deck, clock):
    service.save_settings("2", "", "system")
    first, second = service.study_queue(deck.id)
    service.answer(first.id, GOOD)
    assert [c.id for c in service.study_queue(deck.id)] == [second.id]     # 1 of 2 new used
    service.answer(second.id, GOOD)
    assert service.study_queue(deck.id) == []
    assert service.overview()[0].new == 0
    clock.advance(days=1)                                                   # both due, and 2 new allowed again
    assert len(service.study_queue(deck.id)) == 3


def test_due_cards_come_first_most_overdue_first(service, deck, clock):
    a, b, c = service.cards(deck.id)
    service.answer(a.id, EASY)                  # due in 4 days
    service.answer(b.id, GOOD)                  # due tomorrow
    clock.advance(days=5)
    assert [x.id for x in service.study_queue(deck.id)] == [b.id, a.id, c.id]


def test_an_answer_is_saved_with_its_review(service, deck, repo):
    card = service.cards(deck.id)[0]
    updated = service.answer(card.id, HARD)
    assert (updated.due, updated.reps) == (date(2026, 12, 19), 1)
    [review] = repo.reviews(since=service.now())
    assert (review.rating, review.was_new, review.interval) == (HARD, True, 1)


def test_stats_streak_retention_and_forecast(service, deck, clock):
    a, b, c = service.cards(deck.id)
    for card in (a, b, c):
        service.answer(card.id, GOOD)            # Fri: 3 new cards, due Sat
    clock.advance(days=1)
    service.answer(a.id, GOOD)                   # Sat: remembered
    service.answer(b.id, AGAIN)                  # Sat: forgotten
    stats = service.stats()
    assert stats.streak == 2
    assert stats.reviews_today == 2
    assert stats.retention == 0.5                # new cards don't count
    assert stats.last_7_days[-2:] == ((date(2026, 12, 18), 3), (date(2026, 12, 19), 2))
    assert stats.next_7_days[0] == (date(2026, 12, 19), 2)    # b (again today) and c (due today)


def test_a_streak_survives_until_today_is_over(service, deck, clock):
    service.answer(service.cards(deck.id)[0].id, GOOD)
    clock.advance(days=1)
    assert service.stats().streak == 1          # nothing yet today: yesterday still counts
    clock.advance(days=1)
    assert service.stats().streak == 0


def test_a_library_deck_is_added_once(service):
    info = LibraryDeck("sql", "SQL basics", "", 1)
    deck = service.add_library_deck(info, [("What does SELECT do?", "Reads rows")])
    assert deck.source == "sql" and service.library_sources() == {"sql"}
    with pytest.raises(DuplicateName, match="already in your decks"):
        service.add_library_deck(info, [("Q", "A")])


def test_a_library_deck_gets_a_new_name_if_yours_is_taken(service):
    service.create_deck("SQL basics")
    deck = service.add_library_deck(LibraryDeck("sql", "SQL basics", "", 1), [("Q", "A")])
    assert deck.name == "SQL basics (2)"


def test_a_library_card_that_breaks_the_rules_stops_the_whole_import(service):
    with pytest.raises(LibraryError):
        service.add_library_deck(LibraryDeck("x", "X", "", 2), [("Q", "A"), ("", "no question")])
    assert service.overview() == []


@pytest.mark.parametrize("new_per_day, url, field", [
    ("101", "", "new_per_day"), ("-1", "", "new_per_day"), ("ten", "", "new_per_day"),
    ("10", "ftp://decks", "library_url"), ("10", "decks.example.edu", "library_url"),
])
def test_bad_settings_are_refused(service, new_per_day, url, field):
    with pytest.raises(ValidationError) as refused:
        service.save_settings(new_per_day, url, "system")
    assert refused.value.field == field


def test_the_samples_go_through_the_rules(service):
    assert seed(service) == 16
    assert [s.deck.name for s in service.overview()] == ["Flet course review", "Python basics"]
