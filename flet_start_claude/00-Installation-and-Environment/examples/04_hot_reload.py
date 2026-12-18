"""
Example 04 - Hot Reload
=======================
`flet run` watches your file. When you save, the app restarts with your
changes - no need to close and reopen the window.

Do this:
    1. flet run examples/04_hot_reload.py
    2. Leave the window open, side by side with your editor.
    3. Change one of the values marked  # <-- EDIT ME  and save.
    4. Watch the window update within a second or two.

Note: running with plain `python examples/04_hot_reload.py` does NOT hot
reload. Only `flet run` watches for changes.
"""

import flet as ft

MESSAGE = "Edit me and save!"  # <-- EDIT ME: any text
COLOR = ft.Colors.TEAL  # <-- EDIT ME: try ft.Colors.ORANGE, ft.Colors.PINK
ICON = ft.Icons.AUTORENEW  # <-- EDIT ME: try ft.Icons.ROCKET_LAUNCH, ft.Icons.FAVORITE
FONT_SIZE = 32  # <-- EDIT ME: try 20 or 48


def main(page: ft.Page):
    page.title = "Hot Reload"
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    page.add(
        ft.Icon(ICON, size=80, color=COLOR),
        ft.Text(MESSAGE, size=FONT_SIZE, color=COLOR, weight=ft.FontWeight.BOLD),
        ft.Text("Save the file to see your change.", italic=True),
    )

    # Uncomment the next line, save, and a new control appears:
    # page.add(ft.Text("I was added by hot reload!"))


if __name__ == "__main__":
    ft.run(main)
