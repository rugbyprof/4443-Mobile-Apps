"""
repository.py - the storage contract, and a version kept in memory
==================================================================
The service asks a Repository for decks, cards, reviews and settings. It
never knows WHERE they're kept. Two implementations keep the same
promises (tests/test_repository.py runs one set of tests on both):

    MemoryRepository    dicts in memory: tests, demos, the web version
    SqliteRepository    a SQLite file (sqlite_repository.py): the app

The promises:
  * ids are given by the repository when something is first saved
  * deck names are unique, ignoring case: DuplicateName
  * a missing deck or card: NotFound
  * deleting a deck deletes its cards and their reviews
  * record_answer() and import_deck() are all-or-nothing
  * lists come back in a fixed order: decks by name, cards by id
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import Protocol

from .errors import DuplicateName, NotFound
from .models import Card, Deck, Review, Settings


class Repository(Protocol):
    def decks(self) -> list[Deck]: ...
    def deck(self, deck_id: int) -> Deck: ...
    def add_deck(self, deck: Deck) -> Deck: ...
    def update_deck(self, deck: Deck) -> Deck: ...
    def delete_deck(self, deck_id: int) -> None: ...
    def cards(self, deck_id: int) -> list[Card]: ...
    def all_cards(self) -> list[Card]: ...
    def card(self, card_id: int) -> Card: ...
    def add_card(self, card: Card) -> Card: ...
    def update_card(self, card: Card) -> Card: ...
    def delete_card(self, card_id: int) -> None: ...
    def record_answer(self, card: Card, review: Review) -> Card: ...
    def reviews(self, since: datetime) -> list[Review]: ...
    def import_deck(self, deck: Deck, cards: list[tuple[str, str]]) -> Deck: ...
    def settings(self) -> Settings: ...
    def save_settings(self, settings: Settings) -> Settings: ...
    def close(self) -> None: ...


class MemoryRepository:
    def __init__(self):
        self._decks: dict[int, Deck] = {}
        self._cards: dict[int, Card] = {}
        self._reviews: list[Review] = []
        self._settings = Settings()
        self._next_id = 1

    def _new_id(self) -> int:
        self._next_id += 1
        return self._next_id - 1

    # --- decks ---------------------------------------------------------------
    def decks(self) -> list[Deck]:
        return sorted(self._decks.values(), key=lambda d: (d.name.casefold(), d.id))

    def deck(self, deck_id: int) -> Deck:
        try:
            return self._decks[deck_id]
        except KeyError:
            raise NotFound(f"There's no deck {deck_id}") from None

    def _check_name(self, deck: Deck):
        for other in self._decks.values():
            if other.name.casefold() == deck.name.casefold() and other.id != deck.id:
                raise DuplicateName(f"You already have a deck called {other.name}")

    def add_deck(self, deck: Deck) -> Deck:
        self._check_name(deck)
        saved = replace(deck, id=self._new_id())
        self._decks[saved.id] = saved
        return saved

    def update_deck(self, deck: Deck) -> Deck:
        self.deck(deck.id)
        self._check_name(deck)
        self._decks[deck.id] = deck
        return deck

    def delete_deck(self, deck_id: int) -> None:
        self.deck(deck_id)
        del self._decks[deck_id]
        self._cards = {i: c for i, c in self._cards.items() if c.deck_id != deck_id}
        self._reviews = [r for r in self._reviews if r.deck_id != deck_id]

    # --- cards ---------------------------------------------------------------
    def cards(self, deck_id: int) -> list[Card]:
        self.deck(deck_id)
        return [c for c in self.all_cards() if c.deck_id == deck_id]

    def all_cards(self) -> list[Card]:
        return [self._cards[i] for i in sorted(self._cards)]

    def card(self, card_id: int) -> Card:
        try:
            return self._cards[card_id]
        except KeyError:
            raise NotFound(f"There's no card {card_id}") from None

    def add_card(self, card: Card) -> Card:
        self.deck(card.deck_id)
        saved = replace(card, id=self._new_id())
        self._cards[saved.id] = saved
        return saved

    def update_card(self, card: Card) -> Card:
        self.card(card.id)
        self._cards[card.id] = card
        return card

    def delete_card(self, card_id: int) -> None:
        self.card(card_id)
        del self._cards[card_id]
        self._reviews = [r for r in self._reviews if r.card_id != card_id]

    # --- reviews ---------------------------------------------------------------
    def record_answer(self, card: Card, review: Review) -> Card:
        self.card(card.id)                   # check first: then nothing can fail half-way
        self._cards[card.id] = card
        self._reviews.append(replace(review, id=self._new_id()))
        return card

    def reviews(self, since: datetime) -> list[Review]:
        return sorted((r for r in self._reviews if r.at >= since), key=lambda r: (r.at, r.id))

    def import_deck(self, deck: Deck, cards: list[tuple[str, str]]) -> Deck:
        saved = self.add_deck(deck)
        for front, back in cards:
            self.add_card(Card(saved.id, front, back))
        return saved

    # --- settings ----------------------------------------------------------------
    def settings(self) -> Settings:
        return self._settings

    def save_settings(self, settings: Settings) -> Settings:
        self._settings = settings
        return settings

    def close(self) -> None:
        pass
