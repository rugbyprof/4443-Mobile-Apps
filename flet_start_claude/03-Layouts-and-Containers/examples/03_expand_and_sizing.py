"""
Example 03 - Sharing Space: width, expand and wrap
==================================================
Inside a Row (or Column) each child is either

    * FIXED     - it has a width (height) or a natural size, or
    * FLEXIBLE  - expand=True (or a number), so it takes a share of what's LEFT.

The Row first gives the fixed children their size, then splits the leftover
space between the expanding children by their expand numbers:

    expand=1, expand=2, expand=1  ->  1/4, 2/4, 1/4 of the leftover

Phones come in many widths, so prefer expand over hard-coded widths for
anything that should fill the screen.

Run it (and resize the window, or rotate your phone):
    flet run examples/03_expand_and_sizing.py
"""

import flet as ft


def block(label: str, color: str, **kwargs) -> ft.Container:
    """A labelled coloured strip. kwargs pass width= or expand= through."""
    return ft.Container(
        height=48,
        bgcolor=color,
        border_radius=8,
        alignment=ft.Alignment.CENTER,
        content=ft.Text(label, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD, size=12),
        **kwargs,
    )


def tag(text: str) -> ft.Container:
    """A small rounded label (a Chip with no handler would look disabled)."""
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=12, vertical=6),
        border_radius=16,
        bgcolor=ft.Colors.TEAL_50,
        border=ft.Border.all(1, ft.Colors.TEAL_200),
        content=ft.Text(text, color=ft.Colors.TEAL_900),
    )


def heading(text: str) -> ft.Text:
    return ft.Text(text, theme_style=ft.TextThemeStyle.TITLE_MEDIUM)


def note(text: str) -> ft.Text:
    return ft.Text(text, size=12, color=ft.Colors.GREY_700)


def main(page: ft.Page):
    page.title = "Expand and Sizing"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    page.spacing = 12
    if not page.web:
        page.window.width = 420
        page.window.height = 900

    # ---- 1. Fixed vs flexible: a switch turns expand on and off --------------
    middle = block("middle", ft.Colors.TEAL, width=80)
    expand_switch = ft.Switch(label="middle: expand=True", value=False)

    def toggle_expand(e):
        middle.expand = expand_switch.value
        middle.content.value = "expand=True" if expand_switch.value else "width=80"
        page.update()

    expand_switch.on_change = toggle_expand
    middle.content.value = "width=80"

    # ---- 2. Ratios: change the middle block's expand number -----------------
    ratio_middle = block("expand=2", ft.Colors.DEEP_ORANGE, expand=2)
    ratio_slider = ft.Slider(min=1, max=5, divisions=4, value=2, label="{value}", expand=True)

    def change_ratio(e):
        n = int(ratio_slider.value)
        ratio_middle.expand = n
        ratio_middle.content.value = f"expand={n}"
        page.update()

    ratio_slider.on_change = change_ratio

    # ---- 5. Long text: the classic overflow --------------------------------
    long_text = "Flexible children are how layouts adapt to phones of every width."

    page.appbar = ft.AppBar(title=ft.Text("Sharing Space"))
    page.add(
        heading("1. Fixed vs flexible"),
        ft.Row([block("80", ft.Colors.INDIGO, width=80), middle, block("80", ft.Colors.INDIGO, width=80)]),
        expand_switch,
        note("Turn the switch on: the middle block grows to fill whatever the fixed blocks leave."),
        ft.Divider(),
        heading("2. Ratios"),
        ft.Row([block("expand=1", ft.Colors.PINK, expand=1), ratio_middle, block("expand=1", ft.Colors.PINK, expand=1)]),
        ft.Row([ft.Text("middle expand"), ratio_slider]),
        ft.Divider(),
        heading("3. Patterns you'll use all the time"),
        note("A field that fills the row, next to a fixed-size button:"),
        ft.Row([ft.TextField(label="Search", expand=True, prefix_icon=ft.Icons.SEARCH), ft.IconButton(ft.Icons.TUNE)]),
        note("Buttons that share the width equally:"),
        ft.Row(
            [
                ft.OutlinedButton("Cancel", expand=True),
                ft.FilledButton("Save", expand=True),
            ]
        ),
        note("Push things apart with SPACE_BETWEEN (no expand needed):"),
        ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[ft.Text("Total", weight=ft.FontWeight.BOLD), ft.Text("$12.50", weight=ft.FontWeight.BOLD)],
        ),
        ft.Divider(),
        heading("4. Too many children: wrap or scroll"),
        note("wrap=True moves extra children onto the next line:"),
        ft.Row(wrap=True, spacing=8, run_spacing=8, controls=[tag(f"Tag {i}") for i in range(1, 9)]),
        note("scroll=AUTO keeps one line that you can swipe sideways:"),
        ft.Row(scroll=ft.ScrollMode.AUTO, controls=[tag(f"Tag {i}") for i in range(1, 9)]),
        ft.Divider(),
        heading("5. Long text in a Row"),
        note("Without expand, the text gets as much width as it wants and runs past the edge (see the clipped end):"),
        ft.Container(
            border=ft.Border.all(1, ft.Colors.RED_200),
            padding=8,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            content=ft.Row([ft.Icon(ft.Icons.INFO, color=ft.Colors.RED), ft.Text(long_text)]),
        ),
        note("With expand=True, the text gets only the space that's left, so it wraps:"),
        ft.Container(
            border=ft.Border.all(1, ft.Colors.GREEN_300),
            padding=8,
            content=ft.Row([ft.Icon(ft.Icons.INFO, color=ft.Colors.GREEN), ft.Text(long_text, expand=True)]),
        ),
    )


if __name__ == "__main__":
    ft.run(main)
