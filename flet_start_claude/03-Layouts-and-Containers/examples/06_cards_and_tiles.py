"""
Example 06 - Cards, ListTiles and Dividers
==========================================
Ready-made layout controls that save you building rows and columns by hand:

    Card           - a raised (or filled, or outlined) panel that groups content
    ListTile       - one row of a list: leading | title + subtitle | trailing
    ExpansionTile  - a ListTile that opens to show more controls
    Divider        - a horizontal line;  VerticalDivider - a vertical one

Run it:
    flet run examples/06_cards_and_tiles.py
"""

import flet as ft

FAQ = [
    ("When is the deadline?", "Friday at 11:59 PM, through the course page."),
    ("Can I work in pairs?", "Yes, for the exercise. Both names go at the top of the file."),
    ("Which Python version?", "3.10 or newer. Check with: python --version"),
]


def heading(text: str) -> ft.Text:
    return ft.Text(text, theme_style=ft.TextThemeStyle.TITLE_MEDIUM)


def variant_card(variant: ft.CardVariant, icon: ft.IconData) -> ft.Card:
    return ft.Card(
        variant=variant,
        expand=True,
        content=ft.Container(
            padding=12,
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[ft.Icon(icon), ft.Text(variant.name, size=12)],
            ),
        ),
    )


def stat(value: str, label: str) -> ft.Column:
    return ft.Column(
        expand=True,
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER,
        controls=[ft.Text(value, size=20, weight=ft.FontWeight.BOLD), ft.Text(label, size=12, color=ft.Colors.GREY_700)],
    )


def main(page: ft.Page):
    page.title = "Cards and Tiles"
    page.padding = 16
    page.spacing = 12
    page.scroll = ft.ScrollMode.AUTO
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    if not page.web:
        page.window.width = 420
        page.window.height = 900

    status = ft.Text("Tap a row in the settings card.", color=ft.Colors.GREY_700)

    def tapped(e):
        status.value = f"Tapped: {e.control.title.value}"
        page.update()

    wifi = ft.Switch(value=True)

    settings = ft.Card(
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,  # the tap highlight respects the rounded corners
        content=ft.Column(
            spacing=0,
            controls=[
                ft.ListTile(
                    leading=ft.Icon(ft.Icons.PERSON),
                    title=ft.Text("Account"),
                    subtitle=ft.Text("Name, email, password"),
                    trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                    on_click=tapped,
                ),
                ft.Divider(height=1),
                ft.ListTile(
                    leading=ft.Icon(ft.Icons.WIFI),
                    title=ft.Text("Wi-Fi"),
                    trailing=wifi,
                    on_click=tapped,
                ),
                ft.Divider(height=1),
                ft.ListTile(
                    leading=ft.Icon(ft.Icons.LANGUAGE),
                    title=ft.Text("Language"),
                    trailing=ft.Text("English", color=ft.Colors.GREY_700),
                    on_click=tapped,
                ),
                ft.Divider(height=1),
                ft.ListTile(
                    leading=ft.Icon(ft.Icons.NOTIFICATIONS),
                    title=ft.Text("Notifications"),
                    subtitle=ft.Text("Long subtitles wrap onto a second line when the tile is too narrow to fit them"),
                    is_three_line=True,
                    trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                    on_click=tapped,
                ),
            ],
        ),
    )

    stats = ft.Card(
        content=ft.Container(
            height=72,  # a VerticalDivider is as tall as its Row, so the Row needs a height
            content=ft.Row(
                controls=[
                    stat("42", "Posts"),
                    ft.VerticalDivider(leading_indent=16, trailing_indent=16),
                    stat("1.2k", "Followers"),
                    ft.VerticalDivider(leading_indent=16, trailing_indent=16),
                    stat("180", "Following"),
                ],
            ),
        ),
    )

    faq = ft.Card(
        variant=ft.CardVariant.OUTLINED,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,  # keep the tiles inside the rounded corners
        content=ft.Column(
            spacing=0,
            controls=[
                ft.ExpansionTile(
                    title=ft.Text(question),
                    leading=ft.Icon(ft.Icons.HELP_OUTLINE),
                    controls=[ft.ListTile(title=ft.Text(answer))],
                    # no lines above and below an open tile (the card has its own border)
                    shape=ft.RoundedRectangleBorder(),
                    collapsed_shape=ft.RoundedRectangleBorder(),
                )
                for question, answer in FAQ
            ],
        ),
    )

    page.appbar = ft.AppBar(title=ft.Text("Cards and Tiles"))
    page.add(
        heading("1. Card variants"),
        ft.Row(
            [
                variant_card(ft.CardVariant.ELEVATED, ft.Icons.LAYERS),
                variant_card(ft.CardVariant.FILLED, ft.Icons.SQUARE),
                variant_card(ft.CardVariant.OUTLINED, ft.Icons.CROP_SQUARE),
            ]
        ),
        heading("2. A settings list: ListTiles in a Card"),
        settings,
        status,
        heading("3. Stats with VerticalDividers"),
        stats,
        heading("4. ExpansionTile: tap a question"),
        faq,
    )


if __name__ == "__main__":
    ft.run(main)
