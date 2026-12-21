"""
Example 01 - Event Basics: Handlers and the Event Object
========================================================
An EVENT is something that happens: a click, a key press, a change.
A HANDLER (or callback) is a function you give Flet to call when it happens:

    def say_hi(e):              # e is the event object
        ...

    button.on_click = say_hi    # NO brackets: hand over the function itself

Flet calls say_hi(e) for you, later, every time the button is clicked.
That is event-driven programming: main() sets things up and finishes,
and from then on the app only runs code in response to events.

Every event object has:
    e.control   the control that fired the event
    e.name      the event's name, e.g. "click"
    e.data      extra information (often None for clicks)

Run it, click things, and read the log (also printed in the terminal):
    flet run examples/01_event_basics.py
"""

from datetime import datetime

import flet as ft


def main(page: ft.Page):
    page.title = "Event Basics"
    page.padding = 16
    page.spacing = 12
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    page.scroll = ft.ScrollMode.AUTO
    if not page.web:
        page.window.width = 420
        page.window.height = 860

    # ---- The event log: newest line at the top ---------------------------------
    log_lines = ft.Column(spacing=2)

    def log(text: str):
        stamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{stamp}] {text}")
        log_lines.controls.insert(0, ft.Text(f"{stamp}  {text}", font_family="monospace", size=12))
        del log_lines.controls[10:]  # keep the last 10 lines
        page.update()

    # ---- 1. Three ways to write a handler -----------------------------------
    def with_event(e):  # the usual shape: one parameter, the event
        log(f"with_event: e.name={e.name!r}  e.data={e.data!r}")

    def without_event():  # Flet also accepts a handler with no parameters
        log("without_event: called with no arguments")

    shapes = ft.Row(
        wrap=True,
        controls=[
            ft.Button("def h(e)", on_click=with_event),
            ft.Button("def h()", on_click=without_event),
            ft.Button("lambda e: ...", on_click=lambda e: log("lambda: one-liners are fine for tiny handlers")),
        ],
    )

    # ---- 2. One handler, many controls: who fired it? ------------------------
    def fruit_clicked(e):
        # e.control is the button that was clicked
        log(f"fruit_clicked: you picked {e.control.content}")

    fruits = ft.Row(controls=[ft.OutlinedButton(name, on_click=fruit_clicked) for name in ("Apple", "Banana", "Cherry")])

    # ---- 3. Handlers are just properties: change or remove them -------------
    def polite(e):
        log("target: Hello! (polite handler)")

    def grumpy(e):
        log("target: What now? (grumpy handler)")

    target = ft.FilledButton("Target button", on_click=polite)
    mood = ft.SegmentedButton(
        segments=[
            ft.Segment(value="polite", label=ft.Text("polite")),
            ft.Segment(value="grumpy", label=ft.Text("grumpy")),
            ft.Segment(value="none", label=ft.Text("None")),
        ],
        selected=["polite"],
    )

    def change_handler(e):
        choice = mood.selected[0]
        target.on_click = {"polite": polite, "grumpy": grumpy, "none": None}[choice]
        log(f"target.on_click is now {choice}")

    mood.on_change = change_handler

    # ---- 4. A classic mistake, shown safely ------------------------------------
    def mistake_demo(e):
        log("on_click=say_hi() would CALL say_hi right now, while building the screen, and store its result (None) as the handler.")

    page.appbar = ft.AppBar(title=ft.Text("Event Basics"))
    page.add(
        ft.Text("1. Three handler shapes", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        shapes,
        ft.Text("2. One handler, many buttons (e.control)", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        fruits,
        ft.Text("3. Swap the handler at run time", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        mood,
        target,
        ft.TextButton("Why no brackets in on_click=say_hi?", icon=ft.Icons.HELP_OUTLINE, on_click=mistake_demo),
        ft.Text("Event log", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.Container(
            padding=8,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=8,
            content=log_lines,
        ),
    )
    log("main() finished. From now on, only events run code.")


if __name__ == "__main__":
    ft.run(main)
