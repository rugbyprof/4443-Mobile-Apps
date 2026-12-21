"""
Example 05 - Styling Controls: One at a Time, or All at Once
============================================================
PART 1 - style ONE control with `style=ft.ButtonStyle(...)`.
Most ButtonStyle settings take either one value or a dict BY STATE:

    ft.ButtonStyle(
        bgcolor={
            ft.ControlState.HOVERED: ft.Colors.TERTIARY,
            ft.ControlState.PRESSED: ft.Colors.ERROR,
            ft.ControlState.DEFAULT: ft.Colors.PRIMARY,   # everything else
        },
        shape=ft.RoundedRectangleBorder(radius=8),
    )

Hover over the first button and hold the mouse down on it (on a phone,
press and hold). The shape row shows the shapes a button can have.

PART 2 - style EVERY control of a kind, in the THEME:

    ft.Theme(
        filled_button_theme=ft.FilledButtonTheme(style=ft.ButtonStyle(...)),
        input_decoration_theme=ft.InputDecorationTheme(filled=True, ...),
        card_theme=ft.CardTheme(shape=..., elevation=...),
        ...
    )

Switch between Default, Rounded and Sharp. The form below has NO
style settings of its own (read FormPreview): every change comes from the
theme. That's the point: a 30-screen app styles its buttons in ONE place.

Rule of thumb: theme first; `style=` only for the one control that
really is different (a "Delete" button, say).

Run it:
    flet run examples/05_control_styles.py
"""

import flet as ft

S = ft.ControlState

# ---------------------------------------------------------------- Part 2
def rounded_theme() -> dict:
    pill = ft.StadiumBorder()
    return dict(
        filled_button_theme=ft.FilledButtonTheme(style=ft.ButtonStyle(shape=pill, padding=ft.Padding.symmetric(horizontal=28, vertical=16))),
        outlined_button_theme=ft.OutlinedButtonTheme(style=ft.ButtonStyle(shape=pill, padding=ft.Padding.symmetric(horizontal=28, vertical=16))),
        input_decoration_theme=ft.InputDecorationTheme(
            filled=True,
            fill_color=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            border=ft.OutlineInputBorder(border_radius=24, side=ft.BorderSide(0, ft.Colors.TRANSPARENT)),
        ),
        card_theme=ft.CardTheme(shape=ft.RoundedRectangleBorder(radius=28), elevation=0, color=ft.Colors.SECONDARY_CONTAINER),
        chip_theme=ft.ChipTheme(shape=pill),
        checkbox_theme=ft.CheckboxTheme(shape=ft.CircleBorder()),
    )


def sharp_theme() -> dict:
    square = ft.RoundedRectangleBorder(radius=2)
    return dict(
        filled_button_theme=ft.FilledButtonTheme(style=ft.ButtonStyle(shape=square, text_style=ft.TextStyle(weight=ft.FontWeight.BOLD))),
        outlined_button_theme=ft.OutlinedButtonTheme(style=ft.ButtonStyle(shape=square, side=ft.BorderSide(2, ft.Colors.PRIMARY))),
        input_decoration_theme=ft.InputDecorationTheme(border=ft.UnderlineInputBorder(), filled=False),
        card_theme=ft.CardTheme(shape=square, elevation=4),
        chip_theme=ft.ChipTheme(shape=square),
        checkbox_theme=ft.CheckboxTheme(shape=ft.RoundedRectangleBorder(radius=0)),
    )


PRESETS = {"Default": dict, "Rounded": rounded_theme, "Sharp": sharp_theme}


@ft.component
def FormPreview():
    """No style=, no colours, no shapes. Everything you see comes from the theme."""
    picked, set_picked = ft.use_state(("Python",))

    def toggle(topic):
        set_picked(tuple(t for t in picked if t != topic) if topic in picked else picked + (topic,))

    # A Chip with no handler is drawn as disabled, so these can be picked.
    chips = [
        ft.Chip(label=ft.Text(t), selected=t in picked, on_select=lambda e, t=t: toggle(t))
        for t in ("Python", "Flet", "Design")
    ]
    return ft.Column(
        spacing=10,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.TextField(label="Name"),
            ft.TextField(label="Email"),
            ft.Row(chips),
            ft.Checkbox(label="Send me the newsletter", value=True),
            ft.Card(
                content=ft.ListTile(
                    leading=ft.Icon(ft.Icons.EVENT),
                    title=ft.Text("Workshop: themes"),
                    subtitle=ft.Text("Thursday 14:00 · Room 2"),
                )
            ),
            ft.Row(alignment=ft.MainAxisAlignment.END, controls=[ft.OutlinedButton("Cancel"), ft.FilledButton("Save")]),
        ],
    )


# ---------------------------------------------------------------- Part 1
def shape_button(label: str, shape: ft.OutlinedBorder) -> ft.Control:
    return ft.FilledButton(label, style=ft.ButtonStyle(shape=shape))


@ft.component
def OneControl():
    return ft.Column(
        spacing=10,
        controls=[
            ft.FilledButton(
                "Hover, then press me",
                icon=ft.Icons.TOUCH_APP,
                style=ft.ButtonStyle(
                    bgcolor={S.PRESSED: ft.Colors.ERROR, S.HOVERED: ft.Colors.TERTIARY, S.DEFAULT: ft.Colors.PRIMARY},
                    color={S.PRESSED: ft.Colors.ON_ERROR, S.HOVERED: ft.Colors.ON_TERTIARY, S.DEFAULT: ft.Colors.ON_PRIMARY},
                    elevation={S.PRESSED: 0, S.DEFAULT: 3},
                    shape=ft.RoundedRectangleBorder(radius=8),
                    padding=ft.Padding.symmetric(horizontal=20, vertical=14),
                ),
            ),
            ft.Row(
                wrap=True,
                spacing=8,
                run_spacing=8,
                controls=[
                    shape_button("Stadium", ft.StadiumBorder()),
                    shape_button("Rounded 8", ft.RoundedRectangleBorder(radius=8)),
                    shape_button("Square", ft.RoundedRectangleBorder(radius=0)),
                    shape_button("Bevelled", ft.BeveledRectangleBorder(radius=10)),
                    shape_button("Continuous", ft.ContinuousRectangleBorder(radius=24)),
                ],
            ),
            ft.Row([
                ft.FilledButton(
                    "Delete",
                    icon=ft.Icons.DELETE,
                    style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR),
                ),
                ft.FilledButton("Disabled", disabled=True),
            ]),
        ],
    )


def heading(text: str) -> ft.Control:
    return ft.Text(text, theme_style=ft.TextThemeStyle.TITLE_MEDIUM, color=ft.Colors.PRIMARY)


@ft.component
def App():
    preset, set_preset = ft.use_state("Default")
    dark, set_dark = ft.use_state(False)

    page = ft.context.page
    extra = PRESETS[preset]()
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE, **extra)
    page.dark_theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE, **extra)
    page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT

    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=12,
        controls=[
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text("Control styles", theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
                    ft.IconButton(
                        icon=ft.Icons.LIGHT_MODE if dark else ft.Icons.DARK_MODE,
                        tooltip="Light mode" if dark else "Dark mode",
                        on_click=lambda e: set_dark(not dark),
                    ),
                ],
            ),
            heading("1 · One control: style="),
            OneControl(),
            ft.Divider(),
            heading("2 · Every control: the theme"),
            ft.SegmentedButton(
                selected=[preset],
                on_change=lambda e: set_preset(e.control.selected[0]),
                segments=[ft.Segment(value=name, label=ft.Text(name)) for name in PRESETS],
            ),
            FormPreview(),
        ],
    )


def main(page: ft.Page):
    page.title = "Control styles"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
