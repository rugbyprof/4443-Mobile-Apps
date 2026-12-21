"""
Example 01 - From Data to Rows
==============================
A list on screen is a list of DATA, turned into rows by a comprehension:

    rows = [ContactRow(c) for c in contacts]
    ft.ListView(controls=rows)

The data is the truth; the rows are just a picture of it. To change the
list you never touch the controls. You change the data (in state), and
the component draws the rows again.

ListView or Column?
    ft.Column(scroll=...)  builds and lays out EVERY row, even the ones
                           off screen. Fine for a few hundred.
    ft.ListView(...)       builds rows LAZILY on the device, only as they
                           scroll into view. Use it for long lists.

But notice what doesn't change: your Python code still creates every
row's controls and sends them to the screen. Turn on "5,000 rows" and
read the time in the corner (measured in Python, on this machine). For
really big data, don't show it all: search it, or load it a page at a
time (Example 06).

Every list needs an EMPTY STATE: drag the slider to 0. A blank screen
looks broken; a sentence and a button say what to do next.

Run it:
    flet run examples/01_lists_from_data.py
"""

import time

import flet as ft
from contacts import SAMPLE, avatar

STARTED = [0.0]  # when the last change began, for timing


@ft.component
def ContactRow(contact):
    return ft.ListTile(
        leading=avatar(contact),
        title=ft.Text(contact.name),
        subtitle=ft.Text(contact.phone),
        trailing=ft.Icon(ft.Icons.STAR, color=ft.Colors.PRIMARY) if contact.favourite else None,
    )


@ft.component
def EmptyState(on_reset):
    return ft.Container(
        padding=32,
        alignment=ft.Alignment.CENTER,
        content=ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(ft.Icons.PEOPLE_OUTLINE, size=56, color=ft.Colors.OUTLINE),
                ft.Text("No contacts yet", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                ft.Text("People you add will show up here.", color=ft.Colors.ON_SURFACE_VARIANT),
                ft.FilledTonalButton("Bring back the samples", icon=ft.Icons.RESTORE, on_click=on_reset),
            ],
        ),
    )


@ft.component
def App():
    count, set_count = ft.use_state(12)
    lazy, set_lazy = ft.use_state(True)
    big, set_big = ft.use_state(False)
    took, set_took = ft.use_state(None)

    def change(setter, value):
        STARTED[0] = time.perf_counter()
        setter(value)

    def measure():  # runs after each render of a new size or kind
        if STARTED[0]:
            set_took(time.perf_counter() - STARTED[0])
            STARTED[0] = 0.0

    ft.use_effect(measure, dependencies=[count, lazy, big])

    # ---- the data ----
    contacts = SAMPLE[:count]
    if big:
        contacts = [c for _ in range(125) for c in SAMPLE]  # 125 x 40 = 5,000

    # ---- the rows: one per item, from the data ----
    rows = [ContactRow(c) for c in contacts]
    if not rows:
        body = EmptyState(lambda: change(set_count, 12))
    elif lazy:
        body = ft.ListView(expand=True, controls=rows)
    else:
        body = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=0, controls=rows)

    return ft.View(
        route="/",
        padding=0,
        appbar=ft.AppBar(
            title=ft.Text(f"Contacts ({len(rows):,})"),
            center_title=False,
            actions=[ft.Container(padding=ft.Padding.only(right=16), content=ft.Text(f"{took * 1000:.0f} ms" if took else "", size=12))],
        ),
        controls=[
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=16, vertical=4),
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                content=ft.Column(
                    spacing=0,
                    controls=[
                        ft.Row(
                            [
                                ft.Text("How many", width=80),
                                ft.Slider(min=0, max=40, divisions=40, value=count, label="{value}", expand=True, disabled=big,
                                          on_change_end=lambda e: change(set_count, int(e.control.value))),
                            ]
                        ),
                        ft.Row(
                            wrap=True,
                            controls=[
                                ft.Switch(label="ListView (lazy)", value=lazy, on_change=lambda e: change(set_lazy, e.control.value)),
                                ft.Switch(label="5,000 rows", value=big, on_change=lambda e: change(set_big, e.control.value)),
                            ],
                        ),
                    ],
                ),
            ),
            body,
        ],
    )


def main(page: ft.Page):
    page.title = "From data to rows"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.GREEN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
