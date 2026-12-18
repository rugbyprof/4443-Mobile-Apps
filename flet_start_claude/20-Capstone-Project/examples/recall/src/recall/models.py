"""
models.py - what Recall is about, in plain Python
=================================================
    Deck      a named set of cards ("Big-O", "SQL basics")
    Card      a question (front) and its answer (back), plus WHEN to show
              it next: due, interval, ease, reps, lapses (scheduler.py)
    Review    one answer: which card, how well, when, and the new interval
    Settings  the user's choices: new cards a day, theme, library address

No flet, no sqlite3, no httpx: every other layer may import this one,
and this one imports nothing of theirs. All are frozen dataclasses, so a
change is always a NEW object (dataclasses.replace), never an edit that
another screen didn't expect.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime

AGAIN, HARD, GOOD, EASY = 1, 2, 3, 4
RATINGS = (AGAIN, HARD, GOOD, EASY)
RATING_NAMES = {AGAIN: "Again", HARD: "Hard", GOOD: "Good", EASY: "Easy"}

THEMES = ("system", "light", "dark")


@dataclass(frozen=True)
class Deck:
    name: str
    description: str = ""
    source: str = ""                  # the library deck it came from ("" = made here)
    id: int | None = None             # None until the repository saves it


@dataclass(frozen=True)
class Card:
    deck_id: int
    front: str
    back: str
    due: date | None = None           # None: never studied (a NEW card)
    interval: int = 0                 # days until it's due again; 0 = again today
    ease: float = 2.5                 # how fast the interval grows (scheduler.py)
    reps: int = 0                     # how many times it has been answered
    lapses: int = 0                   # how many times it was forgotten (Again)
    id: int | None = None

    @property
    def is_new(self) -> bool:
        return self.reps == 0

    def is_due(self, today: date) -> bool:
        """Studied before, and its day has come."""
        return not self.is_new and self.due is not None and self.due <= today


@dataclass(frozen=True)
class Review:
    card_id: int
    deck_id: int
    rating: int
    at: datetime
    interval: int                     # the interval the answer gave
    was_new: bool = False
    id: int | None = None


@dataclass(frozen=True)
class Settings:
    new_per_day: int = 10             # new cards shown per deck, per day
    theme: str = "system"
    library_url: str = ""             # "" = no library set up


@dataclass(frozen=True)
class DeckSummary:
    """One row of the deck list."""
    deck: Deck
    total: int = 0
    new: int = 0                      # new cards that will be shown today
    due: int = 0                      # cards studied before that are due today

    @property
    def to_study(self) -> int:
        return self.new + self.due


@dataclass(frozen=True)
class Stats:
    total_cards: int = 0
    mature_cards: int = 0             # interval of 21 days or more: "learned"
    streak: int = 0                   # days in a row with at least one review
    reviews_today: int = 0
    retention: float | None = None    # share of studied cards remembered, last 30 days
    last_7_days: tuple = field(default_factory=tuple)      # ((date, reviews), ...) oldest first
    next_7_days: tuple = field(default_factory=tuple)      # ((date, due cards), ...) today first


@dataclass(frozen=True)
class LibraryDeck:
    """A deck the library server offers (library.py)."""
    id: str
    name: str
    description: str
    cards: int
