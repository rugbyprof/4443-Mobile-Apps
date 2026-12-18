"""
Example 03 - Input Events: change, submit, focus, blur, change_end
==================================================================
Input controls fire more than on_change. Picking the right event matters:

    TextField   on_change   every keystroke        -> live preview, search-as-you-type
                on_submit   Enter / keyboard tick  -> "go": send, search, add
                on_focus    the field is tapped    -> show help
                on_blur     the field loses focus  -> check what was typed
    Slider      on_change_start / on_change / on_change_end
                on_change fires MANY times while dragging, on_change_end once
                -> do slow work (saving, network) in on_change_end
    Dropdown    on_select
    Checkbox, Switch   on_change

The table counts every event and shows the last e.data and its Python type.
Notice how different the types are.

Run it:
    flet run examples/03_input_events.py
"""

import flet as ft

WATCHED = [
    "TextField on_change", "TextField on_submit", "TextField on_focus", "TextField on_blur",
    "Slider on_change_start", "Slider on_change", "Slider on_change_end",
    "Dropdown on_select", "Checkbox on_change",
]


def main(page: ft.Page):
    page.title = "Input Events"
    page.padding = 16
    page.spacing = 12
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    page.scroll = ft.ScrollMode.AUTO
    if not page.web:
        page.window.width = 420
        page.window.height = 900

    # ---- The table: one row of Texts per watched event ------------------------
    counts = {name: 0 for name in WATCHED}
    count_texts = {name: ft.Text("0", width=36, text_align=ft.TextAlign.END) for name in WATCHED}
    data_texts = {name: ft.Text("", expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, size=12) for name in WATCHED}

    def record(name: str):
        """Build a handler that counts events under `name` (a handler factory, Example 02)."""

        def handler(e):
            counts[name] += 1
            count_texts[name].value = str(counts[name])
            value = e.data
            if isinstance(value, float):
                value = round(value, 2)
            data_texts[name].value = f"{value!r}  ({type(e.data).__name__})"
            page.update()

        return handler

    table = ft.Column(
        spacing=2,
        controls=[
            ft.Row(
                [
                    ft.Text(name, width=160, size=12, weight=ft.FontWeight.W_500),
                    count_texts[name],
                    ft.Container(width=8),
                    data_texts[name],
                ]
            )
            for name in WATCHED
        ],
    )

    # ---- The inputs ---------------------------------------------------------
    hint = ft.Text("", color=ft.Colors.GREY_700, size=12)
    submitted = ft.Text("", weight=ft.FontWeight.BOLD)

    name_field = ft.TextField(label="Type, press Enter, tap elsewhere")
    on_change_counter = record("TextField on_change")
    on_submit_counter = record("TextField on_submit")
    on_focus_counter = record("TextField on_focus")
    on_blur_counter = record("TextField on_blur")

    def text_submitted(e):
        on_submit_counter(e)
        submitted.value = f"Submitted: {name_field.value!r}"
        page.update()

    def text_focused(e):
        on_focus_counter(e)
        hint.value = "Focused: a good moment to show help text."
        page.update()

    def text_blurred(e):
        on_blur_counter(e)
        hint.value = "Blurred: a good moment to check what was typed (Module 06)."
        page.update()

    name_field.on_change = on_change_counter
    name_field.on_submit = text_submitted
    name_field.on_focus = text_focused
    name_field.on_blur = text_blurred

    slider = ft.Slider(
        min=0,
        max=100,
        on_change_start=record("Slider on_change_start"),
        on_change=record("Slider on_change"),
        on_change_end=record("Slider on_change_end"),
    )
    dropdown = ft.Dropdown(
        label="Dropdown",
        options=[ft.DropdownOption(x) for x in ("Red", "Green", "Blue")],
        on_select=record("Dropdown on_select"),
    )
    checkbox = ft.Checkbox(label="Checkbox", on_change=record("Checkbox on_change"))

    def reset_counts(e):
        for name in WATCHED:
            counts[name] = 0
            count_texts[name].value = "0"
            data_texts[name].value = ""
        page.update()

    page.appbar = ft.AppBar(title=ft.Text("Input Events"))
    page.add(
        name_field,
        hint,
        submitted,
        ft.Text("Drag the slider, then look at the counts:"),
        slider,
        ft.Row([dropdown, checkbox]),
        ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Text("Events: count, last e.data (type)", theme_style=ft.TextThemeStyle.TITLE_SMALL),
                ft.TextButton("Reset", icon=ft.Icons.RESTART_ALT, on_click=reset_counts),
            ],
        ),
        ft.Container(
            padding=8,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=8,
            content=table,
        ),
    )


if __name__ == "__main__":
    ft.run(main)
