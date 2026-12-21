"""
toolshed - a club's tool lending app, one layer per module
==========================================================
Read the files in this order. Each one may import from the ones above
it, never from the ones below:

    errors.py              DOMAIN: the exceptions every layer understands
    models.py              DOMAIN: Tool, Loan, Summary and the rules about them   (A1, A5)
    clock.py               a clock you can wind forward, for demos
    repository.py          DATA: the ShedRepository contract, MemoryRepository     (A2)
    json_repository.py     DATA: the same contract, kept in a JSON file
    service.py             SERVICE: what the app can DO (lend, give back, renew)   (A3, A4, A5)
    state.py               PRESENTATION: ShedState, the view model                 (A6, A7)
    sample.py              demo tools and loans
    config.py              settings from environment variables
    ui.py                  Flet: the screens                                        (B1-B4)

The composition root, where the pieces are plugged together, is
toolshed_app.py next to this folder (A8). The checks for Part A are in
check_toolshed.py.

Nothing above state.py imports flet. Nothing but json_repository.py
touches a file.
"""
