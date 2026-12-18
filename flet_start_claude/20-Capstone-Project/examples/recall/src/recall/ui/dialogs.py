"""
dialogs.py - the forms that pop up (Module 11)
==============================================
Plain functions that build an AlertDialog from what the screen keeps in
use_state: the text typed so far, and the errors from the last Outcome.
The screen opens one with ft.use_dialog(... if open else None).
(use_dialog needs an AlertDialog, not a component: Module 19.)
"""

from __future__ import annotations

import flet as ft

from ..forms import BACK_MAX, DESCRIPTION_MAX, FRONT_MAX, NAME_MAX


def _form_error(errors: dict) -> ft.Control:
    return ft.Text(errors.get("form", ""), color=ft.Colors.ERROR, visible=bool(errors.get("form")))


def _field(fields, errors, name, label, on_field, on_submit=None, **kw) -> ft.TextField:
    return ft.TextField(label=label, value=fields.get(name, ""), error=errors.get(name) or None, error_max_lines=2,
                        on_change=lambda e: on_field(name, e.control.value),
                        on_submit=(lambda e: on_submit()) if on_submit else None, **kw)


def deck_dialog(title: str, fields: dict, errors: dict, on_field, on_save, on_cancel) -> ft.AlertDialog:
    return ft.AlertDialog(
        title=ft.Text(title),
        content=ft.Column(tight=True, width=360, spacing=12, controls=[
            _field(fields, errors, "name", "Name", on_field, on_save, autofocus=True, max_length=NAME_MAX,
                   capitalization=ft.TextCapitalization.SENTENCES),
            _field(fields, errors, "description", "What's it about? (optional)", on_field, on_save,
                   max_length=DESCRIPTION_MAX),
            _form_error(errors),
        ]),
        actions=[ft.TextButton("Cancel", on_click=lambda e: on_cancel()),
                 ft.FilledButton("Save", on_click=lambda e: on_save())],
        on_dismiss=lambda e: on_cancel(),
    )


def card_dialog(title: str, fields: dict, errors: dict, added: int, on_field, on_save, on_cancel,
                on_delete=None) -> ft.AlertDialog:
    """Add (on_delete=None: the dialog stays open for the next card) or edit a card."""
    adding = on_delete is None
    note = f"{added} added. Type the next one, or press Done." if adding and added else ""
    return ft.AlertDialog(
        title=ft.Text(title),
        scrollable=True,
        content=ft.Column(tight=True, width=400, spacing=12, controls=[
            _field(fields, errors, "front", "Question", on_field, autofocus=True, max_length=FRONT_MAX,
                   multiline=True, min_lines=1, max_lines=3, capitalization=ft.TextCapitalization.SENTENCES),
            _field(fields, errors, "back", "Answer", on_field, max_length=BACK_MAX,
                   multiline=True, min_lines=2, max_lines=6),
            ft.Text(note, color=ft.Colors.PRIMARY, size=12, visible=bool(note)),
            _form_error(errors),
        ]),
        actions=[
            *([] if adding else [ft.TextButton("Delete", on_click=lambda e: on_delete(),
                                               style=ft.ButtonStyle(color=ft.Colors.ERROR))]),
            ft.TextButton("Done" if adding and added else "Cancel", on_click=lambda e: on_cancel()),
            ft.FilledButton("Add" if adding else "Save", on_click=lambda e: on_save()),
        ],
        on_dismiss=lambda e: on_cancel(),
    )


def confirm_dialog(title: str, text: str, action: str, error: str, on_confirm, on_cancel) -> ft.AlertDialog:
    return ft.AlertDialog(
        title=ft.Text(title),
        content=ft.Column(tight=True, width=360, controls=[
            ft.Text(text),
            ft.Text(error, color=ft.Colors.ERROR, visible=bool(error)),
        ]),
        actions=[ft.TextButton("Cancel", on_click=lambda e: on_cancel()),
                 ft.FilledButton(action, style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR),
                                 on_click=lambda e: on_confirm())],
        on_dismiss=lambda e: on_cancel(),
    )
