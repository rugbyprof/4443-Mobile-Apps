"""
Example 02 - The Colour Scheme
==============================
ONE colour in, a whole scheme out.

    ft.Theme(color_scheme_seed=ft.Colors.TEAL)

From the seed, Material 3 builds about 45 colours, each with a ROLE, in a
light version and a dark version. Pick a seed (or type a hex colour) and
watch both columns change.

How to read a swatch: its background is the role (`primary`) and its
text uses the matching ON- role (`on_primary`). Every role you put things
ON has an ON- partner chosen to be readable on it. Use them in pairs:

    bgcolor=ft.Colors.PRIMARY_CONTAINER, color=ft.Colors.ON_PRIMARY_CONTAINER

Notice:
  * The seed itself is NOT `primary`. It's a starting point; the scheme
    picks tones that work together and are readable.
  * Dark isn't light "inverted": primary gets LIGHTER in dark mode, and
    the surfaces become very dark greys rather than black.

Also new: a LOCAL theme. Each column is a Container with its own `theme`
and `theme_mode`, so one screen can show light and dark at once:

    ft.Container(theme=ft.Theme(color_scheme_seed=seed),
                 dark_theme=ft.Theme(color_scheme_seed=seed),
                 theme_mode=ft.ThemeMode.DARK, ...)

Trap: inside a local-theme Container, a plain ft.Text keeps the PAGE's
text colour. Give text there an explicit role (color=ft.Colors.ON_SURFACE).

Run it:
    flet run examples/02_color_scheme.py
"""

import re

import flet as ft

SEEDS = {
    "Indigo": "#3F51B5",
    "Teal": "#009688",
    "Green": "#4CAF50",
    "Amber": "#FFC107",
    "Orange": "#FF5722",
    "Pink": "#E91E63",
    "Purple": "#9C27B0",
    "Grey": "#607D8B",
}
HEX = re.compile(r"^#?[0-9a-fA-F]{6}$")

# (role, its ON- partner). The scheme guarantees each pair is readable.
PAIRS = [
    ("primary", "on_primary"),
    ("primary_container", "on_primary_container"),
    ("secondary", "on_secondary"),
    ("secondary_container", "on_secondary_container"),
    ("tertiary", "on_tertiary"),
    ("tertiary_container", "on_tertiary_container"),
    ("error", "on_error"),
    ("error_container", "on_error_container"),
    ("surface", "on_surface"),
    ("surface_container_low", "on_surface"),
    ("surface_container", "on_surface"),
    ("surface_container_highest", "on_surface"),
    ("inverse_surface", "on_inverse_surface"),
]


def role(name: str) -> str:
    """'primary_container' -> ft.Colors.PRIMARY_CONTAINER (the role, not a colour)."""
    return getattr(ft.Colors, name.upper())


def swatch(bg: str, fg: str) -> ft.Control:
    return ft.Container(
        bgcolor=role(bg),
        padding=ft.Padding.symmetric(horizontal=8, vertical=6),
        border_radius=6,
        content=ft.Text(bg, size=11, color=role(fg), no_wrap=True),
    )


@ft.component
def SchemeColumn(seed: str, dark: bool):
    """Every role, drawn inside a local theme."""
    return ft.Container(
        expand=True,
        theme=ft.Theme(color_scheme_seed=seed),
        dark_theme=ft.Theme(color_scheme_seed=seed),
        theme_mode=ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT,
        bgcolor=ft.Colors.SURFACE,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=10,
        padding=8,
        content=ft.Column(
            spacing=4,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Text("Dark" if dark else "Light", weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE),
                *[swatch(bg, fg) for bg, fg in PAIRS],
                # outline roles are for borders, so show them as borders
                ft.Container(
                    border=ft.Border.all(2, ft.Colors.OUTLINE),
                    border_radius=6,
                    padding=6,
                    content=ft.Text("outline", size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                ),
                ft.Container(
                    border=ft.Border.all(2, ft.Colors.OUTLINE_VARIANT),
                    border_radius=6,
                    padding=6,
                    content=ft.Text("outline_variant", size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                ),
                ft.Row(
                    spacing=0,
                    controls=[ft.FilledButton("Go"), ft.Checkbox(value=True), ft.Switch(value=True, scale=0.8)],
                ),
            ],
        ),
    )


@ft.component
def SeedDot(name: str, color: str, chosen: bool, on_pick):
    return ft.Container(
        width=32,
        height=32,
        border_radius=16,
        bgcolor=color,
        tooltip=name,
        border=ft.Border.all(3, ft.Colors.ON_SURFACE) if chosen else None,
        on_click=lambda e: on_pick(color),
    )


@ft.component
def App():
    seed, set_seed = ft.use_state(SEEDS["Teal"])
    typed, set_typed = ft.use_state("")

    # The page uses the same seed, so the controls up here match too.
    page = ft.context.page
    page.theme = ft.Theme(color_scheme_seed=seed)
    page.dark_theme = ft.Theme(color_scheme_seed=seed)

    def pick(color: str):
        set_seed(color)
        set_typed("")

    def typed_changed(e):
        text = e.control.value.strip()
        set_typed(text)
        if HEX.match(text):  # only a complete, valid colour becomes the seed
            set_seed("#" + text.lstrip("#").upper())

    bad = bool(typed) and not HEX.match(typed)

    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=10,
        controls=[
            ft.Text("Colour scheme explorer", size=22, weight=ft.FontWeight.BOLD),
            ft.Row(
                spacing=8,
                wrap=True,
                controls=[SeedDot(n, c, c == seed, pick) for n, c in SEEDS.items()],
            ),
            ft.TextField(
                label="…or type a seed colour",
                hint_text="#1E88E5",
                value=typed,
                on_change=typed_changed,
                dense=True,
                error="Six hex digits, like #1E88E5" if bad else None,
            ),
            ft.Row(
                controls=[
                    ft.Container(width=20, height=20, border_radius=4, bgcolor=seed),
                    ft.Text(f"seed {seed}", color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.Container(width=20, height=20, border_radius=4, bgcolor=ft.Colors.PRIMARY),
                    ft.Text("primary (generated)", color=ft.Colors.ON_SURFACE_VARIANT),
                ]
            ),
            ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.START,
                spacing=8,
                controls=[SchemeColumn(seed, dark=False), SchemeColumn(seed, dark=True)],
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "Colour scheme explorer"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
