"""
Example 03 - Buttons
====================
Buttons ask the app to DO something. Flet (Material Design) offers a ladder
of buttons from loud to quiet. Use the loudest one for the single most
important action on a screen, quieter ones for everything else.

Run it:
    flet run examples/03_buttons.py
"""

import flet as ft


def main(page: ft.Page):
    page.title = "Buttons"
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

    last_pressed = ft.Text("Press something", theme_style=ft.TextThemeStyle.TITLE_MEDIUM)

    # ONE handler shared by many buttons. Each button carries its own `data`,
    # and e.control tells us which button fired.
    def pressed(e):
        last_pressed.value = f"You pressed: {e.control.data}"
        page.update()

    # A toggle button: IconButton has a `selected` state and a second icon.
    def toggle_favourite(e):
        e.control.selected = not e.control.selected
        last_pressed.value = "Favourited!" if e.control.selected else "Unfavourited"
        page.update()

    page.add(
        last_pressed,
        ft.Divider(),

        # ---- The emphasis ladder: loudest -> quietest --------------------------
        ft.Text("Loudest to quietest", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.FilledButton("FilledButton - main action", data="FilledButton", on_click=pressed),
        ft.FilledTonalButton("FilledTonalButton", data="FilledTonalButton", on_click=pressed),
        ft.Button("Button (elevated)", data="Button", on_click=pressed),
        ft.OutlinedButton("OutlinedButton", data="OutlinedButton", on_click=pressed),
        ft.TextButton("TextButton - least important", data="TextButton", on_click=pressed),
        ft.Divider(),

        # ---- Icons, disabled, links --------------------------------------------
        ft.Text("With icons, disabled, and links", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.Row(
            wrap=True,
            controls=[
                ft.FilledButton("Save", icon=ft.Icons.SAVE, data="Save", on_click=pressed),
                ft.OutlinedButton("Share", icon=ft.Icons.SHARE, data="Share", on_click=pressed),
                ft.FilledButton("Disabled", icon=ft.Icons.BLOCK, disabled=True),
                # url= opens a web page; no handler needed
                ft.TextButton("Flet docs", icon=ft.Icons.OPEN_IN_NEW, url="https://flet.dev/docs"),
            ],
        ),
        ft.Divider(),

        # ---- IconButtons --------------------------------------------------------
        ft.Text("IconButtons", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.Row(
            controls=[
                ft.IconButton(ft.Icons.THUMB_UP, data="Thumbs up", tooltip="Like", on_click=pressed),
                ft.IconButton(ft.Icons.THUMB_DOWN, data="Thumbs down", tooltip="Dislike", on_click=pressed),
                ft.IconButton(
                    ft.Icons.DELETE,
                    icon_color=ft.Colors.RED,
                    data="Delete",
                    tooltip="Delete",
                    on_click=pressed,
                ),
                ft.IconButton(
                    icon=ft.Icons.FAVORITE_BORDER,
                    selected_icon=ft.Icons.FAVORITE,
                    selected_icon_color=ft.Colors.PINK,
                    selected=False,
                    tooltip="Toggle favourite",
                    on_click=toggle_favourite,
                ),
            ]
        ),
    )


if __name__ == "__main__":
    ft.run(main)
