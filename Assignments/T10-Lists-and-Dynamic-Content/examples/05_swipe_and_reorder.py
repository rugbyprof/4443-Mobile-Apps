"""
Example 05 - Swipe and Reorder
==============================
Two gestures phone users expect from a list.

Swipe a row away: ft.Dismissible
    ft.Dismissible(
        key=contact.id,                    required: which row is which
        content=the_row,
        background=...,                    shown when swiping right
        secondary_background=...,          shown when swiping left
        on_confirm_dismiss=ask,            optional: "may this row go?"
        on_dismiss=gone,                   it went: remove it from the DATA
    )
    e.direction tells you which way: START_TO_END is a swipe right.

    on_confirm_dismiss lets you say no. Answer with
        await e.control.confirm_dismiss(False)     row springs back
        await e.control.confirm_dismiss(True)      row slides away
    Here a STARRED contact can be archived but not deleted.

    Once the row has slid away, on_dismiss MUST remove the item from the
    list in state. If it doesn't, the row stays collapsed to nothing on
    the screen while the data still has it, even after a re-render, and
    with no error: the title says 8 contacts and you can see 7.

Drag to reorder: ft.ReorderableListView
    Drag a row by its handle and drop it. (By default the list draws
    its own handles on the right, over any trailing icon; here they are
    turned off and an ft.ReorderableDragHandle sits after the star.) on_reorder
    gets e.old_index and e.new_index, and Flet has ALREADY adjusted
    new_index for the gap the row left, so the move is just:
        items.insert(e.new_index, items.pop(e.old_index))
    move() below does that on a copy. The rows need keys here too.

Desktop and web: drag with the mouse to "swipe" (click-drag sideways).

Run it:
    flet run examples/05_swipe_and_reorder.py
    python examples/05_swipe_and_reorder.py --test
"""

import sys

import flet as ft
from contacts import SAMPLE, avatar


# ---------------------------------------------------------------- pure helpers
def move(items, old, new):
    """A copy of items with the one at `old` moved to `new`."""
    items = list(items)
    items.insert(new, items.pop(old))
    return tuple(items)


def without(items, cid):
    return tuple(c for c in items if c.id != cid)


def put_back(items, index, contact):
    if any(c.id == contact.id for c in items):
        return items
    return items[:index] + (contact,) + items[index:]


# ---------------------------------------------------------------- UI
def swipe_background(icon, text, colour, on_colour, align):
    return ft.Container(
        bgcolor=colour,
        padding=ft.Padding.symmetric(horizontal=24),
        alignment=align,
        content=ft.Row(
            tight=True,
            controls=[ft.Icon(icon, color=on_colour), ft.Text(text, color=on_colour, weight=ft.FontWeight.BOLD)],
        ),
    )


def star(contact):
    return ft.Icon(ft.Icons.STAR, color=ft.Colors.TERTIARY, size=18) if contact.favourite else None


def contact_tile(contact, leading=None, trailing=None, key=None):
    return ft.ListTile(
        key=key,
        leading=leading or avatar(contact),
        title=ft.Text(contact.name),
        subtitle=ft.Text(contact.phone),
        trailing=trailing or star(contact),
        bgcolor=ft.Colors.SURFACE,
    )


@ft.component
def App():
    contacts, set_contacts = ft.use_state(SAMPLE[:8])
    archived, set_archived = ft.use_state(())
    mode, set_mode = ft.use_state("swipe")
    page = ft.context.page

    async def may_dismiss(e, contact):
        deleting = e.direction == ft.DismissDirection.END_TO_START
        if deleting and contact.favourite:
            page.show_dialog(ft.SnackBar(content=ft.Text(f"{contact.first} is starred: archive instead.")))
            await e.control.confirm_dismiss(False)
        else:
            await e.control.confirm_dismiss(True)

    def dismissed(e, contact):
        index = contacts.index(contact)
        archiving = e.direction == ft.DismissDirection.START_TO_END
        set_contacts(lambda current: without(current, contact.id))
        if archiving:
            set_archived(lambda current: current + (contact,))

        def undo(ev):
            set_contacts(lambda current: put_back(current, index, contact))
            if archiving:
                set_archived(lambda current: without(current, contact.id))

        verb = "Archived" if archiving else "Deleted"
        page.show_dialog(ft.SnackBar(content=ft.Text(f"{verb} {contact.name}"), action="Undo", on_action=undo))

    def reordered(e):
        set_contacts(lambda current: move(current, e.old_index, e.new_index))

    if mode == "swipe":
        hint = "Swipe right to archive, left to delete."
        rows = ft.ListView(
            expand=True,
            controls=[
                ft.Dismissible(
                    key=c.id,
                    content=contact_tile(c),
                    background=swipe_background(
                        ft.Icons.ARCHIVE_OUTLINED, "Archive",
                        ft.Colors.SECONDARY_CONTAINER, ft.Colors.ON_SECONDARY_CONTAINER, ft.Alignment.CENTER_LEFT,
                    ),
                    secondary_background=swipe_background(
                        ft.Icons.DELETE_OUTLINE, "Delete",
                        ft.Colors.ERROR_CONTAINER, ft.Colors.ON_ERROR_CONTAINER, ft.Alignment.CENTER_RIGHT,
                    ),
                    on_confirm_dismiss=lambda e, c=c: may_dismiss(e, c),
                    on_dismiss=lambda e, c=c: dismissed(e, c),
                )
                for c in contacts
            ],
        )
    else:
        hint = "Drag a row by its handle to set the speed-dial order."
        rows = ft.ReorderableListView(
            expand=True,
            on_reorder=reordered,
            show_default_drag_handles=False,  # we place our own, after the star
            controls=[
                contact_tile(
                    c,
                    leading=ft.CircleAvatar(content=ft.Text(str(i + 1)), radius=16),
                    trailing=ft.Row(
                        tight=True,
                        controls=[
                            star(c) or ft.Container(width=18),
                            ft.ReorderableDragHandle(
                                content=ft.Icon(ft.Icons.DRAG_HANDLE),
                                mouse_cursor=ft.MouseCursor.GRAB,
                            ),
                        ],
                    ),
                    key=c.id,
                )
                for i, c in enumerate(contacts)
            ],
        )

    return ft.View(
        route="/",
        padding=0,
        spacing=0,
        appbar=ft.AppBar(
            title=ft.Text("Contacts"),
            center_title=False,
            actions=[
                ft.TextButton(
                    f"Restore {len(archived)}",
                    icon=ft.Icons.UNARCHIVE_OUTLINED,
                    visible=bool(archived),
                    on_click=lambda: (set_contacts(contacts + archived), set_archived(())),
                )
            ],
        ),
        controls=[
            ft.Container(
                padding=ft.Padding.only(left=16, right=16, top=8, bottom=8),
                content=ft.Column(
                    spacing=6,
                    controls=[
                        ft.SegmentedButton(
                            selected=[mode],
                            segments=[
                                ft.Segment(value="swipe", label=ft.Text("Swipe"), icon=ft.Icon(ft.Icons.SWIPE)),
                                ft.Segment(value="reorder", label=ft.Text("Reorder"), icon=ft.Icon(ft.Icons.DRAG_HANDLE)),
                            ],
                            on_change=lambda e: set_mode(e.control.selected[0]),
                        ),
                        ft.Text(hint, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    ],
                ),
            ),
            ft.Divider(height=1),
            rows if contacts else ft.Container(
                expand=True,
                alignment=ft.Alignment.CENTER,
                content=ft.Text("Nobody left. Use Restore, or run it again.", color=ft.Colors.ON_SURFACE_VARIANT),
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "Swipe and reorder"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.GREEN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


def self_test():
    abc = ("a", "b", "c", "d")
    checks = [
        ("move down one", move(abc, 0, 1) == ("b", "a", "c", "d")),
        ("move to the end", move(abc, 0, 3) == ("b", "c", "d", "a")),
        ("move up to the top", move(abc, 3, 0) == ("d", "a", "b", "c")),
        ("move leaves the original alone", abc == ("a", "b", "c", "d")),
        ("put_back restores the place", put_back(without(SAMPLE[:3], 2), 1, SAMPLE[1]) == SAMPLE[:3]),
    ]
    for name, ok in checks:
        print("PASS" if ok else "FAIL", name)
    print(f"{sum(ok for _, ok in checks)}/{len(checks)} passed")


if __name__ == "__main__":
    if "--test" in sys.argv:
        self_test()
    else:
        ft.run(main)
