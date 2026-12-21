"""
Example 02 - Giving a Handler Extra Information
===============================================
Flet calls a handler with ONE argument: the event. Often you need more:
"which of these 5 buttons was it?", "which row?", "which product?".

Four ways to pass extra information, and one famous bug:

    BUG    lambda e: pick(n)            in a loop, every button gets the LAST n
    FIX 1  data=n  +  e.control.data    store the value on the control  (simplest)
    FIX 2  lambda e, n=n: pick(n)       a default argument freezes n now
    FIX 3  functools.partial(pick, n)   pre-fill the first argument
    FIX 4  make_handler(n)              a function that builds a handler (closure)

Click the buttons in each row and compare.

Run it:
    flet run examples/02_passing_data.py
"""

from functools import partial

import flet as ft

NUMBERS = [1, 2, 3, 4, 5]


def main(page: ft.Page):
    page.title = "Passing Data to Handlers"
    page.padding = 16
    page.spacing = 8
    page.theme_mode = ft.ThemeMode.LIGHT
    page.scroll = ft.ScrollMode.AUTO
    if not page.web:
        page.window.width = 420
        page.window.height = 860

    def section(title: str, code: str, buttons: list[ft.Control], result: ft.Text, bad: bool = False) -> ft.Container:
        return ft.Container(
            padding=12,
            border_radius=12,
            bgcolor=ft.Colors.RED_50 if bad else ft.Colors.GREEN_50,
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Text(title, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_900 if bad else ft.Colors.GREEN_900),
                    ft.Text(code, font_family="monospace", size=12, color=ft.Colors.BLACK),
                    ft.Row(spacing=4, controls=buttons),
                    result,
                ],
            ),
        )

    def number_button(n, handler, **kwargs) -> ft.OutlinedButton:
        return ft.OutlinedButton(str(n), on_click=handler, style=ft.ButtonStyle(padding=0), width=52, **kwargs)

    # ---- BUG: the lambda looks up n when it RUNS, after the loop has finished ----
    bug_result = ft.Text("Click any button", color=ft.Colors.BLACK)

    def show_bug(n):
        bug_result.value = f"You clicked... {n}?"
        page.update()

    bug_buttons = []
    for n in NUMBERS:
        bug_buttons.append(number_button(n, lambda e: show_bug(n)))
    # By the time anyone clicks, the loop is over and n == 5 for every lambda.

    # ---- FIX 1: store the value on the control ---------------------------------
    data_result = ft.Text("Click any button", color=ft.Colors.BLACK)

    def show_data(e):
        data_result.value = f"You clicked {e.control.data}"
        page.update()

    data_buttons = [number_button(n, show_data, data=n) for n in NUMBERS]

    # ---- FIX 2: a default argument is evaluated NOW, once per lambda ----------
    default_result = ft.Text("Click any button", color=ft.Colors.BLACK)

    def show_default(n):
        default_result.value = f"You clicked {n}"
        page.update()

    default_buttons = [number_button(n, lambda e, n=n: show_default(n)) for n in NUMBERS]

    # ---- FIX 3: functools.partial pre-fills arguments --------------------------
    partial_result = ft.Text("Click any button", color=ft.Colors.BLACK)

    def show_partial(n, e):  # Flet supplies e; partial already supplied n
        partial_result.value = f"You clicked {n}"
        page.update()

    partial_buttons = [number_button(n, partial(show_partial, n)) for n in NUMBERS]

    # ---- FIX 4: a handler factory. Each call gets its OWN n -------------------
    factory_result = ft.Text("Click any button", color=ft.Colors.BLACK)

    def make_handler(n):
        def handler(e):
            factory_result.value = f"You clicked {n}"
            page.update()

        return handler

    factory_buttons = [number_button(n, make_handler(n)) for n in NUMBERS]

    page.appbar = ft.AppBar(title=ft.Text("Passing Data to Handlers"))
    page.add(
        section("BUG: lambda in a loop", "on_click=lambda e: show(n)", bug_buttons, bug_result, bad=True),
        section("FIX 1: data + e.control.data", "ft.Button(..., data=n, on_click=show)\n# in show: e.control.data", data_buttons, data_result),
        section("FIX 2: default argument", "on_click=lambda e, n=n: show(n)", default_buttons, default_result),
        section("FIX 3: functools.partial", "on_click=partial(show, n)\n# def show(n, e): ...", partial_buttons, partial_result),
        section("FIX 4: handler factory", "on_click=make_handler(n)", factory_buttons, factory_result),
    )


if __name__ == "__main__":
    ft.run(main)
