"""
recall - a flashcard app with spaced repetition (Module 20 capstone reference)
==============================================================================
The layers, from the bottom (Module 15):

    models.py             Deck, Card, Review, Settings, Stats: plain data
    scheduler.py          when a card comes back: pure functions
    errors.py             RecallError and its kinds
    forms.py              text -> values, with a message per field
    repository.py         the storage contract + MemoryRepository
    sqlite_repository.py  the same contract in SQLite, with migrations
    library.py            the deck library client (async httpx)
    service.py            the rules
    state.py              the view model the screens read (@ft.observable)
    config.py             settings from the environment
    sample.py             sample decks for a first start
    ui/                   the screens; the ONLY place that draws

Each layer imports only the layers below it. Only ui/ and state.py
import flet; only sqlite_repository.py imports sqlite3; only library.py
imports httpx.
"""
