"""
inventory.ui - the Flet layer
=============================
    context.py      StateContext: how every screen finds the InventoryState
    components.py   small pieces drawn from data (a tile, a badge, a card)
    dialogs.py      the add/edit, stock movement and delete dialogs
    screens.py      the two screens, the route table and App()

The UI reads the view model and calls its commands. It never imports the
service, a repository or sqlite3: if you find yourself wanting to, the
thing you want belongs in the view model.
"""
