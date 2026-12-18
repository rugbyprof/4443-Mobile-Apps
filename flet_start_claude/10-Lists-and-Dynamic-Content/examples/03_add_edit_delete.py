"""
Example 03 - Add, Edit, Delete (and Undo)
=========================================
Every change to a list is one of three moves, and each one builds a NEW
tuple instead of changing the old one (Module 05: the state setter
compares old and new, so a list changed in place looks "the same"):

    add       items + (new,)                    or  (new,) + items
    edit      tuple(replace(c, **changes) if c.id == cid else c for c in items)
    delete    tuple(c for c in items if c.id != cid)

dataclasses.replace(c, phone="...") copies a frozen Contact with one
field changed. The four helpers below are plain functions, so you can
test them without a screen:  python examples/03_add_edit_delete.py --test

Inline editing
    The row being edited turns into a small form. Its draft text lives in
    the EditRow's own state, which is one more reason the rows need
    key=contact.id (Example 02): the draft must stay with its person.

Undo instead of "Are you sure?"
    Deleting happens at once. A SnackBar offers "Undo" for a few seconds,
    which is friendlier than a confirm dialog and just as safe.

    The Undo handler runs LATER, after other changes may have happened,
    so the list it captured when you pressed Delete can be out of date.
    Pass the setter a FUNCTION instead of a value:

        set_contacts(lambda current: insert_at(current, index, removed))

    Flet calls it with the list as it is NOW. (Try it: delete someone,
    add a new person, then press Undo. Nobody else disappears.)

Run it:
    flet run examples/03_add_edit_delete.py
"""

import sys
from dataclasses import replace

import flet as ft
from contacts import SAMPLE, Contact, avatar


# ---------------------------------------------------------------- list helpers
def add_first(items, contact):
    return (contact,) + tuple(items)


def update(items, cid, **changes):
    return tuple(replace(c, **changes) if c.id == cid else c for c in items)


def remove(items, cid):
    return tuple(c for c in items if c.id != cid)


def insert_at(items, index, contact):
    if any(c.id == contact.id for c in items):  # already back: Undo pressed twice
        return tuple(items)
    index = min(index, len(items))
    return tuple(items[:index]) + (contact,) + tuple(items[index:])


def split_name(text):
    """'Ada Lovelace King' -> ('Ada', 'Lovelace King')."""
    first, _, last = text.strip().partition(" ")
    return first, last.strip()


# ---------------------------------------------------------------- rows
@ft.component
def ContactRow(contact, on_star, on_edit, on_delete):
    return ft.ListTile(
        leading=avatar(contact),
        title=ft.Text(contact.name),
        subtitle=ft.Text(contact.phone or "No phone yet", italic=not contact.phone),
        content_padding=ft.Padding.only(left=16, right=4),
        trailing=ft.Row(
            tight=True,
            spacing=0,
            controls=[
                ft.IconButton(
                    ft.Icons.STAR if contact.favourite else ft.Icons.STAR_BORDER,
                    icon_color=ft.Colors.TERTIARY if contact.favourite else None,
                    tooltip="Favourite",
                    on_click=lambda: on_star(contact),
                ),
                ft.IconButton(ft.Icons.EDIT_OUTLINED, tooltip="Edit", on_click=lambda: on_edit(contact)),
                ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Delete", on_click=lambda: on_delete(contact)),
            ],
        ),
    )


@ft.component
def EditRow(contact, on_save, on_cancel):
    first, set_first = ft.use_state(contact.first)
    last, set_last = ft.use_state(contact.last)
    phone, set_phone = ft.use_state(contact.phone)
    tried, set_tried = ft.use_state(False)

    def save():
        set_tried(True)
        if first.strip():
            on_save(contact, first=first.strip(), last=last.strip(), phone=phone.strip())

    return ft.Container(
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        padding=ft.Padding.symmetric(horizontal=16, vertical=12),
        content=ft.Column(
            spacing=8,
            controls=[
                ft.Row(
                    controls=[
                        ft.TextField(
                            label="First name",
                            value=first,
                            expand=True,
                            autofocus=True,
                            error="Required" if tried and not first.strip() else None,
                            on_change=lambda e: set_first(e.control.value),
                            on_submit=save,
                        ),
                        ft.TextField(label="Last name", value=last, expand=True, on_change=lambda e: set_last(e.control.value), on_submit=save),
                    ]
                ),
                ft.TextField(
                    label="Phone",
                    value=phone,
                    keyboard_type=ft.KeyboardType.PHONE,
                    on_change=lambda e: set_phone(e.control.value),
                    on_submit=save,
                ),
                ft.Row(
                    alignment=ft.MainAxisAlignment.END,
                    controls=[ft.TextButton("Cancel", on_click=on_cancel), ft.FilledButton("Save", on_click=save)],
                ),
            ],
        ),
    )


# ---------------------------------------------------------------- app
@ft.component
def App():
    contacts, set_contacts = ft.use_state(SAMPLE[:5])
    editing, set_editing = ft.use_state(None)  # id of the row being edited
    new_name, set_new_name = ft.use_state("")
    next_id, set_next_id = ft.use_state(1000)

    def add():
        first, last = split_name(new_name)
        if not first:
            return
        contact = Contact(id=next_id, first=first, last=last, phone="", email="", group="Friends")
        set_contacts(lambda current: add_first(current, contact))
        set_next_id(next_id + 1)
        set_new_name("")

    def star(contact):
        set_contacts(lambda current: update(current, contact.id, favourite=not contact.favourite))

    def save(contact, **changes):
        set_contacts(lambda current: update(current, contact.id, **changes))
        set_editing(None)

    def delete(contact):
        index = next(i for i, c in enumerate(contacts) if c.id == contact.id)
        set_contacts(lambda current: remove(current, contact.id))
        if editing == contact.id:
            set_editing(None)
        ft.context.page.show_dialog(
            ft.SnackBar(
                content=ft.Text(f"Deleted {contact.name}"),
                action="Undo",
                on_action=lambda e: set_contacts(lambda current: insert_at(current, index, contact)),
            )
        )

    def row(c):
        if c.id == editing:
            return EditRow(c, on_save=save, on_cancel=lambda: set_editing(None), key=c.id)
        return ContactRow(c, on_star=star, on_edit=lambda c: set_editing(c.id), on_delete=delete, key=c.id)

    if contacts:
        body = ft.ListView(expand=True, controls=[row(c) for c in contacts])
    else:
        body = ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                tight=True,
                controls=[
                    ft.Icon(ft.Icons.PERSON_ADD_ALT, size=56, color=ft.Colors.OUTLINE),
                    ft.Text("No contacts", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                    ft.Text("Type a name above to add one.", color=ft.Colors.ON_SURFACE_VARIANT),
                ],
            ),
        )

    return ft.View(
        route="/",
        padding=0,
        appbar=ft.AppBar(title=ft.Text(f"Contacts ({len(contacts)})"), center_title=False),
        controls=[
            ft.Container(
                padding=ft.Padding.only(left=16, right=8, top=8, bottom=8),
                content=ft.Row(
                    controls=[
                        ft.TextField(
                            hint_text="New contact, e.g. Sam Rivera",
                            value=new_name,
                            expand=True,
                            dense=True,
                            on_change=lambda e: set_new_name(e.control.value),
                            on_submit=add,
                        ),
                        ft.FilledIconButton(ft.Icons.ADD, tooltip="Add", on_click=add, disabled=not new_name.strip()),
                    ]
                ),
            ),
            ft.Divider(height=1),
            body,
        ],
    )


def main(page: ft.Page):
    page.title = "Add, edit, delete"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.GREEN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


def self_test():
    a, b, c = SAMPLE[:3]
    items = (a, b)
    checks = [
        ("add_first puts it first", add_first(items, c) == (c, a, b)),
        ("update changes one field", update(items, b.id, phone="1")[1].phone == "1"),
        ("update leaves the original alone", items[1].phone == b.phone),
        ("remove by id", remove(items, a.id) == (b,)),
        ("insert_at puts it back", insert_at((b,), 0, a) == (a, b)),
        ("insert_at twice is harmless", insert_at((a, b), 0, a) == (a, b)),
        ("split_name", split_name("  Ada Lovelace King ") == ("Ada", "Lovelace King")),
    ]
    for name, ok in checks:
        print("PASS" if ok else "FAIL", name)
    print(f"{sum(ok for _, ok in checks)}/{len(checks)} passed")


if __name__ == "__main__":
    if "--test" in sys.argv:
        self_test()
    else:
        ft.run(main)
