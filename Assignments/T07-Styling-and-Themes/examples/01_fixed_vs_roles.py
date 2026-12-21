"""
Example 01 - The Dark-Mode Bug
==============================
Two copies of the same profile card. Flip the "Dark mode" switch.

    BEFORE uses FIXED colours:   bgcolor=ft.Colors.WHITE, color=ft.Colors.BLACK,
                                 color=ft.Colors.GREY_700, "#1565C0" ...
    AFTER uses COLOUR ROLES:     ft.Colors.SURFACE_CONTAINER_LOW, ON_SURFACE,
                                 ON_SURFACE_VARIANT, PRIMARY ...

In light mode they look almost the same. In dark mode the BEFORE card
breaks in three ways (the numbers on the card match the list below it):

  1. The card is still WHITE, but the name has NO colour set, so it uses
     the theme's text colour, which is now WHITE. White on white.
  2. The caption under the card was set to BLACK, and now sits on the
     dark page. Black on almost-black.
  3. The card and button can't change: a fixed colour is the same in
     every theme. A white glare on a dark screen, and a blue button
     that doesn't match the app's indigo in either mode.

A ROLE is a job ("the colour of text on a surface"), not a colour. The
theme decides the actual colour for each role, separately for light and
dark, so the AFTER card is right in both without a single `if dark:`.

Also new here: how a component changes the PAGE's theme mode. The choice
lives in state (`dark`), and every render copies it onto the page:

    ft.context.page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT

Run it:
    flet run examples/01_fixed_vs_roles.py
"""

import flet as ft

# A small numbered marker, so the card can point at its own bugs.
def bug(n: int) -> ft.Control:
    return ft.Container(
        content=ft.Text(str(n), size=11, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
        bgcolor=ft.Colors.RED_600,
        width=18,
        height=18,
        border_radius=9,
        alignment=ft.Alignment.CENTER,
    )


@ft.component
def BeforeCard():
    """Fixed colours everywhere. Looks fine... in light mode."""
    return ft.Column(
        spacing=4,
        controls=[
            ft.Container(
                bgcolor=ft.Colors.WHITE,                      # fixed
                border=ft.Border.all(1, ft.Colors.GREY_300),  # fixed
                border_radius=12,
                padding=16,
                content=ft.Column(
                    spacing=10,
                    controls=[
                        ft.Row([
                            ft.CircleAvatar(content=ft.Text("AL"), bgcolor="#BBDEFB", color="#0D47A1"),
                            ft.Column(
                                spacing=0,
                                controls=[
                                    ft.Row([ft.Text("Ada Lovelace", size=18, weight=ft.FontWeight.BOLD), bug(1)]),  # no colour!
                                    ft.Text("@ada · Analyst", color=ft.Colors.GREY_700),  # fixed
                                ],
                            ),
                        ]),
                        ft.Text("Writes programs for machines that don't exist yet.", color=ft.Colors.GREY_800),
                        ft.Divider(color=ft.Colors.GREY_300),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text("128 followers", color=ft.Colors.GREY_700),
                                ft.Row([bug(3), ft.Button("Follow", bgcolor="#1565C0", color=ft.Colors.WHITE)]),  # fixed
                            ],
                        ),
                    ],
                ),
            ),
            ft.Row([ft.Text("Joined 1843", size=12, color=ft.Colors.BLACK), bug(2)]),  # fixed, on the PAGE
        ],
    )


@ft.component
def AfterCard():
    """The same card, with a role for every colour."""
    return ft.Column(
        spacing=4,
        controls=[
            ft.Container(
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                border_radius=12,
                padding=16,
                content=ft.Column(
                    spacing=10,
                    controls=[
                        ft.Row([
                            ft.CircleAvatar(
                                content=ft.Text("AL"),
                                bgcolor=ft.Colors.PRIMARY_CONTAINER,
                                color=ft.Colors.ON_PRIMARY_CONTAINER,
                            ),
                            ft.Column(
                                spacing=0,
                                controls=[
                                    ft.Text("Ada Lovelace", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE),
                                    ft.Text("@ada · Analyst", color=ft.Colors.ON_SURFACE_VARIANT),
                                ],
                            ),
                        ]),
                        ft.Text("Writes programs for machines that don't exist yet.", color=ft.Colors.ON_SURFACE),
                        ft.Divider(color=ft.Colors.OUTLINE_VARIANT),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text("128 followers", color=ft.Colors.ON_SURFACE_VARIANT),
                                ft.FilledButton("Follow"),  # theme colours by default
                            ],
                        ),
                    ],
                ),
            ),
            ft.Text("Joined 1843", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ],
    )


def label(text: str) -> ft.Control:
    return ft.Text(text, size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY)


@ft.component
def App():
    dark, set_dark = ft.use_state(False)

    # The choice lives in state; each render copies it onto the page.
    ft.context.page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT

    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=12,
        controls=[
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text("The dark-mode bug", size=22, weight=ft.FontWeight.BOLD),
                    ft.Row(
                        spacing=4,
                        controls=[
                            ft.Icon(ft.Icons.DARK_MODE if dark else ft.Icons.LIGHT_MODE),
                            ft.Switch(value=dark, on_change=lambda e: set_dark(e.control.value)),
                        ],
                    ),
                ],
            ),
            label("BEFORE: fixed colours"),
            BeforeCard(),
            label("AFTER: colour roles"),
            AfterCard(),
            ft.Container(
                padding=12,
                border_radius=8,
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                content=ft.Text(
                    "In dark mode, BEFORE breaks:\n"
                    "1  the name has no colour, so it turns white, on a card that stays white\n"
                    "2  black text on the dark page\n"
                    "3  the card and button can't adapt: a white glare on a dark screen, and a blue that isn't the theme's",
                    size=13,
                    color=ft.Colors.ON_SURFACE,
                ),
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "The dark-mode bug"
    page.padding = 20
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    page.dark_theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
