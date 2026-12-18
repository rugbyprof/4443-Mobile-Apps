"""
Example 02 - ResponsiveRow: a 12-Column Grid
============================================
ResponsiveRow splits its width into 12 columns. Each child says how many
columns it takes, per BREAKPOINT:

    ft.ResponsiveRow([
        ft.Container(..., col={"xs": 12, "sm": 6, "md": 4}),
        ...
    ])

    xs (0+)  sm (576+)  md (768+)  lg (992+)  xl (1200+)  xxl (1400+)

`col={"xs": 12, "sm": 6, "md": 4}` reads: full width on the smallest
screens, half from 576, a third from 768. A breakpoint you leave out
keeps the value from the one below it, so this child is a third on lg,
xl and xxl too. Children that don't fit wrap onto the next line, like
text.

Pick a layout, then resize the window. Each box shows its `col` and the
span it has NOW.

THE TRAP (verified in Flet 1.1.4): the breakpoint comes from the
SCREEN's width, not the row's. The last section puts the same cards in
a 260-wide box: on a wide window they still go 3 or 6 to a line and get
squashed. For a component that must fit wherever it's put, measure the
component instead (Example 05).

These grid breakpoints are NOT the size classes from Example 01
(600 / 840 / 1200). They're two different systems; ResponsiveRow
accepts your own with `breakpoints={"sm": 600, "md": 840, ...}`.

Run it:
    flet run examples/02_responsive_row.py
"""

import flet as ft
from screen import Screen, watch_screen

BREAKPOINTS = [("xs", 0), ("sm", 576), ("md", 768), ("lg", 992), ("xl", 1200), ("xxl", 1400)]


def grid_breakpoint(width: float) -> str:
    """Which ResponsiveRow breakpoint is active at this screen width."""
    return [name for name, lowest in BREAKPOINTS if width >= lowest][-1]


def span(col: dict, breakpoint: str) -> int:
    """How many columns a child takes: its value at this breakpoint, or the
    nearest one BELOW it (missing breakpoints carry the last value up)."""
    value = 12
    for name, _ in BREAKPOINTS:
        if name in col:
            value = col[name]
        if name == breakpoint:
            break
    return value


CARD_COL = {"xs": 12, "sm": 6, "md": 4, "xl": 2}
LAYOUTS = {
    "Cards": [(f"Card {i}", CARD_COL) for i in range(1, 7)],
    "Form": [
        ("First name", {"xs": 12, "md": 6}),
        ("Last name", {"xs": 12, "md": 6}),
        ("Email", {"xs": 12, "md": 8}),
        ("Phone", {"xs": 12, "md": 4}),
        ("Street address", {"xs": 12}),
        ("City", {"xs": 12, "sm": 6}),
        ("Postcode", {"xs": 6, "sm": 3}),
        ("Country", {"xs": 6, "sm": 3}),
    ],
    "Sidebar": [
        ("Sidebar", {"xs": 12, "md": 4, "lg": 3}),
        ("Main content", {"xs": 12, "md": 8, "lg": 9}),
    ],
}


def col_text(col: dict) -> str:
    return " ".join(f"{k}{v}" for k, v in col.items())


@ft.component
def Cell(label: str, col: dict, breakpoint: str, form: bool):
    now = span(col, breakpoint)
    if form:
        return ft.TextField(label=label, col=col, dense=True, helper=f"{col_text(col)} → {now}")
    return ft.Container(
        col=col,
        height=150 if label == "Main content" else 84,
        padding=8,
        border_radius=8,
        bgcolor=ft.Colors.PRIMARY_CONTAINER,
        content=ft.Column(
            spacing=2,
            controls=[
                ft.Text(label, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_PRIMARY_CONTAINER),
                ft.Text(col_text(col), size=11, color=ft.Colors.ON_PRIMARY_CONTAINER),
                ft.Text(f"now {now}/12", size=11, color=ft.Colors.ON_PRIMARY_CONTAINER),
            ],
        ),
    )


@ft.component
def App(screen: Screen):
    layout, set_layout = ft.use_state("Cards")
    bp = grid_breakpoint(screen.width)
    cells = LAYOUTS[layout]

    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=12,
        controls=[
            ft.Text(f"Width {screen.width:.0f}  ·  breakpoint {bp}", theme_style=ft.TextThemeStyle.TITLE_LARGE),
            ft.Row(
                spacing=4,
                controls=[
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                        border_radius=6,
                        bgcolor=ft.Colors.PRIMARY if name == bp else ft.Colors.SURFACE_CONTAINER_HIGHEST,
                        content=ft.Text(f"{name} {lowest}+", size=11, color=ft.Colors.ON_PRIMARY if name == bp else ft.Colors.ON_SURFACE_VARIANT),
                    )
                    for name, lowest in BREAKPOINTS
                ],
                wrap=True,
            ),
            ft.SegmentedButton(
                selected=[layout],
                on_change=lambda e: set_layout(e.control.selected[0]),
                segments=[ft.Segment(value=name, label=ft.Text(name)) for name in LAYOUTS],
            ),
            ft.ResponsiveRow(
                spacing=8,
                run_spacing=8,
                controls=[Cell(label, col, bp, layout == "Form") for label, col in cells],
            ),
            ft.Divider(),
            ft.Text("The trap: the same cards in a 260-wide box", theme_style=ft.TextThemeStyle.TITLE_MEDIUM, color=ft.Colors.ERROR),
            ft.Text(
                f"Still laid out for breakpoint {bp}: {12 // span(CARD_COL, bp)} per line.",
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            ft.Container(
                width=260,
                padding=8,
                border=ft.Border.all(2, ft.Colors.ERROR),
                border_radius=8,
                content=ft.ResponsiveRow(
                    spacing=4,
                    run_spacing=4,
                    controls=[
                        ft.Container(
                            col=CARD_COL,
                            height=40,
                            bgcolor=ft.Colors.ERROR_CONTAINER,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Text(f"Card {i}", size=12, color=ft.Colors.ON_ERROR_CONTAINER, no_wrap=True),
                        )
                        for i in range(1, 7)
                    ],
                ),
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "ResponsiveRow"
    page.padding = 20
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App, watch_screen(page))


if __name__ == "__main__":
    ft.run(main)
