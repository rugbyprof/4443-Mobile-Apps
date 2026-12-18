"""
Example 06 - Choosing From Options
==================================
  * RadioGroup + Radio  - pick ONE, all options visible (2-5 options)
  * SegmentedButton     - pick ONE (or several), compact, 2-5 short options
  * Dropdown            - pick ONE from MANY options (saves space)

What each holds:
  RadioGroup.value      -> str  (the chosen Radio's value)
  SegmentedButton.selected -> list[str]
  Dropdown.value        -> str  (the chosen option's key)

Run it:
    flet run examples/06_choices.py
"""

import flet as ft

MAJORS = [
    "Computer Science",
    "Cybersecurity",
    "Data Science",
    "Information Systems",
    "Mathematics",
    "Mechanical Engineering",
    "Physics",
]

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]


def main(page: ft.Page):
    page.title = "Choices"
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

    readout = ft.Text(font_family="monospace")

    # ---- RadioGroup: the group holds the value; Radios are just options ----
    size = ft.RadioGroup(
        value="M",
        content=ft.Row([ft.Radio(value=v, label=v) for v in ("S", "M", "L", "XL")]),
    )

    # ---- SegmentedButton: single select --------------------------------------
    view = ft.SegmentedButton(
        selected=["week"],
        segments=[
            ft.Segment(value="day", label=ft.Text("Day"), icon=ft.Icon(ft.Icons.TODAY)),
            ft.Segment(value="week", label=ft.Text("Week"), icon=ft.Icon(ft.Icons.VIEW_WEEK)),
            ft.Segment(value="month", label=ft.Text("Month"), icon=ft.Icon(ft.Icons.CALENDAR_MONTH)),
        ],
    )

    # ---- SegmentedButton: multiple select -----------------------------------
    days = ft.SegmentedButton(
        allow_multiple_selection=True,
        allow_empty_selection=True,
        show_selected_icon=False,  # no room for a tick on short labels
        selected=["Mon", "Wed"],
        segments=[ft.Segment(value=d, label=ft.Text(d)) for d in DAYS],
    )

    # ---- Dropdown: options built from data -----------------------------------
    major = ft.Dropdown(
        label="Major",
        enable_filter=True,  # type to narrow the list
        editable=True,  # needed for typing
        options=[ft.DropdownOption(key=m.lower().replace(" ", "_"), text=m) for m in MAJORS],
        value="computer_science",
    )

    def refresh(e=None):
        readout.value = (
            f"size.value     = {size.value!r}\n"
            f"view.selected  = {view.selected}\n"
            f"days.selected  = {days.selected}\n"
            f"major.value    = {major.value!r}"
        )
        page.update()

    size.on_change = refresh
    view.on_change = refresh
    days.on_change = refresh
    major.on_select = refresh  # note: Dropdown uses on_select, not on_change

    refresh()

    page.add(
        ft.Text("T-shirt size (RadioGroup)", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        size,
        ft.Divider(),
        ft.Text("Calendar view (SegmentedButton)", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        view,
        ft.Text("Lab days (multi-select)", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        days,
        ft.Divider(),
        ft.Text("Major (Dropdown)", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        major,
        ft.Divider(),
        ft.Text("Current values", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        readout,
    )


if __name__ == "__main__":
    ft.run(main)
