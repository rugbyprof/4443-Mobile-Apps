"""
Example 06 - Design Tokens and Styled Components
================================================
Look at StudyScreen below: it has NO numbers for spacing, NO corner
radii, NO colours. It's built from five small styled components:

    Surface      a card: background, corners, border or shadow, padding
    SectionTitle a heading in the theme's style
    StatTile     icon + big number + label
    Pill         a small tag in one of three tones
    TaskRow      a checkbox row built from the pieces above

and THOSE read their numbers from a set of design tokens (tokens.py):

    t = ft.use_context(TokensContext)
    ft.Container(padding=t.space_m, border_radius=t.radius_card, ...)

Switch Calm / Compact / Playful. The whole screen changes spacing,
corners, depth, colour and font, and not one line of StudyScreen changed.
That's what tokens buy you: a screen says WHAT it is, the tokens say how
it looks.

The token set reaches every component through CONTEXT (Module 05,
Example 08), so nothing has to pass `t` down by hand.

Run it:
    flet run examples/06_design_tokens.py
"""

import flet as ft
from tokens import ALL, CALM

GOOGLE_FONTS = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
TokensContext = ft.create_context(CALM)

# Pill tones -> (background role, text role). Roles, so dark mode just works.
TONES = {
    "neutral": (ft.Colors.SURFACE_CONTAINER_HIGHEST, ft.Colors.ON_SURFACE_VARIANT),
    "accent": (ft.Colors.SECONDARY_CONTAINER, ft.Colors.ON_SECONDARY_CONTAINER),
    "warn": (ft.Colors.ERROR_CONTAINER, ft.Colors.ON_ERROR_CONTAINER),
}


# ===========================================================================
# Styled components: the ONLY place that knows about tokens
# ===========================================================================
@ft.component
def Surface(content: ft.Control, expand: bool = False):
    t = ft.use_context(TokensContext)
    return ft.Container(
        content=content,
        expand=expand,
        padding=t.space_m,
        border_radius=t.radius_card,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT) if t.card_border else None,
        shadow=ft.BoxShadow(
            blur_radius=t.card_shadow,
            offset=ft.Offset(0, t.card_shadow // 3),
            color=ft.Colors.with_opacity(0.25, ft.Colors.SHADOW),
        ) if t.card_shadow else None,
    )


@ft.component
def SectionTitle(text: str):
    t = ft.use_context(TokensContext)
    return ft.Container(
        padding=ft.Padding.only(top=t.space_s),
        content=ft.Text(text, theme_style=ft.TextThemeStyle.TITLE_MEDIUM, color=ft.Colors.PRIMARY),
    )


@ft.component
def Pill(text: str, tone: str = "neutral"):
    t = ft.use_context(TokensContext)
    bg, fg = TONES[tone]
    return ft.Container(
        content=ft.Text(text, theme_style=ft.TextThemeStyle.LABEL_SMALL, color=fg),
        bgcolor=bg,
        border_radius=t.radius_small,
        padding=ft.Padding.symmetric(horizontal=t.space_s, vertical=t.space_xs),
    )


@ft.component
def StatTile(icon: ft.IconData, value: str, label: str):
    t = ft.use_context(TokensContext)
    return Surface(
        expand=True,
        content=ft.Column(
            spacing=t.space_xs,
            controls=[
                ft.Icon(icon, color=ft.Colors.PRIMARY),
                ft.Text(value, theme_style=ft.TextThemeStyle.HEADLINE_MEDIUM, color=ft.Colors.ON_SURFACE),
                ft.Text(label, theme_style=ft.TextThemeStyle.LABEL_MEDIUM, color=ft.Colors.ON_SURFACE_VARIANT),
            ],
        ),
    )


@ft.component
def TaskRow(title: str, course: str, due: str, urgent: bool = False):
    t = ft.use_context(TokensContext)
    done, set_done = ft.use_state(False)
    return Surface(
        content=ft.Row(
            spacing=t.space_s,
            controls=[
                ft.Checkbox(value=done, on_change=lambda e: set_done(e.control.value)),
                ft.Column(
                    expand=True,
                    spacing=t.space_xs,
                    controls=[
                        ft.Text(
                            title,
                            theme_style=ft.TextThemeStyle.BODY_LARGE,
                            color=ft.Colors.ON_SURFACE_VARIANT if done else ft.Colors.ON_SURFACE,
                            style=ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH) if done else None,
                        ),
                        ft.Row(spacing=t.space_xs, controls=[Pill(course, "accent"), Pill(due, "warn" if urgent else "neutral")]),
                    ],
                ),
            ],
        ),
    )


# ===========================================================================
# The screen: only WHAT, never HOW (no numbers, no colours)
# ===========================================================================
@ft.component
def StudyScreen():
    t = ft.use_context(TokensContext)
    return ft.Column(
        spacing=t.space_s,
        controls=[
            ft.Text("Good morning, Sam", theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            ft.Text("3 things due this week", theme_style=ft.TextThemeStyle.BODY_MEDIUM, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Row(
                spacing=t.space_s,
                controls=[
                    StatTile(ft.Icons.LOCAL_FIRE_DEPARTMENT, "12", "day streak"),
                    StatTile(ft.Icons.TIMER, "4.5h", "this week"),
                ],
            ),
            SectionTitle("Today"),
            TaskRow("Lab report draft", "CHEM 1410", "Today", urgent=True),
            TaskRow("Read chapter 7", "HIST 2200", "Thu"),
            TaskRow("Problem set 5", "MATH 2530", "Fri"),
            SectionTitle("Next exam"),
            Surface(
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Column(
                            spacing=t.space_xs,
                            controls=[
                                ft.Text("Calculus II midterm", theme_style=ft.TextThemeStyle.TITLE_MEDIUM, color=ft.Colors.ON_SURFACE),
                                Pill("in 6 days", "warn"),
                            ],
                        ),
                        ft.FilledButton("Plan"),
                    ],
                )
            ),
        ],
    )


@ft.component
def App():
    tokens, set_tokens = ft.use_state(CALM)
    dark, set_dark = ft.use_state(False)

    page = ft.context.page
    page.theme = ft.Theme(color_scheme_seed=tokens.seed, font_family=tokens.font)
    page.dark_theme = ft.Theme(color_scheme_seed=tokens.seed, font_family=tokens.font)
    page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT

    by_name = {t.name: t for t in ALL}
    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=12,
        controls=[
            ft.Row(
                controls=[
                    ft.SegmentedButton(
                        expand=True,
                        selected=[tokens.name],
                        show_selected_icon=False,
                        on_change=lambda e: set_tokens(by_name[e.control.selected[0]]),
                        segments=[ft.Segment(value=t.name, label=ft.Text(t.name)) for t in ALL],
                    ),
                    ft.IconButton(
                        icon=ft.Icons.LIGHT_MODE if dark else ft.Icons.DARK_MODE,
                        on_click=lambda e: set_dark(not dark),
                    ),
                ]
            ),
            # Everything inside reads `tokens` from the context.
            TokensContext(tokens, lambda: StudyScreen()),
        ],
    )


def main(page: ft.Page):
    page.title = "Design tokens"
    page.padding = 20
    page.fonts = {"Atkinson": GOOGLE_FONTS + "atkinsonhyperlegible/AtkinsonHyperlegible-Regular.ttf"}
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
