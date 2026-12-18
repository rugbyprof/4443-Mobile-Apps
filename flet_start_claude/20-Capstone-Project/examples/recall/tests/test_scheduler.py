"""The scheduling rule: pure functions, so tables of cases (Module 18, parametrize)."""

from datetime import date

import pytest

from recall.models import AGAIN, EASY, GOOD, HARD, Card
from recall.scheduler import MAX_INTERVAL, MIN_EASE, answer, interval_text, next_interval

TODAY = date(2026, 12, 18)
NEW = Card(1, "Q", "A")


def studied(interval: int, ease: float = 2.5, reps: int = 3) -> Card:
    return Card(1, "Q", "A", due=TODAY, interval=interval, ease=ease, reps=reps)


@pytest.mark.parametrize("rating, days", [(AGAIN, 0), (HARD, 1), (GOOD, 1), (EASY, 4)],
                         ids=["again", "hard", "good", "easy"])
def test_a_new_card(rating, days):
    assert next_interval(NEW, rating) == (days, 2.5)


@pytest.mark.parametrize("card, rating, expected", [
    (studied(10), GOOD, (25, 2.5)),                  # 10 × 2.5
    (studied(10), HARD, (12, 2.35)),                 # 10 × 1.2, ease - 0.15
    (studied(10), EASY, (32, 2.65)),                 # 10 × 2.5 × 1.3 = 32.5 -> 32, ease + 0.15
    (studied(10), AGAIN, (0, 2.3)),                  # forgotten: today, ease - 0.2
    (studied(1, ease=1.3), GOOD, (2, 1.3)),          # at least one day more than before
    (studied(0, ease=2.3), GOOD, (2, 2.3)),          # relearning after Again: round(1 × 2.3)
    (studied(10, ease=1.4), AGAIN, (0, MIN_EASE)),   # ease never drops below 1.3
    (studied(300), GOOD, (MAX_INTERVAL, 2.5)),       # never more than a year
    (studied(300), EASY, (MAX_INTERVAL, 2.65)),
], ids=["good", "hard", "easy", "again", "good-at-least-plus-one", "relearn", "min-ease", "max-good", "max-easy"])
def test_a_studied_card(card, rating, expected):
    assert next_interval(card, rating) == expected


def test_easy_is_always_longer_than_good():
    for interval in (0, 1, 2, 5, 30, 200):
        card = studied(interval, ease=1.3)
        assert next_interval(card, EASY)[0] > next_interval(card, GOOD)[0]


def test_answer_moves_the_due_date_and_counts():
    card = answer(studied(10), GOOD, TODAY)
    assert (card.due, card.reps, card.lapses) == (date(2027, 1, 12), 4, 0)


def test_forgetting_counts_a_lapse_but_a_new_card_cannot_lapse():
    assert answer(studied(10), AGAIN, TODAY).lapses == 1
    assert answer(NEW, AGAIN, TODAY).lapses == 0


def test_a_bad_rating_is_refused():
    with pytest.raises(ValueError):
        next_interval(NEW, 5)


@pytest.mark.parametrize("days, text", [(0, "today"), (1, "1 day"), (2, "2 days"), (29, "29 days"),
                                        (30, "1 mo"), (45, "1.5 mo"), (364, "12.1 mo"), (365, "1 yr")])
def test_interval_text(days, text):
    assert interval_text(days) == text
