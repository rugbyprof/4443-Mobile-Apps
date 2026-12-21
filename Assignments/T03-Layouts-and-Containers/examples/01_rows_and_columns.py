"""
Example 01 - Rows, Columns and Axes (a playground)
==================================================
A Row lays its children out left to right; a Column lays them out top to
bottom. Both have two axes:

    Row     main axis  -> horizontal     cross axis -> vertical
    Column  main axis  -> vertical       cross axis -> horizontal

    alignment             = where children sit along the MAIN axis
    vertical_alignment    = Row's cross axis
    horizontal_alignment  = Column's cross axis
    spacing               = gap between children (main axis)

Use the inputs to change the layout and watch the boxes move. The code
that would produce what you see is printed underneath.

Run it:
    flet run examples/01_rows_and_columns.py
"""

import flet as ft

MAIN = [a.name for a in ft.MainAxisAlignment]  # START, END, CENTER, SPACE_BETWEEN, ...
CROSS = ["START", "CENTER", "END", "STRETCH"]  # BASELINE only matters for text


def box(label: str, color: str, size: int) -> ft.Container:
    """A coloured square. Different sizes make cross-axis alignment visible."""
    return ft.Container(
        width=size,
        height=size,
        bgcolor=color,
        border_radius=8,
        alignment=ft.Alignment.CENTER,
        content=ft.Text(label, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
    )


def main(page: ft.Page):
    page.title = "Rows and Columns"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    if not page.web:
        page.window.width = 420
        page.window.height = 900

    # ---- Inputs -------------------------------------------------------------
    direction = ft.SegmentedButton(
        segments=[
            ft.Segment(value="Row", label=ft.Text("Row"), icon=ft.Icon(ft.Icons.EAST)),
            ft.Segment(value="Column", label=ft.Text("Column"), icon=ft.Icon(ft.Icons.SOUTH)),
        ],
        selected=["Row"],
    )
    main_align = ft.Dropdown(
        label="alignment (main)",
        expand=True,
        value="START",
        options=[ft.DropdownOption(a) for a in MAIN],
    )
    cross_align = ft.Dropdown(
        label="cross axis",
        expand=True,
        value="CENTER",
        options=[ft.DropdownOption(a) for a in CROSS],
    )
    spacing = ft.Slider(min=0, max=40, divisions=8, value=10, label="{value}")

    # ---- Output -------------------------------------------------------------
    # The stage is a fixed-size box, so there is SPARE SPACE to distribute.
    # Alignment only does something when there is spare space.
    # A Container with a fixed height passes that size to its content, so the
    # Row or Column inside fills the whole stage in both directions.
    stage = ft.Container(
        height=260,
        padding=8,
        border=ft.Border.all(2, ft.Colors.BLUE_GREY_200),
        border_radius=12,
        bgcolor=ft.Colors.BLUE_GREY_50,
    )
    code = ft.Text(font_family="monospace", size=13, selectable=True)

    # ---- Handler: rebuild the stage from the inputs --------------------------
    def refresh(e=None):
        boxes = [box("A", ft.Colors.INDIGO, 50), box("B", ft.Colors.TEAL, 70), box("C", ft.Colors.DEEP_ORANGE, 40)]
        is_row = direction.selected[0] == "Row"
        main_value = ft.MainAxisAlignment[main_align.value]
        cross_value = ft.CrossAxisAlignment[cross_align.value]
        gap = int(spacing.value)

        if is_row:
            stage.content = ft.Row(
                controls=boxes, alignment=main_value, vertical_alignment=cross_value, spacing=gap
            )
            cross_name = "vertical_alignment"
        else:
            stage.content = ft.Column(
                controls=boxes, alignment=main_value, horizontal_alignment=cross_value, spacing=gap
            )
            cross_name = "horizontal_alignment"

        code.value = (
            f"ft.{'Row' if is_row else 'Column'}(\n"
            f"    alignment=ft.MainAxisAlignment.{main_align.value},\n"
            f"    {cross_name}=ft.CrossAxisAlignment.{cross_align.value},\n"
            f"    spacing={gap},\n"
            f"    controls=[A, B, C],\n"
            f")"
        )
        page.update()

    direction.on_change = refresh
    main_align.on_select = refresh
    cross_align.on_select = refresh
    spacing.on_change = refresh

    # ---- Assemble -----------------------------------------------------------
    page.appbar = ft.AppBar(title=ft.Text("Rows and Columns"))
    page.add(
        direction,
        stage,
        code,
        ft.Row([main_align, cross_align]),
        ft.Text("spacing"),
        spacing,
        ft.Text(
            "Try: SPACE_BETWEEN in a Row, then switch to Column. "
            "Pick STRETCH: the squares ignore their own size and fill the cross axis.",
            color=ft.Colors.GREY_700,
        ),
    )
    refresh()


if __name__ == "__main__":
    ft.run(main)
