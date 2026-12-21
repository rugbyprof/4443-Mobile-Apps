"""
live_ui.py - Small pieces of UI shared by this module's examples
================================================================
    Heartbeat()            re-renders ten times a second: if it stops, the app is frozen
    sparkline(values)      a little line chart, drawn on a Canvas
    dash_card(...)         a dashboard card: title, body, and a footer line
    use_clock(every)       a custom hook: the time now, updated every `every` seconds
"""

import asyncio
from datetime import datetime

import flet as ft
import flet.canvas as cv


@ft.component
def Heartbeat():
    """Re-renders every 0.1 s, so you can SEE when the app is frozen (Module 12)."""
    ticks, set_ticks = ft.use_state(0)

    async def beat():
        while True:
            await asyncio.sleep(0.1)
            set_ticks(lambda n: n + 1)

    ft.use_effect(beat, [])
    return ft.Row(
        spacing=6,
        controls=[
            ft.Icon(ft.Icons.FAVORITE if ticks % 10 < 5 else ft.Icons.FAVORITE_BORDER, color=ft.Colors.ERROR, size=18),
            ft.Text(f"App alive for {ticks / 10:.1f} s", color=ft.Colors.ON_SURFACE_VARIANT),
        ],
    )


def use_clock(every: float = 1) -> datetime:
    """A CUSTOM HOOK: a plain function that calls hooks, used inside a
    component like any other hook:

        now = use_clock(1)       # re-renders this component once a second

    The loop runs as an async effect: Flet cancels it when the component
    goes away, so nothing keeps ticking for a screen that isn't there."""
    now, set_now = ft.use_state(datetime.now())

    async def tick():
        while True:
            await asyncio.sleep(every)
            set_now(datetime.now())

    ft.use_effect(tick, [every])
    return now


def sparkline(values, width: float = 280, height: float = 48, color=ft.Colors.PRIMARY) -> ft.Control:
    """A line through `values`, scaled to fill width x height. Needs 2+ values."""
    if len(values) < 2:
        return ft.Container(width=width, height=height)
    low, high = min(values), max(values)
    span = (high - low) or 1
    step = width / (len(values) - 1)
    points = [(i * step, height - 3 - (v - low) / span * (height - 6)) for i, v in enumerate(values)]
    return cv.Canvas(
        width=width,
        height=height,
        shapes=[
            cv.Path(
                elements=[cv.Path.MoveTo(*points[0]), *[cv.Path.LineTo(x, y) for x, y in points[1:]]],
                paint=ft.Paint(color=color, stroke_width=2, style=ft.PaintingStyle.STROKE,
                               stroke_join=ft.StrokeJoin.ROUND, stroke_cap=ft.StrokeCap.ROUND),
            ),
            cv.Circle(points[-1][0], points[-1][1], 3.5, paint=ft.Paint(color=color)),
        ],
    )


def dash_card(title: str, icon, body: ft.Control, footer: str = "", footer_color=None,
              busy: bool = False, actions=None, col=None) -> ft.Control:
    """One dashboard card. `busy` shows a thin progress bar at the top
    WITHOUT hiding what's already there: refreshing shouldn't blank it."""
    return ft.Card(
        col=col,
        content=ft.Column(
            spacing=0,
            controls=[
                ft.ProgressBar(height=3, visible=busy),
                ft.Container(height=3, visible=not busy),
                ft.Container(
                    padding=ft.Padding.only(left=16, right=8, top=6, bottom=12),
                    content=ft.Column(
                        spacing=8,
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Icon(icon, color=ft.Colors.PRIMARY, size=20),
                                    ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_MEDIUM, expand=True),
                                    *(actions or []),
                                ],
                            ),
                            body,
                            *([ft.Text(footer, size=12, color=footer_color or ft.Colors.ON_SURFACE_VARIANT)] if footer else []),
                        ],
                    ),
                ),
            ],
        ),
    )
