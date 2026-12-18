"""
Example 02 - The Router
=======================
Example 01's if/elif chain, replaced by a ROUTE TABLE:

    ROUTES = [
        ft.Route(component=Layout, children=[          # wraps every page
            ft.Route(index=True, component=HomePage),  # /
            ft.Route(path="clubs", component=ClubsPage),
            ft.Route(path="about", component=AboutPage),
        ]),
    ]

    ft.Router(ROUTES, not_found=NotFoundPage)

`ft.Router` is a component that comes with Flet (1.1+). It listens to
page.on_route_change for you (exactly what Example 01 did by hand),
matches the route against the table, and renders the matching
component. You navigate the same way: `page.navigate("/clubs")`.

  * `index=True` matches the parent's path exactly: here, "/".
  * `path="clubs"` matches "/clubs". Paths in children are RELATIVE to
    their parent, so no leading slash.
  * A route with NO path and children is a LAYOUT: it matches whatever
    its children match, and draws the parts every page shares (here, the
    navigation links). It puts the matched child where it calls
    `ft.use_route_outlet()`.
  * `not_found` is drawn when nothing matches.

Inside the Router, components can ask about the route:

    ft.use_route_location()          "/clubs"
    ft.is_route_active("/clubs")     True on /clubs AND /clubs/anything

The navigation links use is_route_active to highlight the current page.
(They must be INSIDE the Router to ask; that's one job of the layout.)

Try it in a browser, with Back, Forward and typed addresses:
    flet run --web examples/02_router.py

Run it:
    flet run examples/02_router.py
"""

import flet as ft
from clubs import CLUBS


def go(route: str):
    ft.context.page.navigate(route)


# ---- pages: plain components again ----
@ft.component
def HomePage():
    return ft.Column(
        controls=[
            ft.Text("Welcome to Campus Clubs", theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            ft.Text(f"{len(CLUBS)} clubs, {sum(c.members for c in CLUBS)} members.", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.FilledButton("Browse clubs", icon=ft.Icons.GROUPS, on_click=lambda: go("/clubs")),
        ]
    )


@ft.component
def ClubsPage():
    return ft.Column(
        spacing=0,
        controls=[
            ft.ListTile(leading=ft.Icon(c.icon), title=ft.Text(c.name), subtitle=ft.Text(f"{c.category} · {c.members} members"))
            for c in CLUBS
        ],
    )


@ft.component
def AboutPage():
    return ft.Column(
        controls=[
            ft.Text("About", theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            ft.Text("Campus Clubs is run by the student union. Clubs update their own pages."),
            ft.Text(f"You are at {ft.use_route_location()}", color=ft.Colors.ON_SURFACE_VARIANT),
        ]
    )


@ft.component
def NotFoundPage():
    return ft.Container(
        padding=16,
        content=ft.Column(
            controls=[
                ft.Icon(ft.Icons.EXPLORE_OFF, size=48, color=ft.Colors.ERROR),
                ft.Text("Page not found", theme_style=ft.TextThemeStyle.TITLE_LARGE),
                ft.Text(f"Nothing lives at {ft.context.page.route}", color=ft.Colors.ON_SURFACE_VARIANT),
                ft.TextButton("Go home", on_click=lambda: go("/")),
            ]
        ),
    )


# ---- the layout: shared by every page ----
LINKS = [("/", "Home", ft.Icons.HOME), ("/clubs", "Clubs", ft.Icons.GROUPS), ("/about", "About", ft.Icons.INFO)]


@ft.component
def NavLink(path: str, label: str, icon: ft.IconData):
    active = ft.is_route_active(path)  # "/" only matches exactly; others match their sub-paths too
    return ft.TextButton(
        label,
        icon=icon,
        on_click=lambda: go(path),
        style=ft.ButtonStyle(
            bgcolor=ft.Colors.SECONDARY_CONTAINER if active else None,
            color=ft.Colors.ON_SECONDARY_CONTAINER if active else ft.Colors.ON_SURFACE_VARIANT,
        ),
    )


@ft.component
def Layout():
    page_content = ft.use_route_outlet()  # whichever child route matched
    return ft.Column(
        expand=True,
        spacing=0,
        controls=[
            ft.Container(
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                padding=ft.Padding.symmetric(horizontal=8, vertical=6),
                content=ft.Row([NavLink(*link) for link in LINKS], spacing=4),
            ),
            ft.Container(padding=16, expand=True, content=page_content),
        ],
    )


ROUTES = [
    ft.Route(
        component=Layout,
        children=[
            ft.Route(index=True, component=HomePage),
            ft.Route(path="clubs", component=ClubsPage),
            ft.Route(path="about", component=AboutPage),
        ],
    ),
]


@ft.component
def App():
    return ft.View(
        route="/",
        padding=0,
        appbar=ft.AppBar(title=ft.Text("Campus Clubs"), center_title=False),
        controls=[ft.Router(ROUTES, not_found=NotFoundPage)],
    )


def main(page: ft.Page):
    page.title = "The Router"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
