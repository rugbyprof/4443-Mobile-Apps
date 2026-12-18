"""
state.py - the VIEW MODEL: what the screens show, and what they can ask for
==========================================================================
The screens read RecallState and call its commands (Module 15). It turns
typed text into values (forms.py), calls the service, and turns every
RecallError into an Outcome with a message per field, so the screens
contain no rules and no try/except:

    outcome = state.add_card(deck_id, {"front": "...", "back": ""})
    outcome.ok        False
    outcome.errors    {"back": "Write the answer"}

It also holds the two things that span several screens:

    session   the study session in progress (Session, below)
    library   the library's deck list, and whether it's loading or failed

@ft.observable makes every screen that reads this object re-render when
a field changes. Tests use it with no page at all (tests/test_state.py).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field, replace

import flet as ft

from .errors import NotFound, RecallError, ValidationError
from .forms import card_fields, deck_fields, settings_fields
from .library import LibraryClient
from .models import AGAIN, RATINGS, Card, Deck, Settings, Stats
from .scheduler import interval_text
from .service import RecallService

log = logging.getLogger(__name__)          # "recall.state"


@dataclass(frozen=True)
class Outcome:
    message: str = ""                                  # for a SnackBar when it worked
    errors: dict = field(default_factory=dict)         # field -> message; "form" = not about one field
    value: object = None                               # what was made (a new deck, ...)

    @property
    def ok(self) -> bool:
        return not self.errors


@dataclass(frozen=True)
class Session:
    """A study session: the cards still to go, the one on screen, and the score so far."""
    deck_id: int
    deck_name: str
    queue: tuple = ()                 # ids of the cards after the current one
    card: Card | None = None          # on screen now; None = finished
    revealed: bool = False            # is the answer showing?
    answered: int = 0
    forgotten: int = 0                # answers that were Again
    total: int = 0                    # cards in the queue at the start

    @property
    def done(self) -> bool:
        return self.card is None

    @property
    def remaining(self) -> int:
        return len(self.queue) + (0 if self.card is None else 1)


@ft.observable
class RecallState:
    def __init__(self, service: RecallService, library_factory=LibraryClient, default_library: str = ""):
        self._service = service
        self._library_factory = library_factory      # url -> client; tests pass a fake
        self._default_library = default_library
        self.decks: tuple = ()
        self.settings = Settings()
        self.stats = Stats()
        self.session: Session | None = None
        self.library: tuple = ()
        self.library_status = "idle"                 # idle, loading, ready, error
        self.library_error = ""
        self.library_busy = ""                       # the library deck id being added
        self.revision = 0
        self.refresh()

    # --- what the screens read ---------------------------------------------
    def refresh(self):
        self.decks = tuple(self._service.overview())
        self.settings = self._service.settings()
        self.stats = self._service.stats()
        self.revision += 1

    def deck(self, deck_id: int) -> Deck | None:
        try:
            return self._service.deck(deck_id)
        except NotFound:
            return None

    def cards(self, deck_id: int, query: str = "") -> list[Card]:
        try:
            return self._service.cards(deck_id, query)
        except NotFound:
            return []

    def summary(self, deck_id: int):
        return next((s for s in self.decks if s.deck.id == deck_id), None)

    @property
    def library_url(self) -> str:
        return self.settings.library_url or self._default_library

    @property
    def library_added(self) -> set:
        return {s.deck.source for s in self.decks if s.deck.source}

    # --- decks and cards ----------------------------------------------------
    def create_deck(self, fields: dict) -> Outcome:
        values, errors = deck_fields(fields)
        if errors:
            return Outcome(errors=errors)
        return self._run(lambda: self._service.create_deck(**values), lambda d: f"Added the deck {d.name}")

    def edit_deck(self, deck_id: int, fields: dict) -> Outcome:
        values, errors = deck_fields(fields)
        if errors:
            return Outcome(errors=errors)
        return self._run(lambda: self._service.edit_deck(deck_id, **values), lambda d: f"Saved {d.name}")

    def delete_deck(self, deck_id: int) -> Outcome:
        return self._run(lambda: self._service.delete_deck(deck_id), lambda d: f"Deleted the deck {d.name}")

    def add_card(self, deck_id: int, fields: dict) -> Outcome:
        values, errors = card_fields(fields)
        if errors:
            return Outcome(errors=errors)
        return self._run(lambda: self._service.add_card(deck_id, **values), lambda c: "Card added")

    def edit_card(self, card_id: int, fields: dict) -> Outcome:
        values, errors = card_fields(fields)
        if errors:
            return Outcome(errors=errors)
        return self._run(lambda: self._service.edit_card(card_id, **values), lambda c: "Card saved")

    def delete_card(self, card_id: int) -> Outcome:
        return self._run(lambda: self._service.delete_card(card_id), lambda c: "Card deleted")

    # --- studying -----------------------------------------------------------
    def start_study(self, deck_id: int) -> Outcome:
        try:
            deck = self._service.deck(deck_id)
            queue = self._service.study_queue(deck_id)
        except RecallError as e:
            return self._outcome_for(e)
        first, rest = (queue[0], tuple(c.id for c in queue[1:])) if queue else (None, ())
        self.session = Session(deck_id, deck.name, rest, first, total=len(queue))
        log.info("study: %s, %d cards", deck.name, len(queue))
        return Outcome()

    def reveal(self):
        if self.session and self.session.card:
            self.session = replace(self.session, revealed=True)

    def choices(self) -> list[tuple[int, str]]:
        """(rating, when it comes back) for the four buttons."""
        if not (self.session and self.session.card):
            return []
        preview = self._service.preview(self.session.card)
        return [(rating, interval_text(preview[rating])) for rating in RATINGS]

    def answer(self, rating: int) -> Outcome:
        s = self.session
        if not (s and s.card and s.revealed):
            return Outcome(errors={"form": "Show the answer first"})
        try:
            updated = self._service.answer(s.card.id, rating)
        except RecallError as e:
            return self._outcome_for(e)
        queue = s.queue + ((updated.id,) if updated.interval == 0 else ())   # Again: later in this session
        card, queue = self._next_card(queue)
        self.session = replace(s, queue=queue, card=card, revealed=False, answered=s.answered + 1,
                               forgotten=s.forgotten + (rating == AGAIN))
        self.refresh()                               # the deck list's counts change with every answer
        return Outcome()

    def _next_card(self, queue: tuple) -> tuple[Card | None, tuple]:
        while queue:
            try:
                return self._service.card(queue[0]), queue[1:]
            except NotFound:                         # deleted while we were studying: skip it
                queue = queue[1:]
        return None, ()

    def end_study(self):
        if self.session is not None:
            self.session = None
            self.refresh()

    # --- the library ----------------------------------------------------------
    async def load_library(self):
        self.library_status, self.library_error = "loading", ""
        try:
            client = self._library_factory(self.library_url)
            self.library = tuple(await client.decks())
            self.library_status = "ready"
        except RecallError as e:
            self.library, self.library_status, self.library_error = (), "error", e.message

    async def add_from_library(self, library_id: str) -> Outcome:
        self.library_busy = library_id
        try:
            client = self._library_factory(self.library_url)
            info, cards = await client.deck(library_id)
            return self._run(lambda: self._service.add_library_deck(info, cards),
                             lambda d: f"Added {d.name}: {len(cards)} cards")
        except RecallError as e:
            return self._outcome_for(e)
        finally:
            self.library_busy = ""

    # --- settings ---------------------------------------------------------------
    def save_settings(self, fields: dict) -> Outcome:
        _, errors = settings_fields(fields)
        if errors:
            return Outcome(errors=errors)
        return self._run(lambda: self._service.save_settings(fields["new_per_day"], fields["library_url"],
                                                             fields.get("theme", self.settings.theme)),
                         lambda s: "Settings saved")

    def set_theme(self, theme: str) -> Outcome:
        return self._run(lambda: self._service.set_theme(theme), lambda s: "")

    # --- the plumbing -----------------------------------------------------------
    def _run(self, action, describe) -> Outcome:
        """Run a service call; turn its errors into an Outcome; refresh after a change."""
        try:
            result = action()
        except RecallError as e:
            log.debug("refused: %s %r", type(e).__name__, e.message)
            return self._outcome_for(e)
        self.refresh()
        return Outcome(message=describe(result), value=result)

    @staticmethod
    def _outcome_for(e: RecallError) -> Outcome:
        if isinstance(e, ValidationError):
            return Outcome(errors={e.field: e.message})
        return Outcome(errors={"form": e.message})      # NotFound, StorageError, LibraryError
