"""
Exercise 00 - Hello Me
======================
Personalise the Hello Mobile screen and prove your environment works on
more than one target. See the "Exercise" section of README.md for the full
instructions and what to submit.

Run it:
    flet run exercise/hello_me.py
"""

import flet as ft


def main(page: ft.Page):
    page.title = "Hello Me"  # TODO 1: put your name in the title
    page.padding = 24
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    # TODO 2: give the app an AppBar with a colour you choose.
    #         (Look at examples/02_hello_mobile.py.)

    # TODO 3: replace the placeholder text below with:
    #           - an Icon that represents you or a hobby
    #             (browse names at https://flet.dev/docs/reference/icons)
    #           - your name, large and bold
    #           - one sentence about yourself
    #           - your major and expected graduation year
    page.add(
        ft.Text("Replace me!", size=32),
    )

    # TODO 4: show which platform the app is running on,
    #         e.g. "Running on: android". Hint: page.platform and page.web
    #         (Look at examples/03_environment_info.py.)


if __name__ == "__main__":
    ft.run(main)
