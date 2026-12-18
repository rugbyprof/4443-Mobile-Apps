"""
inventory - the refactored inventory manager, one layer per module
==================================================================
(Module 15's app, tested in Module 18, and here packaged as a
standalone app. Module 19 adds ActionsContext in ui/context.py, so the
composition root can put an About button in the list's app bar.)

Read the files in this order. Each one may import from the ones above
it, never from the ones below:

    models.py              DOMAIN: Item, Movement, Summary and the rules about them
    errors.py              DOMAIN: the exceptions the rest of the app understands
    repository.py          DATA: the ItemRepository contract, and MemoryRepository
    sqlite_repository.py   DATA: the same contract, kept in a SQLite file
    service.py             SERVICE: what the app can DO (receive, issue, adjust...)
    forms.py               PRESENTATION: text from fields -> values, money formatting
    state.py               PRESENTATION: InventoryState, the view model the screens use
    sample.py              demo data
    config.py              settings from environment variables
    ui/                    Flet: components, dialogs, screens

Nothing above state.py imports flet, and nothing outside the two
*_repository.py files imports sqlite3. That's what lets the tests in
tests/ check the rules without a screen.

The app itself is put together in ONE place, the composition root:
src/main.py, the file `flet build` starts.
"""
