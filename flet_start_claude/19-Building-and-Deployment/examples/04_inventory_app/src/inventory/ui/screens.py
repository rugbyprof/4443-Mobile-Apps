"""
screens.py - the two screens, the route table, and App()
========================================================
    /                 ItemsScreen   search, filter, the list, add an item
    /items/:sku       ItemScreen    one item: details, stock moves, history, edit, delete

Each screen gets the InventoryState from StateContext, draws it, and
passes what the user does to its commands. What's typed into an OPEN
dialog is the screen's own business, so it lives in use_state here.
What other screens need (the items, the filters, the totals) lives in
the view model. That's the line between local and shared state.
"""

from __future__ import annotations

import flet as ft

from ..forms import ITEM_FIELDS, fields_from_item
from ..models import ADJUST, ISSUE, RECEIVE
from ..state import InventoryState
from .components import detail_card, filter_chips, item_tile, movement_tile, snack, summary_card
from .context import ActionsContext, StateContext
from .dialogs import confirm_delete_dialog, item_dialog, movement_dialog


def go(route: str):
    ft.context.page.navigate(route)


@ft.component
def ItemsScreen():
    state = ft.use_context(StateContext)
    extra_actions = ft.use_context(ActionsContext)
    draft, set_draft = ft.use_state(None)          # None, or {field: text} while adding
    errors, set_errors = ft.use_state({})

    def open_add():
        set_errors({})
        set_draft({name: "" for name in ITEM_FIELDS})

    def save():
        outcome = state.create(draft)
        if outcome.ok:
            set_draft(None)
            snack(outcome.message)
        else:
            set_errors(outcome.errors)

    def change(name, value):
        set_draft(lambda d: {**d, name: value} if d else d)
        set_errors(lambda e: {k: v for k, v in e.items() if k not in (name, "form")})

    ft.use_dialog(item_dialog("New item", draft, errors, state.categories, new=True, on_field=change,
                              on_save=save, on_cancel=lambda: set_draft(None)) if draft is not None else None)

    filtered = bool(state.query or state.category or state.low_only)
    return ft.View(
        route=ft.use_view_path(),
        padding=0,
        appbar=ft.AppBar(title=ft.Text("Inventory"), center_title=False, actions=extra_actions()),
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD, tooltip="New item",
                                                       on_click=lambda e: open_add()),
        controls=[ft.Column(expand=True, spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            ft.Container(padding=ft.Padding.symmetric(horizontal=8), content=summary_card(
                state.summary, state.low_only, on_low=state.show_low_only)),
            ft.Container(padding=ft.Padding.symmetric(horizontal=12), content=ft.TextField(
                key="search",                     # a stable name for tests (Module 18)
                hint_text="Search name or SKU", prefix_icon=ft.Icons.SEARCH, dense=True, value=state.query,
                border=ft.OutlineInputBorder(border_radius=24), on_change=lambda e: state.search(e.control.value))),
            ft.Container(padding=ft.Padding.symmetric(horizontal=12),
                         content=filter_chips(state.categories, state.category, state.choose_category)),
            ft.ListView(expand=True, padding=ft.Padding.only(bottom=80), controls=[
                item_tile(item, on_open=lambda sku: go(f"/items/{sku}")) for item in state.items
            ] or [ft.Container(padding=24, content=ft.Text(
                "Nothing matches." if filtered else "No items yet. Press + to add one.",
                text_align=ft.TextAlign.CENTER, color=ft.Colors.ON_SURFACE_VARIANT))]),
        ])],
    )


@ft.component
def ItemScreen():
    state = ft.use_context(StateContext)
    sku = ft.use_route_params().get("sku", "")
    moving, set_moving = ft.use_state(None)        # None, or {"kind":, "quantity":, "note":}
    editing, set_editing = ft.use_state(None)      # None, or {field: text}
    deleting, set_deleting = ft.use_state(False)
    errors, set_errors = ft.use_state({})

    item = state.item(sku)

    def finish(outcome, close):
        if outcome.ok:
            close()
            snack(outcome.message)
        else:
            set_errors(outcome.errors)

    def start_move(kind):
        set_errors({})
        set_moving({"kind": kind, "quantity": str(item.quantity) if kind == ADJUST else "", "note": ""})

    def change_move(key, value):
        set_moving(lambda m: {**m, key: value} if m else m)
        set_errors({})

    def change_edit(name, value):
        set_editing(lambda d: {**d, name: value} if d else d)
        set_errors(lambda e: {k: v for k, v in e.items() if k not in (name, "form")})

    def delete():
        outcome = state.delete(sku)
        if outcome.ok:
            set_deleting(False)
            go("/")
            snack(outcome.message)
        else:
            set_errors(outcome.errors)

    ft.use_dialog(movement_dialog(
        item, moving["kind"], moving["quantity"], moving["note"], errors,
        on_quantity=lambda v: change_move("quantity", v), on_note=lambda v: change_move("note", v),
        on_save=lambda: finish(state.move(sku, moving["kind"], moving["quantity"], moving["note"]),
                               lambda: set_moving(None)),
        on_cancel=lambda: set_moving(None),
    ) if moving and item else None)

    ft.use_dialog(item_dialog(
        f"Edit {sku}", editing, errors, state.categories, new=False, on_field=change_edit,
        on_save=lambda: finish(state.edit(sku, editing), lambda: set_editing(None)),
        on_cancel=lambda: set_editing(None),
    ) if editing is not None and item else None)

    ft.use_dialog(confirm_delete_dialog(item, errors.get("form", ""), on_delete=delete,
                                        on_cancel=lambda: set_deleting(False)) if deleting and item else None)

    if item is None:
        return ft.View(route=ft.use_view_path(), appbar=ft.AppBar(title=ft.Text(sku or "Item")), controls=[
            ft.Text(f"There's no item {sku}. It may have been deleted.", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.TextButton("All items", on_click=lambda e: go("/")),
        ])

    def open_edit():
        set_errors({})
        set_editing(fields_from_item(item))

    def open_delete():
        set_errors({})
        set_deleting(True)

    return ft.View(
        route=ft.use_view_path(),
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(title=ft.Text(item.sku), center_title=False, actions=[
            ft.IconButton(ft.Icons.EDIT_OUTLINED, tooltip="Edit", on_click=lambda e: open_edit()),
            ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Delete", on_click=lambda e: open_delete()),
        ]),
        controls=[
            detail_card(item),
            ft.Row(alignment=ft.MainAxisAlignment.SPACE_EVENLY, controls=[
                ft.FilledTonalButton("Receive", icon=ft.Icons.MOVE_TO_INBOX, on_click=lambda e: start_move(RECEIVE)),
                ft.FilledTonalButton("Issue", icon=ft.Icons.OUTBOX, on_click=lambda e: start_move(ISSUE),
                                     disabled=item.is_out),
                ft.FilledTonalButton("Count", icon=ft.Icons.FACT_CHECK_OUTLINED, on_click=lambda e: start_move(ADJUST)),
            ]),
            ft.Text("History", theme_style=ft.TextThemeStyle.TITLE_SMALL, color=ft.Colors.PRIMARY),
            *[movement_tile(m) for m in state.history(sku)],
        ],
    )


@ft.component
def NotFound():
    return ft.View(route=ft.use_view_path(), appbar=ft.AppBar(title=ft.Text("Not found")), controls=[
        ft.TextButton("All items", on_click=lambda e: go("/"))])


ROUTES = [
    ft.Route(path="/", component=ItemsScreen, children=[
        ft.Route(path="items/:sku", component=ItemScreen),
    ]),
]


@ft.component
def App(state: InventoryState, actions=lambda: []):
    """`actions`: a function returning extra app-bar buttons for the list screen."""
    return StateContext(state, lambda: ActionsContext(
        actions, lambda: ft.Router(ROUTES, not_found=NotFound, manage_views=True)))
