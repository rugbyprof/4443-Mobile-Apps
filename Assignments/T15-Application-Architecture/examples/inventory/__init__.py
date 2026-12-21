"""
inventory - the refactored inventory manager, one layer per module
==================================================================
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
*_repository.py files imports sqlite3. That's what lets you test the
rules in the terminal (Example 02) and swap the storage (Example 03).

The app itself is put together in ONE place, the composition root:
examples/07_inventory_manager.py.
"""
