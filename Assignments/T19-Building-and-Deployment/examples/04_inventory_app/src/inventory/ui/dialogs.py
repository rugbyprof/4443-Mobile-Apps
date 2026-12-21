"""
dialogs.py - the app's dialogs
==============================
Plain functions that build an AlertDialog from what to show (the draft
text, the errors) and what to call (on_field, on_save, on_cancel).
They're shown with ft.use_dialog (Module 11) by the screen that owns the
draft, so the dialogs themselves hold no state.

`errors` is an Outcome's errors: {field: message}, with "form" for a
problem that isn't about one field (it's shown above the buttons).
"""

from __future__ import annotations

import flet as ft

from ..models import ADJUST, ISSUE, RECEIVE, Item


def _form_error(errors: dict) -> ft.Control:
    return ft.Text(errors.get("form", ""), color=ft.Colors.ERROR, visible=bool(errors.get("form")))


def item_dialog(title: str, fields: dict, errors: dict, categories, new: bool,
                on_field, on_save, on_cancel) -> ft.AlertDialog:
    """Add (new=True) or edit an item. The SKU and starting stock only appear when adding."""
    def field(name, label, **kw):
        return ft.TextField(label=label, value=fields.get(name, ""), error=errors.get(name) or None, dense=True,
                            on_change=lambda e: on_field(name, e.control.value), on_submit=lambda e: on_save(), **kw)

    number = {"keyboard_type": ft.KeyboardType.NUMBER}
    return ft.AlertDialog(
        title=ft.Text(title),
        scrollable=True,                     # a long form scrolls on a small screen
        content=ft.Column(tight=True, width=340, spacing=12, controls=[
            *([field("sku", "SKU", hint_text="ELC-105", autofocus=True,
                     capitalization=ft.TextCapitalization.CHARACTERS)] if new else []),
            field("name", "Name", autofocus=not new),
            field("category", "Category"),
            ft.Row(wrap=True, spacing=6, run_spacing=6, controls=[
                ft.Chip(label=ft.Text(c, size=12), selected=fields.get("category") == c, show_checkmark=False,
                        on_select=lambda e, c=c: on_field("category", c))
                for c in categories
            ]),
            *([field("quantity", "Starting stock", **number)] if new else []),
            ft.Row(vertical_alignment=ft.CrossAxisAlignment.START, controls=[
                field("reorder_level", "Reorder at", expand=True, **number),
                field("unit_cost", "Unit cost", prefix="$", expand=True, **number),
            ]),
            _form_error(errors),
        ]),
        actions=[ft.TextButton("Cancel", on_click=lambda e: on_cancel()),
                 ft.FilledButton("Save", on_click=lambda e: on_save())],
        on_dismiss=lambda e: on_cancel(),
    )


MOVE_WORDS = {   # kind -> (title, quantity label, note label, button)
    RECEIVE: ("Receive stock", "How many arrived?", "Note (order number, supplier)", "Receive"),
    ISSUE: ("Issue stock", "How many are going out?", "Who or what for?", "Issue"),
    ADJUST: ("Count stock", "How many are on the shelf?", "Why is it different? (required)", "Save count"),
}


def movement_dialog(item: Item, kind: str, quantity: str, note: str, errors: dict,
                    on_quantity, on_note, on_save, on_cancel) -> ft.AlertDialog:
    title, qty_label, note_label, button = MOVE_WORDS[kind]
    return ft.AlertDialog(
        title=ft.Text(title),
        content=ft.Column(tight=True, width=320, spacing=12, controls=[
            ft.Text(f"{item.sku} · {item.name}\n{item.quantity} in stock now", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.TextField(label=qty_label, value=quantity, autofocus=True, keyboard_type=ft.KeyboardType.NUMBER,
                         error=errors.get("quantity") or None,
                         on_change=lambda e: on_quantity(e.control.value), on_submit=lambda e: on_save()),
            ft.TextField(label=note_label, value=note, error=errors.get("note") or None,
                         on_change=lambda e: on_note(e.control.value), on_submit=lambda e: on_save()),
            _form_error(errors),
        ]),
        actions=[ft.TextButton("Cancel", on_click=lambda e: on_cancel()),
                 ft.FilledButton(button, on_click=lambda e: on_save())],
        on_dismiss=lambda e: on_cancel(),
    )


def confirm_delete_dialog(item: Item, error: str, on_delete, on_cancel) -> ft.AlertDialog:
    return ft.AlertDialog(
        title=ft.Text(f"Delete {item.sku}?"),
        content=ft.Column(tight=True, controls=[
            ft.Text(f"{item.name} and its history will be deleted."),
            ft.Text(error, color=ft.Colors.ERROR, visible=bool(error)),
        ]),
        actions=[ft.TextButton("Cancel", on_click=lambda e: on_cancel()),
                 ft.FilledButton("Delete", style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR),
                                 on_click=lambda e: on_delete())],
        on_dismiss=lambda e: on_cancel(),
    )
