"""
Example 01 - Display Controls: Text, Icons, Avatars, Badges
===========================================================
Display controls SHOW information. The user can read them but not change
them.

Run it:
    flet run examples/01_display.py
"""

import flet as ft

LONG_TEXT = (
    "Flet turns Python into Flutter widgets. This sentence is deliberately "
    "long so you can see what happens when text does not fit: with max_lines "
    "and overflow it is cut off neatly instead of pushing everything down."
)


def section(title: str) -> ft.Text:
    return ft.Text(
        title, theme_style=ft.TextThemeStyle.TITLE_MEDIUM, color=ft.Colors.PRIMARY
    )


def main(page: ft.Page):
    page.title = "Display Controls"
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

    page.add(
        # ---- 1. Theme text styles: the preferred way to size text -----------
        section("1. Theme text styles"),
        ft.Text("Display small", theme_style=ft.TextThemeStyle.TITLE_LARGE),
        ft.Text("Headline medium", theme_style=ft.TextThemeStyle.HEADLINE_MEDIUM),
        ft.Text("Title large", theme_style=ft.TextThemeStyle.DISPLAY_SMALL),
        ft.Text("Body medium (the default)", theme_style=ft.TextThemeStyle.BODY_MEDIUM),
        ft.Text("Label small", theme_style=ft.TextThemeStyle.LABEL_SMALL),
        ft.Divider(),
        # ---- 2. Styling text by hand ----------------------------------------
        section("2. Styling text by hand"),
        ft.Text("Bold", weight=ft.FontWeight.BOLD),
        ft.Text("Italic and coloured", italic=True, color=ft.Colors.DEEP_ORANGE),
        # If you set a background colour, set the text colour too - otherwise
        # dark mode may put light text on your light background.
        ft.Text("Size 24 with a background", size=24, bgcolor=ft.Colors.YELLOW_100, color=ft.Colors.BLACK),
        ft.Container(  # centred inside a full-width box
            content=ft.Text("Centred text"),
            alignment=ft.Alignment.CENTER,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,  # theme colour: adapts to dark mode
            padding=8,
        ),
        ft.Divider(),
        # ---- 3. Long text -----------------------------------------------------
        section("3. Long text"),
        ft.Text(LONG_TEXT, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
        ft.Text("Selectable: press and hold (or drag) to copy me.", selectable=True),
        ft.Divider(),
        # ---- 4. Rich text: different styles inside one Text --------------------
        section("4. Rich text with spans"),
        ft.Text(
            spans=[
                ft.TextSpan("Mix "),
                ft.TextSpan("bold", ft.TextStyle(weight=ft.FontWeight.BOLD)),
                ft.TextSpan(", "),
                ft.TextSpan("colour", ft.TextStyle(color=ft.Colors.PINK)),
                ft.TextSpan(" and "),
                ft.TextSpan(
                    "links",
                    ft.TextStyle(
                        color=ft.Colors.BLUE, decoration=ft.TextDecoration.UNDERLINE
                    ),
                    url="https://flet.dev",
                ),
                ft.TextSpan(" in one paragraph."),
            ]
        ),
        ft.Divider(),
        # ---- 5. Icons -----------------------------------------------------------
        section("5. Icons"),
        ft.Row(
            controls=[
                ft.Icon(ft.Icons.HOME),
                ft.Icon(ft.Icons.FAVORITE, color=ft.Colors.RED),
                ft.Icon(ft.Icons.STAR, color=ft.Colors.AMBER, size=40),
                ft.Icon(ft.Icons.STAR_OUTLINE, color=ft.Colors.AMBER, size=40),
                # tooltip= works on (almost) every control: hover or long-press
                ft.Icon(ft.Icons.INFO, tooltip="I am a tooltip"),
            ]
        ),
        ft.Divider(),
        # ---- 6. Avatars and badges ---------------------------------------------
        section("6. Avatars and badges"),
        ft.Row(
            spacing=16,
            controls=[
                ft.CircleAvatar(content=ft.Text("AL")),
                ft.CircleAvatar(
                    content=ft.Icon(ft.Icons.PERSON), bgcolor=ft.Colors.TEAL_200
                ),
                ft.CircleAvatar(
                    content=ft.Text("GH"),
                    bgcolor=ft.Colors.PURPLE,
                    color=ft.Colors.WHITE,
                    radius=28,
                ),
                # badge= also works on (almost) every control
                ft.Icon(ft.Icons.NOTIFICATIONS, size=32, badge="3"),
                ft.Icon(ft.Icons.MAIL, size=32, badge=ft.Badge(small_size=10)),
            ],
        ),
    )


if __name__ == "__main__":
    ft.run(main)
