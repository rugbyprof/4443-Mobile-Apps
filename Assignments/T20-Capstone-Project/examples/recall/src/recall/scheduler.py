"""
scheduler.py - when should a card come back?
============================================
Spaced repetition: a card you remember comes back LATER each time, and a
card you forget comes back soon. After each answer the user rates how it
went, and the card gets a new interval (in days) and a new due date:

    rating   a new card    a card studied before (interval i, ease e)
    Again    today         today (forgotten: lapses + 1, ease - 0.20)
    Hard     1 day         i × 1.2                 (ease - 0.15)
    Good     1 day         i × e    (at least i + 1)
    Easy     4 days        i × e × 1.3   (at least Good + 1; ease + 0.15)

Ease starts at 2.5 and never drops below 1.3. No interval is longer than
365 days. A card answered Again in a study session comes back later in
the SAME session (interval 0 = due today).

This is a simplified SM-2, the method many flashcard apps grew from. The
whole rule is these few pure functions: no clock (`today` is passed in),
no storage, no screen. That's what makes it easy to test with a table of
cases (tests/test_scheduler.py).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date, timedelta

from .models import AGAIN, EASY, GOOD, HARD, RATINGS, Card

START_EASE = 2.5
MIN_EASE = 1.3
MAX_INTERVAL = 365
NEW_INTERVALS = {AGAIN: 0, HARD: 1, GOOD: 1, EASY: 4}


def next_interval(card: Card, rating: int) -> tuple[int, float]:
    """(interval in days, ease) after answering `card` with `rating`."""
    if rating not in RATINGS:
        raise ValueError(f"rating must be one of {RATINGS}, not {rating!r}")
    if card.is_new:
        return NEW_INTERVALS[rating], card.ease

    base = max(card.interval, 1)
    good = min(max(base + 1 if card.interval else 1, round(base * card.ease)), MAX_INTERVAL)
    if rating == AGAIN:
        return 0, max(MIN_EASE, round(card.ease - 0.20, 2))
    if rating == HARD:
        return min(max(1, round(base * 1.2)), MAX_INTERVAL), max(MIN_EASE, round(card.ease - 0.15, 2))
    if rating == GOOD:
        return good, card.ease
    return min(max(good + 1, round(base * card.ease * 1.3)), MAX_INTERVAL), round(card.ease + 0.15, 2)


def answer(card: Card, rating: int, today: date) -> Card:
    """The card after an answer: new interval, ease, due date, reps and lapses."""
    interval, ease = next_interval(card, rating)
    forgot = rating == AGAIN and not card.is_new
    return replace(card, interval=interval, ease=ease, due=today + timedelta(days=interval),
                   reps=card.reps + 1, lapses=card.lapses + (1 if forgot else 0))


def interval_text(days: int) -> str:
    """For the rating buttons: 0 -> 'today', 1 -> '1 day', 45 -> '1.5 mo', 400 -> '1.1 yr'."""
    if days <= 0:
        return "today"
    if days == 1:
        return "1 day"
    if days < 30:
        return f"{days} days"
    if days < 365:
        return f"{days / 30:.1f} mo".replace(".0 ", " ")
    return f"{days / 365:.1f} yr".replace(".0 ", " ")
