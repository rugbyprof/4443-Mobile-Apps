"""
components.py - the small pieces the screens are made of
========================================================
Plain functions that return controls (Module 05): they get everything
they show as arguments and report taps through callbacks. None of them
reads the state or changes anything, so they're easy to reuse, and the
cheapest kind of screen test (Module 18).
"""

from __future__ import annotations

from datetime import date

import flet as ft

from ..models import AGAIN, EASY, GOOD, HARD, RATING_NAMES, Card, DeckSummary

MAX_WIDTH = 640                     # on a tablet or a desktop, content stays readable

RATING_COLORS = {AGAIN: ft.Colors.ERROR, HARD: ft.Colors.TERTIARY, GOOD: ft.Colors.PRIMARY, EASY: ft.Colors.SECONDARY}


def page_body(*controls, scroll=True, spacing=12) -> ft.Control:
    """A column of content, centred and no wider than MAX_WIDTH (Module 08)."""
    return ft.Container(
        expand=True, alignment=ft.Alignment.TOP_CENTER, padding=ft.Padding.symmetric(horizontal=12),
        content=ft.Container(max_width=MAX_WIDTH, content=ft.Column(
            list(controls), spacing=spacing, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            scroll=ft.ScrollMode.AUTO if scroll else None, expand=True)))


def snack(text: str):
    if text:
        ft.context.page.show_dialog(ft.SnackBar(ft.Text(text), behavior=ft.SnackBarBehavior.FLOATING))


def muted(text: str, **kw) -> ft.Text:
    return ft.Text(text, color=ft.Colors.ON_SURFACE_VARIANT, **kw)


def empty_state(icon: ft.IconData, title: str, text: str, *actions) -> ft.Control:
    return ft.Container(padding=ft.Padding.symmetric(vertical=40, horizontal=16), content=ft.Column(
        horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10, controls=[
            ft.Icon(icon, size=56, color=ft.Colors.OUTLINE),
            ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_MEDIUM, text_align=ft.TextAlign.CENTER),
            muted(text, text_align=ft.TextAlign.CENTER),
            ft.Row(list(actions), alignment=ft.MainAxisAlignment.CENTER, wrap=True),
        ]))


def count_text(summary: DeckSummary) -> str:
    parts = []
    if summary.new:
        parts.append(f"{summary.new} new")
    if summary.due:
        parts.append(f"{summary.due} due")
    parts.append(f"{summary.total} card{'' if summary.total == 1 else 's'}")
    return " · ".join(parts)


def deck_tile(summary: DeckSummary, on_open) -> ft.Control:
    deck = summary.deck
    badge = (ft.Container(
        bgcolor=ft.Colors.PRIMARY, border_radius=12, padding=ft.Padding.symmetric(horizontal=10, vertical=4),
        content=ft.Text(str(summary.to_study), color=ft.Colors.ON_PRIMARY, weight=ft.FontWeight.BOLD))
        if summary.to_study else ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, color=ft.Colors.OUTLINE))
    return ft.Card(key=f"deck-{deck.id}", content=ft.ListTile(
        leading=ft.Icon(ft.Icons.LIBRARY_BOOKS if deck.source else ft.Icons.STYLE_OUTLINED, color=ft.Colors.PRIMARY),
        title=ft.Text(deck.name, weight=ft.FontWeight.W_500),
        subtitle=ft.Text(count_text(summary)),
        trailing=badge,
        on_click=lambda e: on_open(deck.id),
    ))


def due_text(card: Card, today: date) -> str:
    if card.is_new:
        return "new"
    days = (card.due - today).days
    if days <= 0:
        return "due today"
    return "due tomorrow" if days == 1 else f"due in {days} days"


def card_tile(card: Card, today: date, on_open) -> ft.Control:
    """The question and when it's due. Not the answer: the list shouldn't spoil a study session."""
    return ft.ListTile(
        key=f"card-{card.id}",
        leading=ft.Icon(ft.Icons.FIBER_NEW_OUTLINED if card.is_new else ft.Icons.REPLAY, size=20,
                        color=ft.Colors.PRIMARY if card.is_new or card.is_due(today) else ft.Colors.OUTLINE),
        title=ft.Text(card.front, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
        subtitle=muted(due_text(card, today), size=12),
        on_click=lambda e: on_open(card),
    )


def stat_tile(value: str, label: str, icon: ft.IconData, key: str | None = None) -> ft.Control:
    return ft.Container(
        key=key, col={"xs": 6, "md": 3}, padding=12, border_radius=12, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
        content=ft.Column(spacing=2, controls=[
            ft.Icon(icon, color=ft.Colors.PRIMARY, size=20),
            ft.Text(value, size=24, weight=ft.FontWeight.BOLD),
            muted(label, size=12),
        ]))


def bar_chart(title: str, days: tuple, highlight: date | None = None, height: int = 110) -> ft.Control:
    """A bar per (date, number): drawn with Containers, no chart package needed (Module 08)."""
    top = max([n for _, n in days] + [1])
    bars = []
    for day, n in days:
        bars.append(ft.Column(expand=True, spacing=4, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                              alignment=ft.MainAxisAlignment.END, controls=[
            ft.Text(str(n) if n else "", size=11),
            ft.Container(height=max(2, round(height * n / top)), border_radius=4,
                         bgcolor=ft.Colors.PRIMARY if day == highlight else ft.Colors.PRIMARY_CONTAINER),
            muted(day.strftime("%a")[:2], size=11),
        ]))
    return ft.Column(spacing=8, controls=[
        ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_SMALL),
        ft.Container(height=height + 40, content=ft.Row(bars, spacing=6, vertical_alignment=ft.CrossAxisAlignment.END)),
    ])


def flash_card(text: str, label: str, answer: str | None = None) -> ft.Control:
    """The card in a study session: the question, and the answer under a line once it's shown."""
    controls = [muted(label, size=12), ft.Text(text, size=22, weight=ft.FontWeight.W_500, text_align=ft.TextAlign.CENTER)]
    if answer is not None:
        controls += [ft.Divider(), ft.Text(answer, key="answer", size=20, text_align=ft.TextAlign.CENTER,
                                           color=ft.Colors.PRIMARY)]
    return ft.Card(elevation=2, content=ft.Container(
        padding=24, content=ft.Column(controls, spacing=12, horizontal_alignment=ft.CrossAxisAlignment.CENTER)))


def rating_buttons(choices: list[tuple[int, str]], on_rate) -> ft.Control:
    """Again / Hard / Good / Easy, each with when the card comes back."""
    return ft.Row(spacing=6, controls=[
        ft.Button(
            expand=True, on_click=lambda e, r=rating: on_rate(r),
            style=ft.ButtonStyle(color=RATING_COLORS[rating], padding=ft.Padding.symmetric(vertical=10),
                                 shape=ft.RoundedRectangleBorder(radius=12)),
            content=ft.Column(spacing=0, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Text(RATING_NAMES[rating], weight=ft.FontWeight.BOLD),
                ft.Text(when, size=11),
            ]))
        for rating, when in choices
    ])


def progress(done: int, total: int) -> ft.Control:
    return ft.ProgressBar(value=done / total if total else 0, border_radius=4)
