"""
Example 05 - Components That Measure Themselves
===============================================
Screen size isn't always the question. A weather card in a narrow
sidebar has less room than the same card in the main area, on the SAME
screen. And Example 02 showed that ResponsiveRow only knows the screen.

So this card measures ITSELF:

    width, set_width = ft.use_state(0)
    return ft.Container(
        on_size_change=lambda e: set_width(e.width),   # Flet reports our size
        content=tiny(...) if width < 220 else stacked(...) if width < 440 else wide(...),
    )

The same WeatherCard appears three times: in two panes whose split you
control with the slider, and full width underneath. Drag the slider (or
resize the window): each card picks its own layout from its own width.

    tiny     under 220   icon, temperature, city
    stacked  220 - 439   plus high/low, wind and humidity
    wide     440 and up  everything, side by side

Two rules for measuring:
  * Measure a box whose width comes from its PARENT (expand, or a stretched
    Column), not from its content. If the content decided the width, a new
    layout could change the width, which changes the layout... a loop.
  * The first render happens before the first measurement (width 0), so
    pick a sensible small layout for that frame.

`use_state`'s setter ignores a value equal to the current one, so a
height-only change (same width) doesn't re-render.

Run it:
    flet run examples/05_measure_yourself.py
"""

from dataclasses import dataclass

import flet as ft


@dataclass(frozen=True)
class Weather:
    city: str
    temp: int
    high: int
    low: int
    icon: str
    sky: str
    wind: int
    humidity: int


DALLAS = Weather("Dallas", 31, 34, 22, ft.Icons.WB_SUNNY, "Sunny", 14, 40)
OSLO = Weather("Oslo", 4, 6, -1, ft.Icons.AC_UNIT, "Snow showers", 22, 85)
LIMA = Weather("Lima", 19, 21, 16, ft.Icons.CLOUD, "Overcast", 9, 78)


def detail(icon: ft.IconData, text: str) -> ft.Control:
    return ft.Row(
        spacing=4,
        tight=True,
        controls=[ft.Icon(icon, size=16, color=ft.Colors.ON_SURFACE_VARIANT), ft.Text(text, size=13, color=ft.Colors.ON_SURFACE_VARIANT)],
    )


def tiny(w: Weather) -> ft.Control:
    return ft.Column(
        spacing=2,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Icon(w.icon, size=32, color=ft.Colors.PRIMARY),
            ft.Text(f"{w.temp}°", theme_style=ft.TextThemeStyle.HEADLINE_MEDIUM),
            ft.Text(w.city, size=12, color=ft.Colors.ON_SURFACE_VARIANT, no_wrap=True),
        ],
    )


def stacked(w: Weather) -> ft.Control:
    return ft.Column(
        spacing=6,
        controls=[
            ft.Text(w.city, theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
            ft.Row([ft.Icon(w.icon, size=40, color=ft.Colors.PRIMARY), ft.Text(f"{w.temp}°", theme_style=ft.TextThemeStyle.DISPLAY_SMALL)]),
            ft.Text(f"{w.sky} · H {w.high}° L {w.low}°", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Row(wrap=True, controls=[detail(ft.Icons.AIR, f"{w.wind} km/h"), detail(ft.Icons.WATER_DROP, f"{w.humidity}%")]),
        ],
    )


def wide(w: Weather) -> ft.Control:
    return ft.Row(
        spacing=20,
        controls=[
            ft.Icon(w.icon, size=64, color=ft.Colors.PRIMARY),
            ft.Column(
                spacing=0,
                expand=True,
                controls=[
                    ft.Text(f"{w.temp}°", theme_style=ft.TextThemeStyle.DISPLAY_MEDIUM),
                    ft.Text(f"{w.city} · {w.sky}", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                ],
            ),
            ft.Column(
                spacing=6,
                controls=[
                    detail(ft.Icons.ARROW_UPWARD, f"High {w.high}°"),
                    detail(ft.Icons.ARROW_DOWNWARD, f"Low {w.low}°"),
                    detail(ft.Icons.AIR, f"Wind {w.wind} km/h"),
                    detail(ft.Icons.WATER_DROP, f"Humidity {w.humidity}%"),
                ],
            ),
        ],
    )


@ft.component
def WeatherCard(weather: Weather):
    width, set_width = ft.use_state(0)
    if width < 220:
        mode, content = "tiny", tiny(weather)
    elif width < 440:
        mode, content = "stacked", stacked(weather)
    else:
        mode, content = "wide", wide(weather)

    return ft.Container(
        on_size_change=lambda e: set_width(round(e.width)),  # round: ignore sub-pixel jitter
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=12,
        padding=12,
        content=ft.Column(
            spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER if mode == "tiny" else ft.CrossAxisAlignment.START,
            controls=[
                content,
                ft.Text(f"measured {width} → {mode}", size=11, color=ft.Colors.TERTIARY),
            ],
        ),
    )


@ft.component
def App():
    split, set_split = ft.use_state(35)  # left pane's share, in percent

    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=12,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,  # full-width card gets its width from here
        controls=[
            ft.Text("Components that measure themselves", theme_style=ft.TextThemeStyle.TITLE_LARGE),
            ft.Row(
                controls=[
                    ft.Text(f"Split {split} / {100 - split}", width=110),
                    ft.Slider(value=split, min=15, max=85, divisions=14, expand=True, on_change=lambda e: set_split(int(e.control.value))),
                ]
            ),
            ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    ft.Column(expand=split, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[WeatherCard(DALLAS)]),
                    ft.Column(expand=100 - split, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[WeatherCard(OSLO)]),
                ],
            ),
            WeatherCard(LIMA),
        ],
    )


def main(page: ft.Page):
    page.title = "Measure yourself"
    page.padding = 20
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.LIGHT_BLUE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
