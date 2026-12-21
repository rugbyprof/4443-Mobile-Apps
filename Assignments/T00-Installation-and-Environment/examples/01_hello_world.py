"""
Example 01 - Hello World
========================
The smallest useful Flet program. If this runs, your installation works.

Run it:
    flet run examples/01_hello_world.py          # desktop window
    flet run --web examples/01_hello_world.py    # browser tab
"""

import flet as ft


def main(page: ft.Page):
    # Flet calls main() once for every new session (window, browser tab, or phone)
    # and hands it a Page: the blank screen you draw on.
    page.title = "Hello World"

    # Text is a "control". page.add() puts it on screen.
    page.add(ft.Text("Hello, World!", size=32))


# Start the app. Flet opens a client and calls main(page).
if __name__ == "__main__":
    ft.run(main)
