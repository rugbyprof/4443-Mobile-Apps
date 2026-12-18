"""
service.py - Recall's rules
===========================
The one place that decides what's allowed and what happens:

  * deck names: cleaned, 1-40 characters, unique (ignoring case)
  * a card's question can't be in the same deck twice
  * what to study today: the cards that are due, then new cards, but no
    more new cards per deck per day than Settings.new_per_day
  * an answer: the scheduler's new interval, saved WITH a review record
  * a library deck can be added once
  * the statistics: streak, retention, the last and next 7 days

It's handed a Repository and a clock (Module 15: dependency injection),
so tests run it in memory, on any day they like (tests/conftest.py).
"""

from __future__ import annotations

import logging
from dataclasses import replace
from datetime import date, datetime, time, timedelta
from typing import Callable

from . import scheduler
from .errors import DuplicateName, LibraryError, ValidationError
from .forms import card_fields, deck_fields, settings_fields
from .models import AGAIN, RATINGS, THEMES, Card, Deck, DeckSummary, LibraryDeck, Review, Settings, Stats
from .repository import Repository

log = logging.getLogger(__name__)          # "recall.service"

MATURE = 21                                # days: a card this well known counts as learned


class RecallService:
    def __init__(self, repo: Repository, clock: Callable[[], datetime] = datetime.now):
        self._repo = repo
        self._clock = clock

    def now(self) -> datetime:
        return self._clock().replace(microsecond=0)

    def today(self) -> date:
        return self.now().date()

    # --- decks ---------------------------------------------------------------
    def overview(self) -> list[DeckSummary]:
        """Every deck with what's to study today, in name order."""
        today, limit = self.today(), self._repo.settings().new_per_day
        new_done = self._new_studied_today()
        summaries = []
        for deck in self._repo.decks():
            cards = self._repo.cards(deck.id)
            new_left = max(0, limit - new_done.get(deck.id, 0))
            summaries.append(DeckSummary(
                deck, total=len(cards),
                new=min(new_left, sum(c.is_new for c in cards)),
                due=sum(c.is_due(today) for c in cards)))
        return summaries

    def deck(self, deck_id: int) -> Deck:
        return self._repo.deck(deck_id)

    def create_deck(self, name: str, description: str = "") -> Deck:
        values = self._deck_values(name, description)
        deck = self._repo.add_deck(Deck(**values))
        log.info("deck added: %s (%d)", deck.name, deck.id)
        return deck

    def edit_deck(self, deck_id: int, name: str, description: str = "") -> Deck:
        values = self._deck_values(name, description)
        return self._repo.update_deck(replace(self._repo.deck(deck_id), **values))

    def delete_deck(self, deck_id: int) -> Deck:
        deck = self._repo.deck(deck_id)
        self._repo.delete_deck(deck_id)
        log.info("deck deleted: %s (%d)", deck.name, deck.id)
        return deck

    @staticmethod
    def _deck_values(name, description) -> dict:
        values, errors = deck_fields({"name": name, "description": description})
        if errors:
            field, message = next(iter(errors.items()))
            raise ValidationError(field, message)
        return values

    # --- cards ---------------------------------------------------------------
    def cards(self, deck_id: int, query: str = "") -> list[Card]:
        cards = self._repo.cards(deck_id)
        words = query.casefold().split()
        if words:
            cards = [c for c in cards if all(w in f"{c.front} {c.back}".casefold() for w in words)]
        return cards

    def card(self, card_id: int) -> Card:
        return self._repo.card(card_id)

    def add_card(self, deck_id: int, front: str, back: str) -> Card:
        values = self._card_values(deck_id, front, back)
        return self._repo.add_card(Card(deck_id, **values))

    def edit_card(self, card_id: int, front: str, back: str) -> Card:
        card = self._repo.card(card_id)
        values = self._card_values(card.deck_id, front, back, ignore=card_id)
        return self._repo.update_card(replace(card, **values))

    def delete_card(self, card_id: int) -> Card:
        card = self._repo.card(card_id)
        self._repo.delete_card(card_id)
        return card

    def _card_values(self, deck_id, front, back, ignore=None) -> dict:
        values, errors = card_fields({"front": front, "back": back})
        if errors:
            field, message = next(iter(errors.items()))
            raise ValidationError(field, message)
        for other in self._repo.cards(deck_id):
            if other.id != ignore and other.front.casefold() == values["front"].casefold():
                raise ValidationError("front", "This deck already has that question")
        return values

    # --- studying ----------------------------------------------------------------
    def study_queue(self, deck_id: int) -> list[Card]:
        """Today's cards for a deck: due ones (most overdue first), then new ones, up to the limit."""
        today = self.today()
        cards = self._repo.cards(deck_id)
        due = sorted((c for c in cards if c.is_due(today)), key=lambda c: (c.due, c.id))
        new_left = max(0, self._repo.settings().new_per_day - self._new_studied_today().get(deck_id, 0))
        new = [c for c in cards if c.is_new][:new_left]
        return due + new

    def preview(self, card: Card) -> dict[int, int]:
        """{rating: interval in days} for the four buttons."""
        return {rating: scheduler.next_interval(card, rating)[0] for rating in RATINGS}

    def answer(self, card_id: int, rating: int) -> Card:
        card = self._repo.card(card_id)
        now = self.now()
        updated = scheduler.answer(card, rating, now.date())
        review = Review(card.id, card.deck_id, rating, now, updated.interval, was_new=card.is_new)
        self._repo.record_answer(updated, review)
        return updated

    def _new_studied_today(self) -> dict[int, int]:
        """{deck id: how many NEW cards were answered for the first time today}."""
        counts: dict[int, int] = {}
        for r in self._repo.reviews(datetime.combine(self.today(), time.min)):
            if r.was_new:
                counts[r.deck_id] = counts.get(r.deck_id, 0) + 1
        return counts

    # --- statistics ----------------------------------------------------------------
    def stats(self) -> Stats:
        today = self.today()
        cards = self._repo.all_cards()
        reviews = self._repo.reviews(datetime.combine(today - timedelta(days=365), time.min))
        per_day: dict[date, int] = {}
        for r in reviews:
            per_day[r.at.date()] = per_day.get(r.at.date(), 0) + 1

        streak, day = 0, today if per_day.get(today) else today - timedelta(days=1)
        while per_day.get(day):
            streak += 1
            day -= timedelta(days=1)

        month_ago = datetime.combine(today - timedelta(days=29), time.min)
        recalled = [r.rating != AGAIN for r in reviews if r.at >= month_ago and not r.was_new]
        forecast = []
        for offset in range(7):
            day = today + timedelta(days=offset)
            forecast.append((day, sum(1 for c in cards if not c.is_new and c.due is not None
                                      and (c.due == day or (offset == 0 and c.due < today)))))
        return Stats(
            total_cards=len(cards),
            mature_cards=sum(c.interval >= MATURE for c in cards),
            streak=streak,
            reviews_today=per_day.get(today, 0),
            retention=sum(recalled) / len(recalled) if recalled else None,
            last_7_days=tuple((today - timedelta(days=d), per_day.get(today - timedelta(days=d), 0))
                              for d in range(6, -1, -1)),
            next_7_days=tuple(forecast),
        )

    # --- the library ----------------------------------------------------------------
    def library_sources(self) -> set[str]:
        """The library ids of the decks already added."""
        return {d.source for d in self._repo.decks() if d.source}

    def add_library_deck(self, info: LibraryDeck, cards: list[tuple[str, str]]) -> Deck:
        if info.id in self.library_sources():
            raise DuplicateName(f"{info.name} is already in your decks", field="form")
        cleaned = []
        for front, back in cards:
            values, errors = card_fields({"front": front, "back": back})
            if errors:
                raise LibraryError(f"The library's deck {info.name} has a card Recall can't use ({front[:30]!r})")
            cleaned.append((values["front"], values["back"]))
        name = info.name
        taken = {d.name.casefold() for d in self._repo.decks()}
        number = 2
        while name.casefold() in taken:                     # your own deck may already have that name
            name = f"{info.name} ({number})"
            number += 1
        deck = self._repo.import_deck(Deck(name, info.description, info.id), cleaned)
        log.info("library deck added: %s, %d cards", deck.name, len(cleaned))
        return deck

    # --- settings ----------------------------------------------------------------
    def settings(self) -> Settings:
        return self._repo.settings()

    def save_settings(self, new_per_day: str, library_url: str, theme: str) -> Settings:
        values, errors = settings_fields({"new_per_day": new_per_day, "library_url": library_url})
        if errors:
            field, message = next(iter(errors.items()))
            raise ValidationError(field, message)
        if theme not in THEMES:
            raise ValidationError("theme", f"Theme must be one of {', '.join(THEMES)}")
        return self._repo.save_settings(Settings(values["new_per_day"], theme, values["library_url"]))

    def set_theme(self, theme: str) -> Settings:
        if theme not in THEMES:
            raise ValidationError("theme", f"Theme must be one of {', '.join(THEMES)}")
        return self._repo.save_settings(replace(self._repo.settings(), theme=theme))

