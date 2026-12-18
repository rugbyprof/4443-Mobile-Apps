"""StateContext gives every screen the AppState; ActionsContext adds app-bar buttons (the About button)."""

import flet as ft

StateContext = ft.create_context(None)
ActionsContext = ft.create_context(lambda: [])
