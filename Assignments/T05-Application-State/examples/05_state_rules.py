"""
Example 05 - Rules That Bite
============================
Four rules about state that every Flet (and React) programmer learns the
hard way. Each panel lets you break the rule and see what happens.

  1. REPLACE state, don't MUTATE it.
     The setter compares the new value with the old one (new != old).
     names.append("x") changes the list Flet already holds, so when you
     pass it back, old and new are the SAME list: "nothing changed",
     no redraw. Build a new list instead: names + ["x"].

  2. When the new value depends on the old one, pass a FUNCTION.
     `count` is the value from when this run of the component started.
     Two calls to set_count(count + 1) both compute 0 + 1.
     set_count(lambda c: c + 1) is given the latest value each time.

  3. Flet matches components to their state by POSITION, unless you give
     them a key=. Remove the first card from a list and, without keys,
     every card's state slides up to its neighbour.

  4. Call hooks (use_state, ...) at the top of the component, EVERY run,
     in the SAME order - never inside an if, a loop or a handler.
     Flet doesn't know your variable names. It hands out stored values in
     the order the use_state calls happen: 1st call, 2nd call, ...
     Skip one and every later call gets its neighbour's value. No error
     message: just wrong data.

Run it:
    flet run examples/05_state_rules.py
"""

import flet as ft

FRUITS = ["Apple", "Banana", "Cherry", "Date"]


def heading(text: str):
    return ft.Text(text, size=18, weight=ft.FontWeight.BOLD)


# ---------------------------------------------------------------------------
# Rule 1: replace, don't mutate
# ---------------------------------------------------------------------------
@ft.component
def ReplaceDontMutate():
    names, set_names = ft.use_state([])

    def mutate():
        names.append(f"name {len(names) + 1}")  # changes the list in place...
        set_names(names)  # ...same list object: Flet sees no change

    def replace():
        set_names(names + [f"name {len(names) + 1}"])  # a NEW list

    return ft.Column(
        controls=[
            heading("1. Replace, don't mutate"),
            ft.Row(
                wrap=True,
                controls=[
                    ft.OutlinedButton("names.append(...)", icon=ft.Icons.CLOSE, on_click=mutate),
                    ft.Button("names + [...]", icon=ft.Icons.CHECK, on_click=replace),
                    ft.TextButton("Clear", on_click=lambda: set_names([])),
                ],
            ),
            ft.Text(f"Shown: {', '.join(names) or '(empty)'}"),
            ft.Text(
                "Press append a few times: nothing. Then press + [...]: "
                "the 'lost' names appear too, because they WERE in the list.",
                size=12,
                color=ft.Colors.GREY_700,
            ),
        ]
    )


# ---------------------------------------------------------------------------
# Rule 2: value vs updater function
# ---------------------------------------------------------------------------
@ft.component
def UpdaterFunction():
    count, set_count = ft.use_state(0)

    def plus_two_wrong():
        set_count(count + 1)  # count is 0 for this whole run: sets 1
        set_count(count + 1)  # still 0 + 1: sets 1 again

    def plus_two_right():
        set_count(lambda c: c + 1)  # c is the latest value: 0 -> 1
        set_count(lambda c: c + 1)  # 1 -> 2

    return ft.Column(
        controls=[
            heading("2. Depends on the old value? Pass a function"),
            ft.Text(f"count = {count}", size=24),
            ft.Row(
                wrap=True,
                controls=[
                    ft.OutlinedButton("+2 with set_count(count + 1)", on_click=plus_two_wrong),
                    ft.Button("+2 with set_count(lambda c: c + 1)", on_click=plus_two_right),
                    ft.TextButton("Reset", on_click=lambda: set_count(0)),
                ],
            ),
        ]
    )


# ---------------------------------------------------------------------------
# Rule 3: position vs key
# ---------------------------------------------------------------------------
@ft.component
def FruitCard(name: str):
    starred, set_starred = ft.use_state(False)  # each card's OWN state
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=12, vertical=4),
        border_radius=8,
        bgcolor=ft.Colors.AMBER_100 if starred else ft.Colors.GREY_100,
        content=ft.Row(
            controls=[
                ft.Text(name, expand=True),
                ft.IconButton(
                    ft.Icons.STAR if starred else ft.Icons.STAR_BORDER,
                    icon_color=ft.Colors.AMBER_800,
                    on_click=lambda: set_starred(not starred),
                ),
            ]
        ),
    )


@ft.component
def PositionVsKey():
    fruits, set_fruits = ft.use_state(FRUITS)
    use_keys, set_use_keys = ft.use_state(False)

    def toggle_keys(e):
        set_use_keys(e.control.value)
        set_fruits(FRUITS)  # start again with all four

    if use_keys:
        cards = [FruitCard(name, key=name) for name in fruits]  # identity = the name
    else:
        cards = [FruitCard(name) for name in fruits]  # identity = the position

    return ft.Column(
        controls=[
            heading("3. Position vs key="),
            ft.Switch(
                label="Give each card key=name",
                value=use_keys,
                on_change=toggle_keys,
            ),
            ft.Row(
                wrap=True,
                controls=[
                    ft.Button("Remove first", icon=ft.Icons.DELETE, on_click=lambda: set_fruits(fruits[1:])),
                    ft.TextButton("Restore", on_click=lambda: set_fruits(FRUITS)),
                ],
            ),
            ft.Text(
                "Star Banana, then Remove first. Without keys the star jumps to "
                "Cherry: the card in position 2 kept its state, but now shows Cherry.",
                size=12,
                color=ft.Colors.GREY_700,
            ),
            ft.Column(spacing=4, controls=cards),
        ]
    )


# ---------------------------------------------------------------------------
# Rule 4: hooks in the same order, every run
# ---------------------------------------------------------------------------
@ft.component
def HookOrder():
    show_badge, set_show_badge = ft.use_state(False)  # 1st use_state call
    if show_badge:
        badge, _ = ft.use_state("VIP")  # WRONG: only called sometimes
    name, set_name = ft.use_state("Ada")  # 2nd call... or 3rd!

    return ft.Column(
        controls=[
            heading("4. Hooks: top of the component, same order"),
            ft.Text(f"name = {name}" + (f"    badge = {badge}" if show_badge else ""), size=18),
            ft.Row(
                wrap=True,
                controls=[
                    ft.Button("Rename to Grace", on_click=lambda: set_name("Grace")),
                    ft.Switch(label="Show badge", value=show_badge, on_change=lambda e: set_show_badge(e.control.value)),
                ],
            ),
            ft.Text(
                "Rename, then switch the badge on: name goes back to Ada and the "
                "badge says Grace. The badge's use_state took name's slot.",
                size=12,
                color=ft.Colors.GREY_700,
            ),
        ]
    )


@ft.component
def App():
    return ft.Column(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        spacing=16,
        controls=[
            ReplaceDontMutate(),
            ft.Divider(),
            UpdaterFunction(),
            ft.Divider(),
            PositionVsKey(),
            ft.Divider(),
            HookOrder(),
        ],
    )


def main(page: ft.Page):
    page.title = "Rules that bite"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
