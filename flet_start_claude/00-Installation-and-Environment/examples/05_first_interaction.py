"""
Example 05 - First Interaction
==============================
A quick taste of what is coming in later modules: the user types a name,
taps a button, and Python updates the screen. Events and state get full
modules of their own (04 and 05); here we only want to prove that
round trips between the phone and Python work on your setup.

Run it on a phone if you can - typing with the phone keyboard and seeing
Python respond is the point of this course.
    flet run --android examples/05_first_interaction.py
    flet run --ios examples/05_first_interaction.py
"""

import flet as ft


def main(page: ft.Page):
    page.title = "First Interaction"
    page.padding = 24

    name_field = ft.TextField(label="Your name", autofocus=True)
    greeting = ft.Text(size=24)

    # This function runs on your COMPUTER every time the button is tapped,
    # even when the button is on your phone.
    def say_hello(e):
        name = name_field.value.strip() or "stranger"
        greeting.value = f"Hello, {name}! 👋"
        page.update()  # send the changed Text back to the screen

    page.add(
        ft.Text("Who are you?", size=28, weight=ft.FontWeight.BOLD),
        name_field,
        ft.Button("Say hello", icon=ft.Icons.WAVING_HAND, on_click=say_hello),
        greeting,
    )


if __name__ == "__main__":
    ft.run(main)
