"""
Example 01 - Routes by Hand
===========================
Module 08 switched screens with a number in state (`tab`). That works,
but nothing outside the app knows which screen you're on: you can't
bookmark it, share it, or press the browser's Back button.

A ROUTE is a path naming the screen, like a web address:

    /                   the home screen
    /clubs              the list of clubs
    /clubs/chess        one club

Every Flet page has one: `page.route`. Change it with
`page.navigate("/clubs")`, and Flet fires `page.on_route_change`. On the
web the route is the address in the browser's address bar, so Back,
Forward, bookmarks and typed addresses all work. On desktop there's no
address bar, but routes work the same way.

This example does routing BY HAND, so you can see the moving parts:

  1. `route` is state in App, starting from `page.route`.
  2. A use_effect subscribes to `page.on_route_change` once, and copies
     the new route into state, which re-renders App.
  3. `screen_for(route)` splits the path and picks a screen with if/elif.

Try it in a browser to see the address bar:
    flet run --web examples/01_routes_by_hand.py
Click around, then use the browser's Back and Forward buttons. Type an
address like /clubs/film or /clubs/knitting yourself.

Then look at `screen_for`. Two screens and it's already fiddly; with
twenty, and ids, and nested paths, it's a mess. Example 02 replaces it
with Flet's Router.

Run it:
    flet run examples/01_routes_by_hand.py
"""

import flet as ft
from clubs import CLUBS, find_club


def go(route: str):
    """Navigate. (page.navigate is the sync version of `await page.push_route`.)"""
    ft.context.page.navigate(route)


# ---- the screens: plain components, they know nothing about routes ----
@ft.component
def HomeScreen():
    return ft.Column(
        controls=[
            ft.Text("Welcome to Campus Clubs", theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            ft.Text("Find a club, see when it meets, and turn up.", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.FilledButton("Browse clubs", icon=ft.Icons.GROUPS, on_click=lambda: go("/clubs")),
        ]
    )


@ft.component
def ClubsScreen():
    return ft.Column(
        spacing=0,
        controls=[
            ft.ListTile(
                leading=ft.Icon(club.icon),
                title=ft.Text(club.name),
                subtitle=ft.Text(club.category),
                trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                on_click=lambda e, c=club: go(f"/clubs/{c.id}"),
            )
            for club in CLUBS
        ],
    )


@ft.component
def ClubScreen(club_id: str):
    club = find_club(club_id)
    if club is None:  # the route named a club that doesn't exist
        return NotFoundScreen(f"/clubs/{club_id}")
    return ft.Column(
        controls=[
            ft.Row([ft.Icon(club.icon, size=36, color=ft.Colors.PRIMARY), ft.Text(club.name, theme_style=ft.TextThemeStyle.HEADLINE_SMALL)]),
            ft.Text(club.about),
            ft.Text(f"Meets: {club.meets}", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.TextButton("All clubs", icon=ft.Icons.ARROW_BACK, on_click=lambda: go("/clubs")),
        ]
    )


@ft.component
def NotFoundScreen(route: str):
    return ft.Column(
        controls=[
            ft.Icon(ft.Icons.EXPLORE_OFF, size=48, color=ft.Colors.ERROR),
            ft.Text("Page not found", theme_style=ft.TextThemeStyle.TITLE_LARGE),
            ft.Text(f"Nothing lives at {route}", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.TextButton("Go home", on_click=lambda: go("/")),
        ]
    )


# ---- routing by hand ----
def screen_for(route: str):
    """Pick the screen for a route. This is the part a Router does for you."""
    path = route.split("?")[0]                    # ignore any ?query
    parts = [p for p in path.split("/") if p]     # "/clubs/chess" -> ["clubs", "chess"]
    if parts == []:
        return HomeScreen()
    if parts == ["clubs"]:
        return ClubsScreen()
    if len(parts) == 2 and parts[0] == "clubs":
        return ClubScreen(parts[1])
    return NotFoundScreen(route)


@ft.component
def RouteBar(route: str, visited: tuple):
    """Shows the route, a few shortcuts, and where you've been."""
    shortcuts = ["/", "/clubs", "/clubs/film", "/clubs/knitting", "/oops"]
    return ft.Container(
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        padding=12,
        content=ft.Column(
            spacing=6,
            controls=[
                ft.Row([ft.Text("route", color=ft.Colors.ON_SURFACE_VARIANT), ft.Text(route, weight=ft.FontWeight.BOLD, selectable=True)]),
                ft.Row(
                    wrap=True,
                    spacing=6,
                    controls=[ft.OutlinedButton(r, on_click=lambda e, r=r: go(r)) for r in shortcuts],
                ),
                ft.Text("visited: " + "  →  ".join(visited), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ],
        ),
    )


@ft.component
def App():
    page = ft.context.page
    route, set_route = ft.use_state(page.route or "/")
    visited, set_visited = ft.use_state((page.route or "/",))

    def subscribe():
        def changed(e: ft.RouteChangeEvent):
            set_route(e.route)
            set_visited(lambda v: (v + (e.route,))[-5:])  # keep the last 5

        page.on_route_change = changed

    ft.use_effect(subscribe, dependencies=[])  # [] = once, after the first render

    return ft.View(
        route="/",
        padding=0,
        appbar=ft.AppBar(title=ft.Text("Campus Clubs"), center_title=False),
        controls=[
            RouteBar(route, visited),
            ft.Container(padding=16, expand=True, content=screen_for(route)),
        ],
    )


def main(page: ft.Page):
    page.title = "Routes by hand"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
