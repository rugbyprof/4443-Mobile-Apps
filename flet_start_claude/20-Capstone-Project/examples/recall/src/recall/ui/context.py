"""
context.py - how the screens find the RecallState (Module 15)
=============================================================
Route components get no props (Module 09), so App() PROVIDES the state
and every screen READS it:   state = ft.use_context(StateContext)

ActionsContext: extra app-bar buttons for the deck list, chosen by the
composition root (main.py puts the About button there). A FUNCTION that
returns the controls, so they're created while the screen renders.
"""

import flet as ft

StateContext = ft.create_context(None)
ActionsContext = ft.create_context(lambda: [])
