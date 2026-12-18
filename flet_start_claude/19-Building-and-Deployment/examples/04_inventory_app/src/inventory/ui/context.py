"""
context.py - how a screen finds the InventoryState
==================================================
Route components get no props (Module 09), so the composition root
PROVIDES the state through a context and every screen READS it:

    StateContext(state, lambda: ft.Router(...))      # App(), once
    state = ft.use_context(StateContext)            # in any screen

This is dependency injection, Flet style: screens are handed what they
need instead of creating it. A test or a demo can provide a different
InventoryState (memory storage, sample data) and the screens never know.

It's in its own module so components.py and screens.py can both import
it without importing each other.
"""

import flet as ft

StateContext = ft.create_context(None)

# Module 19: extra app-bar buttons for the list screen, chosen by the
# composition root (an About button in the built app). A FUNCTION that
# returns the controls, so they're created while the screen renders.
ActionsContext = ft.create_context(lambda: [])
