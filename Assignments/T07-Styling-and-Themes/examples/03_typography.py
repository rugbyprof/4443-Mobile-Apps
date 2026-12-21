"""
Example 03 - Typography
=======================
Until now we've written sizes by hand: size=22, weight=BOLD. Material
has a TYPE SCALE instead: 15 named text styles in five groups.

    ft.Text("Welcome", theme_style=ft.TextThemeStyle.HEADLINE_SMALL)

    Display    huge numbers and splash text       57 / 45 / 36
    Headline   screen titles                      32 / 28 / 24
    Title      card and section titles            22 / 16 / 14
    Body       paragraphs, the text people read   16 / 14 / 12
    Label      buttons, chips, captions           14 / 12 / 11

A name says what the text IS, so the theme can change how it looks in
one place. Try:

  * FONT: one setting, `ft.Theme(font_family="Atkinson")`, changes every
    piece of text: headings, body, the button, the text field.
  * FANCY HEADINGS: overrides only the headline/title styles in the
    theme's `text_theme`. Everything that uses those names follows.

Custom fonts are registered once on the page, by name:

    page.fonts = {"Atkinson": "https://.../AtkinsonHyperlegible-Regular.ttf"}

A URL needs the internet; for a real app, put the .ttf in an `assets`
folder and use its path instead (Module 19). Until a font has loaded,
Flet draws the default font, so you may see the text jump once.

Trap (verified in Flet 1.1.4): a style you override in `text_theme`
loses its colour, and turns BLACK in dark mode. Give it one:
    ft.TextStyle(font_family="Pacifico", color=ft.Colors.ON_SURFACE)

Run it:
    flet run examples/03_typography.py
"""

import flet as ft

GOOGLE_FONTS = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FONTS = {
    "Atkinson": GOOGLE_FONTS + "atkinsonhyperlegible/AtkinsonHyperlegible-Regular.ttf",
    "Crimson": GOOGLE_FONTS + "crimsontext/CrimsonText-Regular.ttf",
    "Pacifico": GOOGLE_FONTS + "pacifico/Pacifico-Regular.ttf",
}
# (button label, font family). None = the default font (Roboto on most platforms).
BODY_FONTS = [("Default", None), ("Atkinson", "Atkinson"), ("Crimson", "Crimson")]

S = ft.TextThemeStyle
SCALE = [  # (group, [(style, size), ...])
    ("Display", [(S.DISPLAY_LARGE, 57), (S.DISPLAY_MEDIUM, 45), (S.DISPLAY_SMALL, 36)]),
    ("Headline", [(S.HEADLINE_LARGE, 32), (S.HEADLINE_MEDIUM, 28), (S.HEADLINE_SMALL, 24)]),
    ("Title", [(S.TITLE_LARGE, 22), (S.TITLE_MEDIUM, 16), (S.TITLE_SMALL, 14)]),
    ("Body", [(S.BODY_LARGE, 16), (S.BODY_MEDIUM, 14), (S.BODY_SMALL, 12)]),
    ("Label", [(S.LABEL_LARGE, 14), (S.LABEL_MEDIUM, 12), (S.LABEL_SMALL, 11)]),
]


def make_theme(font: str | None, fancy: bool) -> ft.Theme:
    text_theme = None
    if fancy:
        heading = ft.TextStyle(font_family="Pacifico", color=ft.Colors.ON_SURFACE)  # colour: see the trap above
        text_theme = ft.TextTheme(
            headline_large=heading,
            headline_medium=heading,
            headline_small=heading,
            title_large=heading,
        )
    return ft.Theme(color_scheme_seed=ft.Colors.DEEP_PURPLE, font_family=font, text_theme=text_theme)


@ft.component
def SampleCard():
    """A tiny article. Not one size or weight is written here: only style names."""
    return ft.Container(
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        border_radius=12,
        padding=16,
        content=ft.Column(
            spacing=6,
            controls=[
                ft.Text("NEWS · 4 MIN READ", theme_style=S.LABEL_SMALL, color=ft.Colors.PRIMARY),
                ft.Text("Owls rate the new library", theme_style=S.TITLE_LARGE),
                ft.Text(
                    "The night shift says the reading room is \"quiet, but the mice "
                    "are a problem\". Hours change next week.",
                    theme_style=S.BODY_MEDIUM,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                ),
                ft.Row([ft.FilledButton("Read more"), ft.TextButton("Save")]),
            ],
        ),
    )


@ft.component
def TypeScale():
    rows = []
    for group, styles in SCALE:
        for style, size in styles:
            rows.append(
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(f"{group} {style.name.split('_')[1][0]}", theme_style=style),  # "Display L"
                        ft.Text(f"{style.name.lower()} · {size}", size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                    ],
                )
            )
        rows.append(ft.Divider(height=1, color=ft.Colors.OUTLINE_VARIANT))
    return ft.Column(rows, spacing=2)


@ft.component
def App():
    font, set_font = ft.use_state(None)
    fancy, set_fancy = ft.use_state(False)
    dark, set_dark = ft.use_state(False)

    page = ft.context.page
    page.theme = make_theme(font, fancy)
    page.dark_theme = make_theme(font, fancy)
    page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT

    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=12,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Typography", theme_style=S.HEADLINE_MEDIUM),
            ft.SegmentedButton(
                selected=[str(font)],
                show_selected_icon=False,
                on_change=lambda e: set_font(None if e.control.selected[0] == "None" else e.control.selected[0]),
                segments=[ft.Segment(value=str(f), label=ft.Text(name)) for name, f in BODY_FONTS],
            ),
            ft.Row(
                controls=[
                    ft.Switch(label="Fancy headings", value=fancy, on_change=lambda e: set_fancy(e.control.value)),
                    ft.Switch(label="Dark", value=dark, on_change=lambda e: set_dark(e.control.value)),
                ]
            ),
            SampleCard(),
            ft.TextField(label="A text field uses the theme's font too"),
            ft.Text("The type scale", theme_style=S.TITLE_MEDIUM, color=ft.Colors.PRIMARY),
            TypeScale(),
        ],
    )


def main(page: ft.Page):
    page.title = "Typography"
    page.padding = 20
    page.fonts = FONTS
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
