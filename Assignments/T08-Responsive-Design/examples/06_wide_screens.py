"""
Example 06 - Wide Screens: Don't Just Stretch
=============================================
An app that only stretches looks fine on a phone and silly on a laptop:
lines of text 200 characters long, a button a metre wide. Wide screens
need their own decisions. This article screen makes three:

  1. LIMIT LINE LENGTH. Comfortable reading is roughly 45-75 characters
     per line. The article sits in a Container with max_width=520 (about
     74 characters of 16-pixel text), centred. Switch "Limit width" off on
     a wide window and try reading. (The estimate in the corner is
     approximate: width / 7.)

  2. USE THE SPACE. From "expanded" (840+) a Contents panel appears
     beside the article, instead of the article simply getting wider.
     (Not on a phone held sideways: it's wide enough, but too short.)

  3. ORIENTATION. A phone held sideways is wide but SHORT. A 180-high
     picture above the text would leave almost no room to read, so in
     landscape the picture moves beside the text. Try 852 x 393.

Also: the screen is wrapped in ft.SafeArea, so on a phone nothing sits
under the notch or the gesture bar (Module 03).

Run it:
    flet run examples/06_wide_screens.py
"""

import flet as ft
from screen import Screen, watch_screen

TITLE = "Why are there two tides a day?"
SECTIONS = [
    ("The Moon pulls", "The Moon's gravity pulls on the whole Earth, but it pulls hardest on the side "
     "nearest to it. The ocean there bulges towards the Moon. That much most people expect."),
    ("The far side bulges too", "The surprise is the second bulge, on the side facing away. The Moon pulls "
     "the solid Earth more strongly than it pulls the far ocean, so the Earth is tugged slightly away from "
     "that water, leaving it heaped up behind. Two bulges, on opposite sides."),
    ("The Earth turns underneath", "The bulges stay roughly lined up with the Moon while the Earth spins "
     "beneath them once a day. Any beach passes through both bulges, so it gets two high tides and two low "
     "tides. Because the Moon moves along its orbit too, the cycle takes about 24 hours and 50 minutes, which "
     "is why high tide is about 50 minutes later each day."),
    ("The Sun joins in", "The Sun raises tides as well, a bit under half as strong. When Sun and Moon line up, "
     "at new and full moon, their bulges add up to extra-high spring tides. At half moon they partly cancel "
     "into gentler neap tides."),
]


@ft.component
def Picture(height: float | None = None, width: float | None = None):
    """A stand-in for a photo: a gradient with an icon."""
    return ft.Container(
        height=height,
        width=width,
        border_radius=12,
        gradient=ft.LinearGradient(colors=[ft.Colors.PRIMARY, ft.Colors.TERTIARY]),
        alignment=ft.Alignment.CENTER,
        content=ft.Icon(ft.Icons.WAVES, size=64, color=ft.Colors.ON_PRIMARY),
    )


@ft.component
def ArticleText():
    width, set_width = ft.use_state(0)
    return ft.Container(
        on_size_change=lambda e: set_width(round(e.width)),
        content=ft.Column(
            spacing=12,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text("SCIENCE · 3 MIN READ", theme_style=ft.TextThemeStyle.LABEL_SMALL, color=ft.Colors.PRIMARY),
                        ft.Text(f"≈ {width // 7} characters per line", size=11, color=ft.Colors.TERTIARY),
                    ],
                ),
                ft.Text(TITLE, theme_style=ft.TextThemeStyle.HEADLINE_MEDIUM),
                *[
                    item
                    for heading, body in SECTIONS
                    for item in (
                        ft.Text(heading, theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                        ft.Text(body, size=16, color=ft.Colors.ON_SURFACE),
                    )
                ],
            ],
        ),
    )


@ft.component
def Contents():
    return ft.Container(
        width=220,
        padding=16,
        border_radius=12,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        content=ft.Column(
            spacing=10,
            controls=[ft.Text("Contents", theme_style=ft.TextThemeStyle.TITLE_SMALL, color=ft.Colors.PRIMARY)]
            + [ft.Text(f"{i}. {heading}", color=ft.Colors.ON_SURFACE_VARIANT) for i, (heading, _) in enumerate(SECTIONS, 1)],
        ),
    )


@ft.component
def App(screen: Screen):
    limit, set_limit = ft.use_state(True)

    landscape_phone = not screen.portrait and screen.height < 500
    if landscape_phone:
        # Wide but short: picture beside the text, not above it.
        article = ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.START,
            spacing=20,
            controls=[ft.Container(expand=2, content=Picture(height=220)), ft.Container(expand=3, content=ArticleText())],
        )
    else:
        article = ft.Column(spacing=16, controls=[Picture(height=180), ArticleText()])

    if limit and not landscape_phone:  # sideways, the text column is already narrow enough
        article = ft.Container(max_width=520, content=article)  # 1. limit line length

    if screen.size_class in ("expanded", "large") and not landscape_phone:
        # 2. use the space: contents beside the article
        body = ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.START,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=32,
            controls=[Contents(), ft.Container(expand=not limit, content=article)],
        )
    else:
        # Centre it. (Not inside an expand=True box: a box forced to full width
        # forces its child to full width too, and max_width is ignored.)
        body = ft.Container(alignment=ft.Alignment.TOP_CENTER, content=article)

    return ft.SafeArea(
        expand=True,
        content=ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=16,
            controls=[
                ft.Row(
                    wrap=True,
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(
                            f"{screen.width:.0f} × {screen.height:.0f} · {screen.size_class}"
                            + (" · landscape phone" if landscape_phone else ""),
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                        ft.Switch(label="Limit width", value=limit, on_change=lambda e: set_limit(e.control.value)),
                    ],
                ),
                body,
            ],
        ),
    )


def main(page: ft.Page):
    page.title = "Wide screens"
    page.padding = 20
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.CYAN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App, watch_screen(page))


if __name__ == "__main__":
    ft.run(main)
