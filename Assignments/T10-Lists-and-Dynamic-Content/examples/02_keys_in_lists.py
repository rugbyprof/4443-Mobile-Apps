"""
Example 02 - Keys: Which Row Is Which?
======================================
When the list changes, Flet has to match the NEW rows to the OLD ones,
so each row's own state (use_state inside it) goes with the right item.
Without help it matches them by POSITION: the first new row gets the
first old row's state, and so on (Module 05).

That's fine while items only change in place. It goes wrong the moment
items are added, removed or moved:

    before:   [✓] Ada    [ ] Ben    [ ] Chloe       (Ada is ticked)
    remove Ada
    by position:  [✓] Ben    [ ] Chloe              Ben "inherits" Ada's tick!

Give each row a KEY, and Flet matches rows by key instead:

    InviteRow(c, key=c.id)

Try it. Tick a couple of people, open one row's details, then press
"Remove first", "Add at top" or "Shuffle", in each mode:

    No key       ticks and open rows stay in PLACE, on the wrong people
    key=index    exactly the same: an index is just a position
    key=id       ticks and open rows follow their PEOPLE

A good key is UNIQUE in the list and STABLE: the same item always has
the same key. An id is ideal. A name isn't (two people can share one,
and names change); a position isn't (it changes when the list does).

Run it:
    flet run examples/02_keys_in_lists.py
"""

import random

import flet as ft
from contacts import SAMPLE, avatar

MODES = ["No key", "key=index", "key=id"]


@ft.component
def InviteRow(contact):
    """Two pieces of LOCAL state: invited, and whether the details are open."""
    invited, set_invited = ft.use_state(False)
    open_, set_open = ft.use_state(False)
    return ft.Container(
        border=ft.Border.only(bottom=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
        content=ft.Column(
            spacing=0,
            controls=[
                ft.ListTile(
                    leading=ft.Checkbox(value=invited, on_change=lambda e: set_invited(e.control.value)),
                    title=ft.Row([avatar(contact, 14), ft.Text(contact.name)], spacing=8),
                    trailing=ft.IconButton(
                        ft.Icons.EXPAND_LESS if open_ else ft.Icons.EXPAND_MORE,
                        tooltip="Details",
                        on_click=lambda: set_open(not open_),
                    ),
                ),
                ft.Container(
                    visible=open_,
                    padding=ft.Padding.only(left=72, bottom=12),
                    content=ft.Text(f"{contact.email}\n{contact.group}", color=ft.Colors.ON_SURFACE_VARIANT),
                ),
            ],
        ),
    )


@ft.component
def App():
    people, set_people = ft.use_state(SAMPLE[:6])
    mode, set_mode = ft.use_state("No key")
    next_new, set_next_new = ft.use_state(6)  # the next sample to "add"

    def remove_first():
        set_people(people[1:])

    def add_at_top():
        set_people((SAMPLE[next_new % len(SAMPLE)],) + people)
        set_next_new(next_new + 1)

    def shuffle():
        shuffled = list(people)
        random.shuffle(shuffled)
        set_people(tuple(shuffled))

    def row(i, c):
        if mode == "key=id":
            return InviteRow(c, key=c.id)
        if mode == "key=index":
            return InviteRow(c, key=i)
        return InviteRow(c)

    return ft.View(
        route="/",
        padding=0,
        appbar=ft.AppBar(title=ft.Text("Party invites"), center_title=False),
        controls=[
            ft.Container(
                padding=12,
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                content=ft.Column(
                    controls=[
                        ft.SegmentedButton(
                            selected=[mode],
                            segments=[ft.Segment(value=m, label=ft.Text(m)) for m in MODES],
                            on_change=lambda e: (set_mode(e.control.selected[0]), set_people(SAMPLE[:6])),
                        ),
                        ft.Row(
                            wrap=True,
                            controls=[
                                ft.OutlinedButton("Remove first", icon=ft.Icons.REMOVE, on_click=remove_first, disabled=not people),
                                ft.OutlinedButton("Add at top", icon=ft.Icons.ADD, on_click=add_at_top),
                                ft.OutlinedButton("Shuffle", icon=ft.Icons.SHUFFLE, on_click=shuffle),
                            ],
                        ),
                        ft.Text("Changing mode starts the list again.", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    ]
                ),
            ),
            ft.ListView(expand=True, controls=[row(i, c) for i, c in enumerate(people)]),
        ],
    )


def main(page: ft.Page):
    page.title = "Keys in lists"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.GREEN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
