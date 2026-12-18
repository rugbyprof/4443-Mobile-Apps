"""
components.py - small pieces of screen, drawn from data
=======================================================
Plain functions: data and callbacks in, controls out. No state, no
service, no rules. "Is this item low?" is asked of the model
(item.is_low), never worked out here, so every screen agrees.
"""

from __future__ import annotations

import flet as ft

from ..forms import money
from ..models import ADJUST, CREATE, ISSUE, RECEIVE, Item, Movement, Summary

CATEGORY_ICONS = {
    "Electronics": ft.Icons.MEMORY,
    "3D printing": ft.Icons.VIEW_IN_AR,
    "Safety": ft.Icons.HEALTH_AND_SAFETY,
    "Hardware": ft.Icons.HARDWARE,
    "Tools": ft.Icons.HANDYMAN,
}

MOVEMENT_LOOK = {   # kind -> (icon, words)
    CREATE: (ft.Icons.ADD_BOX_OUTLINED, "Starting stock"),
    RECEIVE: (ft.Icons.MOVE_TO_INBOX, "Received"),
    ISSUE: (ft.Icons.OUTBOX, "Issued"),
    ADJUST: (ft.Icons.FACT_CHECK_OUTLINED, "Counted"),
}


def category_icon(category: str) -> ft.IconData:
    return CATEGORY_ICONS.get(category, ft.Icons.INVENTORY_2_OUTLINED)


def stock_badge(item: Item) -> ft.Control:
    """'Out' / 'Low' pill, or nothing."""
    if not item.is_low:
        return ft.Container(width=0)
    out = item.is_out
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=8, vertical=2), border_radius=10,
        bgcolor=ft.Colors.ERROR_CONTAINER if out else ft.Colors.TERTIARY_CONTAINER,
        content=ft.Text("Out" if out else "Low", size=11, weight=ft.FontWeight.BOLD,
                        color=ft.Colors.ON_ERROR_CONTAINER if out else ft.Colors.ON_TERTIARY_CONTAINER),
    )


def item_tile(item: Item, on_open) -> ft.Control:
    return ft.ListTile(
        key=item.sku,
        leading=ft.Container(
            width=40, height=40, border_radius=20, alignment=ft.Alignment.CENTER,
            bgcolor=ft.Colors.SECONDARY_CONTAINER,
            content=ft.Icon(category_icon(item.category), size=20, color=ft.Colors.ON_SECONDARY_CONTAINER),
        ),
        title=ft.Text(item.name, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
        subtitle=ft.Text(f"{item.sku} · {item.category}", size=12),
        trailing=ft.Column(
            spacing=2, alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.END,
            controls=[ft.Text(str(item.quantity), size=18, weight=ft.FontWeight.W_500), stock_badge(item)],
        ),
        on_click=lambda e: on_open(item.sku),
    )


def summary_card(summary: Summary, low_only: bool, on_low) -> ft.Control:
    def stat(value, label, width=1):
        return ft.Column(spacing=0, expand=width, controls=[
            ft.Text(value, theme_style=ft.TextThemeStyle.TITLE_LARGE),
            ft.Text(label, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ])

    return ft.Card(content=ft.Container(padding=14, content=ft.Row(controls=[
        stat(str(summary.items), "items"),
        stat(f"{summary.units:,}", "units"),
        stat(money(summary.value_cents), "value", width=2),
        ft.Container(
            expand=True, padding=ft.Padding.symmetric(horizontal=8, vertical=4), border_radius=8,
            bgcolor=ft.Colors.TERTIARY_CONTAINER if low_only else None,
            tooltip="Show only low items", on_click=lambda e: on_low(not low_only),
            content=ft.Column(spacing=0, controls=[
                ft.Text(str(summary.low), theme_style=ft.TextThemeStyle.TITLE_LARGE,
                        color=ft.Colors.TERTIARY if summary.low else None),
                ft.Text("low", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ]),
        ),
    ])))


def filter_chips(categories, selected: str, on_select) -> ft.Control:
    def chip(label, value):
        return ft.Chip(label=ft.Text(label), selected=selected == value, show_checkmark=False,
                       on_select=lambda e: on_select(value))

    return ft.Row(scroll=ft.ScrollMode.AUTO, spacing=6,
                  controls=[chip("All", ""), *[chip(c, c) for c in categories]])


def detail_card(item: Item) -> ft.Control:
    def row(label, value):
        return ft.Row(controls=[ft.Text(label, color=ft.Colors.ON_SURFACE_VARIANT, expand=True), ft.Text(value)])

    return ft.Card(content=ft.Container(padding=16, content=ft.Column(spacing=8, controls=[
        ft.Row(controls=[
            ft.Icon(category_icon(item.category), color=ft.Colors.PRIMARY),
            ft.Text(item.name, theme_style=ft.TextThemeStyle.TITLE_MEDIUM, expand=True),
            stock_badge(item),
        ]),
        ft.Row(vertical_alignment=ft.CrossAxisAlignment.END, controls=[
            ft.Text(str(item.quantity), theme_style=ft.TextThemeStyle.DISPLAY_SMALL),
            ft.Text("in stock", color=ft.Colors.ON_SURFACE_VARIANT),
        ]),
        row("Category", item.category),
        row("Reorder at", str(item.reorder_level)),
        row("Unit cost", money(item.unit_cost_cents)),
        row("Stock value", money(item.value_cents)),
    ])))


def movement_tile(m: Movement) -> ft.Control:
    icon, words = MOVEMENT_LOOK.get(m.kind, (ft.Icons.SYNC_ALT, m.kind))
    return ft.ListTile(
        dense=True,
        leading=ft.Icon(icon, color=ft.Colors.ON_SURFACE_VARIANT),
        title=ft.Text(f"{words}{': ' + m.note if m.note else ''}", max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
        subtitle=ft.Text(m.at.strftime("%d %b %Y, %H:%M"), size=12),
        trailing=ft.Text(f"{m.change:+d}", weight=ft.FontWeight.BOLD,
                         color=ft.Colors.PRIMARY if m.change > 0 else ft.Colors.ERROR),
    )


def snack(text: str):
    ft.context.page.show_dialog(ft.SnackBar(ft.Text(text), behavior=ft.SnackBarBehavior.FLOATING))
