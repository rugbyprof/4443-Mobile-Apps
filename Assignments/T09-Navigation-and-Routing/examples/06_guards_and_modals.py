"""
Example 06 - Guards, Modals and Unsaved Changes
===============================================
Three things real apps need on top of plain routes.

1. A GUARD: some screens need you signed in. AccountView checks, and if
   nobody is signed in it sends you to the login screen, remembering
   where you were going in the query string:

       /account   →   /login?next=/account   →  (sign in)  →  /account

   The check is a CUSTOM HOOK, `use_require_login()`: an ordinary
   function that calls hooks (use_context, use_effect). Navigating is a
   side effect, so it happens in use_effect, never during render.

   Never send people to just any `next`: someone could share a link
   like /login?next=https://evil.example. `safe_next()` only allows paths
   inside this app.

2. A MODAL ROUTE: /suggest slides up from the bottom with a ✕ instead of
   a back arrow. Two parts:
       ft.Route(path="suggest", component=SuggestView, modal=True)
       ft.View(..., fullscreen_dialog=True)
   It's a child of "/", so closing it always returns to Home.

3. UNSAVED CHANGES: edit your bio, then press the back arrow. The view
   says it can't simply be popped (`can_pop=False` while there are
   changes), so Flet asks it first, through `on_confirm_pop`:

       async def asked(e):
           set_asking(True)                    # show our own dialog
           await e.control.confirm_pop(False)  # and stay, for now

   "Discard" then navigates away. Why not ask inside on_confirm_pop and
   wait for the answer? Flet only waits a short time for confirm_pop,
   then cancels the pop anyway; answering at once and showing our own
   dialog avoids racing that timeout.
   The browser's own Back button changes the route directly and skips
   this check: keep drafts somewhere safe if that matters.

Run it:
    flet run examples/06_guards_and_modals.py
"""

from dataclasses import dataclass

import flet as ft

# ---------------------------------------------------------------------------
# The model: who is signed in, and their profile
# ---------------------------------------------------------------------------


@ft.observable
@dataclass
class Session:
    user: str | None = None
    bio: str = "Second-year CS student. Chess, hiking, bad puns."
    suggestions: tuple = ()


SessionContext = ft.create_context(None)


def go(route: str, **query):
    ft.context.page.navigate(route, **query)


def safe_next(value: str | None, default: str = "/") -> str:
    """Only paths inside this app: "/account" yes; "//evil.example",
    "https://evil.example" or "account" no."""
    if not value or not value.startswith("/") or value.startswith("//") or "://" in value or "\\" in value:
        return default
    return value


def use_require_login() -> str | None:
    """A custom hook: the signed-in user, or None after sending them to log in."""
    session = ft.use_context(SessionContext)
    location = ft.use_route_location()

    def check():
        if session.user is None:
            go("/login", next=location)

    ft.use_effect(check, dependencies=[session.user])
    return session.user


def app_bar(title: str, actions=None) -> ft.AppBar:
    return ft.AppBar(title=ft.Text(title), center_title=False, bgcolor=ft.Colors.SURFACE_CONTAINER, actions=actions)


# ---------------------------------------------------------------------------
# Screens
# ---------------------------------------------------------------------------


@ft.component
def HomeView():
    session = ft.use_context(SessionContext)
    who = f"Signed in as {session.user}" if session.user else "Not signed in"
    return ft.View(
        route=ft.use_view_path(),
        appbar=app_bar("Campus Clubs", [ft.Container(padding=ft.Padding.only(right=16), content=ft.Text(who, size=12))]),
        controls=[
            ft.Text("1. A guarded screen", weight=ft.FontWeight.BOLD),
            ft.FilledButton("My account", icon=ft.Icons.PERSON, on_click=lambda: go("/account")),
            ft.Text("2. A modal route", weight=ft.FontWeight.BOLD),
            ft.FilledTonalButton("Suggest a club", icon=ft.Icons.ADD, on_click=lambda: go("/suggest")),
            *[ft.Text(f"• suggested: {s}", color=ft.Colors.ON_SURFACE_VARIANT) for s in session.suggestions],
            ft.Text("3. Unsaved changes: My account → Edit bio", weight=ft.FontWeight.BOLD),
            ft.Text("A bad link, safely ignored:", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.OutlinedButton("/login?next=https://evil.example", on_click=lambda: go("/login", next="https://evil.example")),
        ],
    )


@ft.component
def LoginView():
    session = ft.use_context(SessionContext)
    name, set_name = ft.use_state("")
    target = safe_next(ft.context.page.query.to_dict.get("next"))

    def sign_in():
        session.user = name.strip() or "student"
        go(target)

    return ft.View(
        route=ft.use_view_path(),
        appbar=app_bar("Sign in"),
        controls=[
            ft.Text(f"After signing in you'll go to {target}", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.TextField(label="Name", value=name, on_change=lambda e: set_name(e.control.value), on_submit=lambda e: sign_in(), autofocus=True),
            ft.FilledButton("Sign in", icon=ft.Icons.LOGIN, on_click=sign_in),
            ft.TextButton("Cancel", on_click=lambda: go("/")),
        ],
    )


@ft.component
def AccountView():
    session = ft.use_context(SessionContext)
    user = use_require_login()
    if user is None:
        return ft.View(route=ft.use_view_path(), appbar=app_bar("My account"), controls=[ft.ProgressRing()])

    def sign_out():
        session.user = None
        go("/")

    return ft.View(
        route=ft.use_view_path(),
        appbar=app_bar("My account"),
        controls=[
            ft.ListTile(leading=ft.CircleAvatar(content=ft.Text(user[0].upper())), title=ft.Text(user), subtitle=ft.Text(session.bio)),
            ft.FilledTonalButton("Edit bio", icon=ft.Icons.EDIT, on_click=lambda: go("/account/edit")),
            ft.TextButton("Sign out", icon=ft.Icons.LOGOUT, on_click=sign_out),
        ],
    )


@ft.component
def EditBioView():
    session = ft.use_context(SessionContext)
    draft, set_draft = ft.use_state(session.bio)
    asking, set_asking = ft.use_state(False)
    dirty = draft != session.bio

    async def asked(e):  # back was pressed while dirty
        set_asking(True)
        await e.control.confirm_pop(False)

    def discard():
        set_asking(False)
        go("/account")

    def save():
        session.bio = draft
        go("/account")

    ft.use_dialog(
        ft.AlertDialog(
            title=ft.Text("Discard your changes?"),
            on_dismiss=lambda e: set_asking(False),  # tapped outside it: keep state in step
            content=ft.Text("Your new bio hasn't been saved."),
            actions=[
                ft.TextButton("Keep editing", on_click=lambda: set_asking(False)),
                ft.TextButton("Discard", on_click=discard),
            ],
        )
        if asking
        else None
    )

    return ft.View(
        route=ft.use_view_path(),
        appbar=app_bar("Edit bio"),
        can_pop=not dirty,
        on_confirm_pop=asked,
        controls=[
            ft.TextField(label="Bio", value=draft, multiline=True, min_lines=3, on_change=lambda e: set_draft(e.control.value)),
            ft.Text("Unsaved changes" if dirty else "No changes", color=ft.Colors.TERTIARY if dirty else ft.Colors.ON_SURFACE_VARIANT),
            ft.FilledButton("Save", icon=ft.Icons.SAVE, disabled=not dirty, on_click=save),
        ],
    )


@ft.component
def SuggestView():
    session = ft.use_context(SessionContext)
    name, set_name = ft.use_state("")

    def send():
        if name.strip():
            session.suggestions = session.suggestions + (name.strip(),)
        go("/")

    return ft.View(
        route=ft.use_view_path(),
        fullscreen_dialog=True,  # slide up, with a ✕
        appbar=app_bar("Suggest a club"),
        controls=[
            ft.TextField(label="Club name", value=name, on_change=lambda e: set_name(e.control.value)),
            ft.FilledButton("Send", icon=ft.Icons.SEND, disabled=not name.strip(), on_click=send),
        ],
    )


ROUTES = [
    ft.Route(path="/", component=HomeView, children=[
        ft.Route(path="account", component=AccountView, children=[
            ft.Route(path="edit", component=EditBioView),
        ]),
        ft.Route(path="suggest", component=SuggestView, modal=True),
    ]),
    ft.Route(path="login", component=LoginView),  # top level: alone, no back arrow
]


@ft.component
def App(session: Session):
    return SessionContext(session, lambda: ft.Router(ROUTES, manage_views=True))


def main(page: ft.Page):
    page.title = "Guards and modals"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App, Session())


if __name__ == "__main__":
    if "--test" in __import__("sys").argv:
        for value, expected in [("/account", "/account"), (None, "/"), ("", "/"), ("account", "/"),
                                ("//evil.example", "/"), ("https://evil.example", "/"), ("/a?b=1", "/a?b=1"), ("/\\evil", "/")]:
            print(("PASS  " if safe_next(value) == expected else "FAIL  ") + f"safe_next({value!r}) == {expected!r}")
    else:
        ft.run(main)
