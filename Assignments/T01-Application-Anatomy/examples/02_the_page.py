"""
Example 02 - The Page
=====================
`page` is the root of everything on screen. It has two kinds of things:

  * PROPERTIES that configure it: title, padding, bgcolor, scroll, alignment...
  * SLOTS for special controls that live in fixed places:
        page.appbar                  - bar across the top
        page.floating_action_button  - round button floating bottom-right
        page.bottom_appbar           - bar across the bottom
    ...and the BODY: page.controls, a plain Python list stacked top-to-bottom.

Run it:
    flet run examples/02_the_page.py

Try: change each property marked  # <-- try  and save (hot reload).
"""

import flet as ft


def main(page: ft.Page):
    # ---- Page properties ---------------------------------------------------
    page.title = "The Page"  # window/tab title (not visible on phones)
    page.padding = 20  # <-- try 0 or 60: space around the body
    page.spacing = 12  # <-- try 40: gap between body controls
    page.bgcolor = ft.Colors.BLUE_GREY_50  # <-- try ft.Colors.AMBER_50
    page.scroll = ft.ScrollMode.AUTO  # body scrolls if it is too tall
    page.horizontal_alignment = ft.CrossAxisAlignment.START  # <-- try CENTER

    # ---- Slots -------------------------------------------------------------
    page.appbar = ft.AppBar(
        title=ft.Text("page.appbar"),
        bgcolor=ft.Colors.BLUE,
        color=ft.Colors.WHITE,
    )
    page.floating_action_button = ft.FloatingActionButton(
        icon=ft.Icons.ADD, tooltip="page.floating_action_button"
    )
    page.bottom_appbar = ft.BottomAppBar(
        content=ft.Text("page.bottom_appbar", color=ft.Colors.WHITE),
        bgcolor=ft.Colors.BLUE,
    )

    # ---- Body: page.controls -----------------------------------------------
    page.add(
        ft.Text("page.controls[0]", size=24, weight=ft.FontWeight.BOLD),
        ft.Text("page.controls[1] - body controls stack top to bottom."),
        ft.Text("page.controls[2] - the slots above are NOT in this list."),
    )

    # Prove it: page.controls is an ordinary Python list.
    print("Body has", len(page.controls), "controls")
    print("Types:", [type(c).__name__ for c in page.controls])


if __name__ == "__main__":
    ft.run(main)
