"""
Example 04 - The View Stack
===========================
On a phone, opening a screen slides it in ON TOP of the last one, with a
back arrow. Underneath is a STACK of views:

    /clubs/chess/events/2     ← on top: what you see
    /clubs/chess
    /clubs
    /                          ← at the bottom

With `manage_views=True`, the Router builds that stack for you, one
ft.View per level of the route. Each route component returns a whole
View (with its own app bar), and App goes to page.render_views():

    ft.Router(ROUTES, manage_views=True)

    @ft.component
    def ClubsView():
        return ft.View(route=ft.use_view_path(), appbar=..., controls=[...])

You get, for free:
  * the app bar's back arrow on every view above the first
  * Android's back button / back gesture, and iOS swipe-back
  * pressing back navigates to the view underneath (the Router handles
    page.on_view_pop)

THE STACK FOLLOWS THE ROUTE TABLE, NOT YOUR HISTORY. A view sits on top
of its PARENT ROUTE. Two consequences, both shown here:

  1. DEEP LINKS build the whole stack. "Jump to the blitz tournament"
     opens /clubs/chess/events/2 straight from Home, and its back arrow
     goes to /clubs/chess, a screen you never visited. Press the
     BROWSER's Back on the event instead, and you return to Home, where
     you were. The app bar's arrow goes UP the route table; the browser
     goes BACK through history. (Each arrow press is a navigation too,
     so it adds an entry to the browser's history.)
  2. "/about" is a child of "/", so it gets a back arrow. "/help" is a
     top-level route with no parent: it's alone in the stack, with no
     back arrow. Use that for screens that replace everything, like a
     login screen.

Run it:
    flet run examples/04_view_stack.py
In a browser, also try typing /clubs/film/events/2 in the address bar:
    flet run --web examples/04_view_stack.py
"""

import flet as ft
from clubs import CLUBS, find_club, find_event


def go(route: str):
    ft.context.page.navigate(route)


def app_bar(title: str) -> ft.AppBar:
    return ft.AppBar(title=ft.Text(title), center_title=False, bgcolor=ft.Colors.SURFACE_CONTAINER)


@ft.component
def Where():
    """A footer on every view: which view this is, and the route right now."""
    return ft.Container(
        margin=ft.Margin.only(top=16),
        padding=10,
        border_radius=8,
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
        content=ft.Text(
            f"this view: {ft.use_view_path()}\nroute now: {ft.use_route_location()}",
            size=12,
            color=ft.Colors.ON_SURFACE_VARIANT,
            selectable=True,
        ),
    )


def view(title: str, *controls) -> ft.View:
    return ft.View(
        route=ft.use_view_path(),  # unique per level: the Router uses it to tell views apart
        appbar=app_bar(title),
        scroll=ft.ScrollMode.AUTO,
        controls=[*controls, Where()],
    )


# ---- one component per route; each returns a whole View ----
@ft.component
def HomeView():
    return view(
        "Campus Clubs",
        ft.FilledButton("Browse clubs", icon=ft.Icons.GROUPS, on_click=lambda: go("/clubs")),
        ft.Text("Deep links: open a screen several levels down, directly", weight=ft.FontWeight.BOLD),
        ft.OutlinedButton("Jump to the blitz tournament", icon=ft.Icons.BOLT, on_click=lambda: go("/clubs/chess/events/2")),
        ft.OutlinedButton("Jump to a missing event", icon=ft.Icons.HELP_OUTLINE, on_click=lambda: go("/clubs/film/events/9")),
        ft.Text("Parents", weight=ft.FontWeight.BOLD),
        ft.Row(
            wrap=True,
            controls=[
                ft.OutlinedButton("/about (child of /)", on_click=lambda: go("/about")),
                ft.OutlinedButton("/help (top level)", on_click=lambda: go("/help")),
            ],
        ),
    )


@ft.component
def ClubsView():
    return view(
        "Clubs",
        *[
            ft.ListTile(
                leading=ft.Icon(c.icon),
                title=ft.Text(c.name),
                subtitle=ft.Text(f"{len(c.events)} upcoming events"),
                trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                on_click=lambda e, c=c: go(f"/clubs/{c.id}"),
            )
            for c in CLUBS
        ],
    )


@ft.component
def ClubView():
    club = find_club(ft.use_route_params().get("club_id"))
    if club is None:
        return view("No such club", ft.Text("That club doesn't exist."))
    return view(
        club.name,
        ft.Text(club.about),
        ft.Text(f"Meets: {club.meets}", color=ft.Colors.ON_SURFACE_VARIANT),
        ft.Text("Upcoming", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        *[
            ft.ListTile(
                leading=ft.Icon(ft.Icons.EVENT),
                title=ft.Text(e.title),
                subtitle=ft.Text(e.when),
                on_click=lambda _, e=e: go(f"/clubs/{club.id}/events/{e.id}"),
            )
            for e in club.events
        ],
    )


@ft.component
def EventView():
    params = ft.use_route_params()  # params from EVERY level: club_id and event_id
    club = find_club(params.get("club_id"))
    event = find_event(club, params.get("event_id"))
    if event is None:
        return view("No such event", ft.Text(f"{club.name if club else 'That club'} has no event {params.get('event_id')}."))
    return view(
        event.title,
        ft.ListTile(leading=ft.Icon(club.icon), title=ft.Text(club.name)),
        ft.ListTile(leading=ft.Icon(ft.Icons.SCHEDULE), title=ft.Text(event.when)),
        ft.ListTile(leading=ft.Icon(ft.Icons.PLACE), title=ft.Text(event.where)),
    )


@ft.component
def AboutView():
    return view("About", ft.Text("A child of “/”, so Home is underneath it: there's a back arrow."))


@ft.component
def HelpView():
    return view(
        "Help",
        ft.Text("A top-level route with no parent: alone in the stack, so no back arrow."),
        ft.FilledTonalButton("Home", icon=ft.Icons.HOME, on_click=lambda: go("/")),
    )


ROUTES = [
    ft.Route(path="/", component=HomeView, children=[
        ft.Route(path="clubs", component=ClubsView, children=[
            ft.Route(path=":club_id", component=ClubView, children=[
                ft.Route(path="events/:event_id", component=EventView),
            ]),
        ]),
        ft.Route(path="about", component=AboutView),
    ]),
    ft.Route(path="help", component=HelpView),
]


@ft.component
def NotFound():
    return ft.Column(
        controls=[
            ft.Text(f"Nothing lives at {ft.context.page.route}", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
            ft.TextButton("Go home", on_click=lambda: go("/")),
        ]
    )


@ft.component
def App():
    return ft.Router(ROUTES, not_found=NotFound, manage_views=True)


def main(page: ft.Page):
    page.title = "The view stack"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)  # render_VIEWS: the Router returns a list of Views


if __name__ == "__main__":
    ft.run(main)
