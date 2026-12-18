"""
Example 02 - Hello Mobile
=========================
The module's practical application: a "Hello Mobile" screen that looks like a
phone app. On desktop we size the window like a phone (393 x 852 logical
pixels, roughly a modern iPhone) so you can preview mobile layouts without a
device.

Run it:
    flet run examples/02_hello_mobile.py             # phone-shaped desktop window
    flet run --android examples/02_hello_mobile.py   # on an Android phone (QR code)
    flet run --ios examples/02_hello_mobile.py       # on an iPhone (QR code)
"""

import flet as ft

PHONE_WIDTH = 393
PHONE_HEIGHT = 852


def main(page: ft.Page):
    page.title = "Hello Mobile"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 24

    # Window size only matters on desktop. On a real phone or in a browser
    # the device decides the size, so these lines are harmlessly ignored.
    if not page.web and page.platform in (
        ft.PagePlatform.MACOS,
        ft.PagePlatform.WINDOWS,
        ft.PagePlatform.LINUX,
    ):
        page.window.width = PHONE_WIDTH
        page.window.height = PHONE_HEIGHT

    # Centre everything on the screen.
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    # A top bar, like most mobile apps have.
    page.appbar = ft.AppBar(
        title=ft.Text("Hello Mobile"),
        bgcolor=ft.Colors.INDIGO,
        color=ft.Colors.WHITE,
        center_title=True,
    )

    page.add(
        ft.Icon(ft.Icons.PHONE_ANDROID, size=96, color=ft.Colors.INDIGO),
        ft.Text("Hello, Mobile!", size=36, weight=ft.FontWeight.BOLD),
        ft.Text(
            "This interface was written in Python.",
            size=16,
            color=ft.Colors.GREY_700,
            text_align=ft.TextAlign.CENTER,
        ),
    )


if __name__ == "__main__":
    ft.run(main)
