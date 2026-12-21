"""
Example 07 - Contact Manager (practical application)
====================================================
A phone-style address book. Every idea from this module, in one app,
on top of Module 09's router:

    /                      all contacts: search, favourites, A-Z list
    /contacts/new          add a contact            (modal)
    /contacts/:id          one contact: call, message, email, star
    /contacts/:id/edit     edit it                  (modal)

  * One Store holds the list (Module 09's observable + context). Every
    change makes a NEW tuple (Example 03), so every screen showing a
    contact updates at once: star someone on their page, and the list
    and favourites change too.
  * The list is DERIVED: search, sort, group by first letter (Example 04).
    Search ignores case and accents and highlights what matched.
  * Rows are keyed by id (Example 02), swipe left to delete, and Undo
    puts the contact back where it was (Examples 03 and 05).
  * The letters on the right jump to a section (Example 04).
  * Empty states: no contacts at all, and no search results.
  * The form checks its input before saving (Module 06), and is the same
    form for "new" and "edit".
  * In a browser, Back walks the HISTORY, so after you add someone it
    returns to the form you just used. The app's own arrow follows the
    route STACK and goes to the list (Module 09, Example 04).

Run it:
    flet run examples/07_contact_manager.py
    python examples/07_contact_manager.py --test
Try a deep link in the browser, e.g. /contacts/3/edit:
    flet run --web examples/07_contact_manager.py
"""

import re
import sys
import unicodedata
from dataclasses import dataclass, replace
from itertools import groupby

import flet as ft
from contacts import GROUPS, SAMPLE, Contact, avatar

# ===========================================================================
# Data: pure functions first (tested with --test), then the Store
# ===========================================================================


def fold(text: str) -> str:
    """Lower case, accents removed: 'Chloé' -> 'chloe'."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def matches(c: Contact, query: str) -> bool:
    haystack = fold(f"{c.name} {c.phone} {c.email} {c.group}")
    return all(word in haystack for word in fold(query).split())


def a_to_z(contacts) -> list:
    """Sorted by first name, grouped by first letter: [(letter, [contacts])]."""
    ordered = sorted(contacts, key=lambda c: (fold(c.first), fold(c.last)))
    return [(k, list(g)) for k, g in groupby(ordered, key=lambda c: fold(c.first)[:1].upper() or "#")]


def parse_id(text) -> int | None:
    """The :id from the address bar, or None if it isn't a number."""
    return int(text) if isinstance(text, str) and text.isdigit() else None


def validate(draft: dict) -> dict:
    """Field name -> message, for every field that's wrong. {} means OK."""
    errors = {}
    if not draft["first"].strip():
        errors["first"] = "A first name is needed"
    phone, email = draft["phone"].strip(), draft["email"].strip()
    if phone and not (re.fullmatch(r"\+?[\d\s()-]+", phone) and 7 <= sum(ch.isdigit() for ch in phone) <= 15):
        errors["phone"] = "Use 7-15 digits (spaces, +, -, ( ) are fine)"
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        errors["email"] = "That doesn't look like an email address"
    if not phone and not email:
        errors["phone"] = "Add a phone number or an email"
    return errors


@ft.observable
@dataclass
class Store:
    contacts: tuple = SAMPLE
    query: str = ""
    next_id: int = 1000

    def get(self, cid) -> Contact | None:
        return next((c for c in self.contacts if c.id == cid), None)

    def new_id(self) -> int:
        self.next_id += 1
        return self.next_id

    def save(self, contact: Contact):
        if self.get(contact.id):
            self.contacts = tuple(contact if c.id == contact.id else c for c in self.contacts)
        else:
            self.contacts = self.contacts + (contact,)

    def toggle_star(self, cid):
        self.contacts = tuple(replace(c, favourite=not c.favourite) if c.id == cid else c for c in self.contacts)

    def delete(self, cid) -> int:
        """Remove it; return where it was, for Undo."""
        index = next(i for i, c in enumerate(self.contacts) if c.id == cid)
        self.contacts = self.contacts[:index] + self.contacts[index + 1 :]
        return index

    def restore(self, index: int, contact: Contact):
        if not self.get(contact.id):
            self.contacts = self.contacts[:index] + (contact,) + self.contacts[index:]


StoreContext = ft.create_context(None)


# ===========================================================================
# Small helpers shared by the screens
# ===========================================================================

HIT = ft.TextStyle(weight=ft.FontWeight.BOLD, color=ft.Colors.ON_TERTIARY_CONTAINER, bgcolor=ft.Colors.TERTIARY_CONTAINER)


def go(route: str):
    ft.context.page.navigate(route)


def highlight(text: str, query: str, **kwargs) -> ft.Text:
    """Text with the query's words picked out (Example 04, shortened)."""
    folded = fold(text)
    marks = [False] * len(text)
    if len(folded) == len(text):  # true for every name here; skip if folding changed the length
        for word in fold(query).split():
            start = folded.find(word)
            while start != -1:
                marks[start : start + len(word)] = [True] * len(word)
                start = folded.find(word, start + 1)
    spans = []
    for hit, chunk in groupby(zip(marks, text), key=lambda pair: pair[0]):
        spans.append(ft.TextSpan("".join(ch for _, ch in chunk), style=HIT if hit else None))
    return ft.Text(spans=spans, **kwargs)


def undo_snackbar(store: Store, contact: Contact, index: int):
    ft.context.page.show_dialog(
        ft.SnackBar(
            content=ft.Text(f"Deleted {contact.name}"),
            action="Undo",
            on_action=lambda e: store.restore(index, contact),
        )
    )


def empty_state(icon, title, text, button=None) -> ft.Control:
    return ft.Container(
        expand=True,
        alignment=ft.Alignment.CENTER,
        padding=24,
        content=ft.Column(
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(icon, size=56, color=ft.Colors.OUTLINE),
                ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                ft.Text(text, color=ft.Colors.ON_SURFACE_VARIANT, text_align=ft.TextAlign.CENTER),
                *([button] if button else []),
            ],
        ),
    )


def not_found_view() -> ft.View:
    return ft.View(
        route=ft.use_view_path(),
        appbar=ft.AppBar(title=ft.Text("Not found"), center_title=False),
        controls=[
            empty_state(
                ft.Icons.PERSON_OFF_OUTLINED,
                "No such contact",
                "They may have been deleted.",
                ft.TextButton("All contacts", icon=ft.Icons.ARROW_BACK, on_click=lambda: go("/")),
            )
        ],
    )


# ===========================================================================
# Screen 1: the list
# ===========================================================================


@ft.component
def ContactRow(contact: Contact, query: str):
    store = ft.use_context(StoreContext)

    def deleted(e):
        index = store.delete(contact.id)
        undo_snackbar(store, contact, index)

    return ft.Dismissible(
        dismiss_direction=ft.DismissDirection.END_TO_START,  # swipe left only
        background=ft.Container(
            bgcolor=ft.Colors.ERROR_CONTAINER,
            alignment=ft.Alignment.CENTER_RIGHT,
            padding=ft.Padding.only(right=24),
            content=ft.Icon(ft.Icons.DELETE_OUTLINE, color=ft.Colors.ON_ERROR_CONTAINER),
        ),
        on_dismiss=deleted,
        content=ft.ListTile(
            leading=avatar(contact),
            title=highlight(contact.name, query),
            subtitle=highlight(contact.phone, query) if query and contact.phone else None,
            trailing=ft.Icon(ft.Icons.STAR, size=18, color=ft.Colors.TERTIARY) if contact.favourite else None,
            bgcolor=ft.Colors.SURFACE,
            on_click=lambda: go(f"/contacts/{contact.id}"),
        ),
    )


def favourites_strip(favourites) -> ft.Control:
    return ft.Container(
        padding=ft.Padding.only(left=8, right=8, bottom=8),
        content=ft.Row(
            scroll=ft.ScrollMode.AUTO,
            spacing=4,
            controls=[
                ft.Container(
                    width=72,
                    padding=4,
                    border_radius=12,
                    on_click=lambda e, c=c: go(f"/contacts/{c.id}"),
                    content=ft.Column(
                        spacing=4,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[avatar(c, 26), ft.Text(c.first, size=12, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)],
                    ),
                )
                for c in favourites
            ],
        ),
    )


@ft.component
def ContactsView():
    store = ft.use_context(StoreContext)
    column = ft.use_ref(None)
    query = store.query
    shown = [c for c in store.contacts if matches(c, query)]
    groups = a_to_z(shown)
    favourites = sorted((c for c in store.contacts if c.favourite), key=lambda c: fold(c.first))

    def jump_to(letter):
        async def go_there(e):
            await column.current.scroll_to(scroll_key=letter, duration=300)
        return go_there

    def set_query(value):
        store.query = value

    search = ft.TextField(
        value=query,
        hint_text=f"Search {len(store.contacts)} contacts",
        prefix_icon=ft.Icons.SEARCH,
        suffix_icon=ft.IconButton(ft.Icons.CLOSE, tooltip="Clear", on_click=lambda: set_query("")) if query else None,
        dense=True,
        border=ft.OutlineInputBorder(border_radius=24),
        on_change=lambda e: set_query(e.control.value),
    )

    if not store.contacts:
        body = empty_state(
            ft.Icons.CONTACTS_OUTLINED, "No contacts yet", "Tap + to add someone.",
            ft.TextButton("Bring back the samples", on_click=lambda: setattr(store, "contacts", SAMPLE)),
        )
    elif not shown:
        body = empty_state(
            ft.Icons.SEARCH_OFF, f"No one matches “{query}”", "Try part of a name, a number or a group.",
            ft.TextButton("Clear search", on_click=lambda: set_query("")),
        )
    else:
        rows = []
        if favourites and not query:
            rows += [section_label("Favourites", "★"), favourites_strip(favourites)]
        for letter, people in groups:
            rows.append(section_label(letter, letter))
            rows += [ContactRow(c, query, key=c.id) for c in people]
        rows.append(ft.Container(height=88))  # room above the + button
        body = ft.Row(
            expand=True,
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Column(
                    ref=column,
                    expand=True,
                    spacing=0,
                    scroll=ft.ScrollMode.AUTO,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=rows,
                ),
                ft.Column(
                    width=26,
                    spacing=0,
                    controls=[
                        ft.Container(
                            content=ft.Text(letter, size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY),
                            height=20,
                            alignment=ft.Alignment.CENTER,
                            on_click=jump_to(letter),
                        )
                        for letter in (["★"] if favourites and not query else []) + [k for k, _ in groups]
                    ],
                ),
            ],
        )

    return ft.View(
        route=ft.use_view_path(),
        padding=0,
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(title=ft.Text("Contacts"), center_title=False),
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.PERSON_ADD, tooltip="New contact", on_click=lambda: go("/contacts/new")),
        controls=[
            ft.Container(padding=ft.Padding.only(left=16, right=16, top=4, bottom=8), content=search),
            body,
        ],
    )


def section_label(text: str, scroll_key: str) -> ft.Control:
    return ft.Container(
        key=ft.ScrollKey(scroll_key),
        padding=ft.Padding.only(left=16, top=8, bottom=4),
        content=ft.Text(text, weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY),
    )


# ===========================================================================
# Screen 2: one contact
# ===========================================================================


def action(icon, label, url) -> ft.Control:
    return ft.Column(
        spacing=4,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.FilledTonalIconButton(icon, url=url, disabled=url is None, tooltip=label),
            ft.Text(label, size=12, color=ft.Colors.ON_SURFACE_VARIANT if url else ft.Colors.OUTLINE),
        ],
    )


@ft.component
def ContactView():
    store = ft.use_context(StoreContext)
    contact = store.get(parse_id(ft.use_route_params().get("id")))
    if contact is None:
        return not_found_view()
    dial = "".join(ch for ch in contact.phone if ch.isdigit() or ch == "+")

    def delete():
        index = store.delete(contact.id)
        go("/")
        undo_snackbar(store, contact, index)

    return ft.View(
        route=ft.use_view_path(),
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        appbar=ft.AppBar(
            center_title=False,
            actions=[
                ft.IconButton(
                    ft.Icons.STAR if contact.favourite else ft.Icons.STAR_BORDER,
                    icon_color=ft.Colors.TERTIARY if contact.favourite else None,
                    tooltip="Unstar" if contact.favourite else "Star",
                    on_click=lambda: store.toggle_star(contact.id),
                ),
                ft.IconButton(ft.Icons.EDIT_OUTLINED, tooltip="Edit", on_click=lambda: go(f"/contacts/{contact.id}/edit")),
            ],
        ),
        controls=[
            avatar(contact, 48),
            ft.Text(contact.name, theme_style=ft.TextThemeStyle.HEADLINE_SMALL, text_align=ft.TextAlign.CENTER),
            ft.Text(contact.group, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Row(
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=28,
                controls=[
                    action(ft.Icons.CALL_OUTLINED, "Call", f"tel:{dial}" if dial else None),
                    action(ft.Icons.MESSAGE_OUTLINED, "Message", f"sms:{dial}" if dial else None),
                    action(ft.Icons.EMAIL_OUTLINED, "Email", f"mailto:{contact.email}" if contact.email else None),
                ],
            ),
            ft.Container(
                border_radius=16,
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                content=ft.Column(
                    spacing=0,
                    controls=[
                        ft.ListTile(leading=ft.Icon(ft.Icons.PHONE_OUTLINED), title=ft.Text(contact.phone or "—"), subtitle=ft.Text("Phone")),
                        ft.ListTile(leading=ft.Icon(ft.Icons.EMAIL_OUTLINED), title=ft.Text(contact.email or "—"), subtitle=ft.Text("Email")),
                    ],
                ),
            ),
            ft.TextButton(
                "Delete contact",
                icon=ft.Icons.DELETE_OUTLINE,
                style=ft.ButtonStyle(color=ft.Colors.ERROR),
                on_click=delete,
            ),
        ],
    )


# ===========================================================================
# Screen 3: the form, for "new" and for "edit"
# ===========================================================================


@ft.component
def FormView():
    store = ft.use_context(StoreContext)
    params = ft.use_route_params()
    editing = "id" in params
    existing = store.get(parse_id(params.get("id"))) if editing else None
    start = existing or Contact(0, "", "", "", "", "Friends")
    draft, set_draft = ft.use_state(
        lambda: {"first": start.first, "last": start.last, "phone": start.phone, "email": start.email, "group": start.group, "favourite": start.favourite}
    )
    tried, set_tried = ft.use_state(False)
    if editing and existing is None:
        return not_found_view()
    errors = validate(draft) if tried else {}

    def put(name, value):
        set_draft(lambda d: {**d, name: value})

    def save():
        set_tried(True)
        if validate(draft):
            return
        contact = Contact(
            id=existing.id if existing else store.new_id(),
            first=draft["first"].strip(),
            last=draft["last"].strip(),
            phone=draft["phone"].strip(),
            email=draft["email"].strip(),
            group=draft["group"],
            favourite=draft["favourite"],
        )
        store.save(contact)
        go(f"/contacts/{contact.id}")

    def field(name, label, **kwargs):
        return ft.TextField(
            label=label,
            value=draft[name],
            error=errors.get(name),
            on_change=lambda e: put(name, e.control.value),
            on_submit=save,
            **kwargs,
        )

    return ft.View(
        route=ft.use_view_path(),
        fullscreen_dialog=True,  # slides up, with a ✕ (Module 09)
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(
            title=ft.Text("Edit contact" if editing else "New contact"),
            center_title=False,
            actions=[ft.TextButton("Save", on_click=save), ft.Container(width=8)],
        ),
        controls=[
            ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.START,  # an error under one field mustn't push the other down
                controls=[field("first", "First name", expand=True, autofocus=not editing), field("last", "Last name", expand=True)],
            ),
            field("phone", "Phone", keyboard_type=ft.KeyboardType.PHONE, prefix_icon=ft.Icons.PHONE_OUTLINED),
            field("email", "Email", keyboard_type=ft.KeyboardType.EMAIL, prefix_icon=ft.Icons.EMAIL_OUTLINED),
            ft.Dropdown(
                label="Group",
                value=draft["group"],
                expand=True,
                options=[ft.DropdownOption(key=g, text=g) for g in GROUPS],
                on_select=lambda e: put("group", e.control.value),
            ),
            ft.Switch(label="Favourite", value=draft["favourite"], on_change=lambda e: put("favourite", e.control.value)),
        ],
    )


# ===========================================================================
# The map of the app
# ===========================================================================

ROUTES = [
    ft.Route(path="/", component=ContactsView, children=[
        ft.Route(path="contacts/new", component=FormView, modal=True),   # before :id, or "new" would be an id
        ft.Route(path="contacts/:id", component=ContactView, children=[
            ft.Route(path="edit", component=FormView, modal=True),
        ]),
    ]),
]


@ft.component
def NotFound():
    return empty_state(
        ft.Icons.EXPLORE_OFF_OUTLINED, "Nothing here", f"There's no page at {ft.context.page.route}.",
        ft.TextButton("All contacts", on_click=lambda: go("/")),
    )


@ft.component
def App(store: Store):
    return StoreContext(store, lambda: ft.Router(ROUTES, not_found=NotFound, manage_views=True))


def main(page: ft.Page):
    page.title = "Contacts"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.GREEN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App, Store())


# ===========================================================================
# Self-test: python examples/07_contact_manager.py --test
# ===========================================================================


def self_test():
    ok_draft = {"first": "Sam", "last": "", "phone": "+1 (940) 555-0100", "email": "", "group": "Work", "favourite": False}
    store = Store()
    ada = store.get(1)
    index = store.delete(1)
    deleted_ok = store.get(1) is None and len(store.contacts) == 39
    store.restore(index, ada)
    store.restore(index, ada)  # Undo pressed twice
    checks = [
        ("'chloe' finds Chloé", matches(next(c for c in SAMPLE if c.first == "Chloé"), "chloe")),
        ("a_to_z starts with A", a_to_z(SAMPLE)[0][0] == "A" and all(c.first[0] == "A" for c in a_to_z(SAMPLE)[0][1])),
        ("a_to_z puts Chloé under C", any(c.first == "Chloé" for c in dict(a_to_z(SAMPLE))["C"])),
        ("parse_id", parse_id("12") == 12 and parse_id("new") is None and parse_id(None) is None),
        ("a good draft passes", validate(ok_draft) == {}),
        ("first name required", "first" in validate({**ok_draft, "first": " "})),
        ("bad phone caught", "phone" in validate({**ok_draft, "phone": "12ab"})),
        ("bad email caught", "email" in validate({**ok_draft, "email": "sam@"})),
        ("phone or email needed", "phone" in validate({**ok_draft, "phone": ""})),
        ("delete removes", deleted_ok),
        ("undo puts it back once, in place", store.contacts == SAMPLE),
    ]
    for name, ok in checks:
        print("PASS" if ok else "FAIL", name)
    print(f"{sum(ok for _, ok in checks)}/{len(checks)} passed")


if __name__ == "__main__":
    if "--test" in sys.argv:
        self_test()
    else:
        ft.run(main)
