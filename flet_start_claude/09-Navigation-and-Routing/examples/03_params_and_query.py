"""
Example 03 - Route Parameters and Query Strings
===============================================
A route can carry DATA, in two places:

    /clubs/robotics?sort=members&cat=Tech
           ───┬───  ────────────┬────────
      PATH PARAMETER      QUERY STRING
      which thing         how to show it (optional extras)

PATH PARAMETERS are declared in the route table with a colon:

    ft.Route(path="clubs/:club_id", component=ClubPage)

and read inside the component:

    club_id = ft.use_route_params()["club_id"]     # "robotics" - always a str

QUERY STRINGS are optional key=value pairs after a "?". Build them with
keyword arguments, and read them from page.query:

    page.navigate("/clubs", sort="members", cat="Tech")
    page.query.to_dict           # {"sort": "members", "cat": "Tech"}

Rules of thumb: the path says WHICH thing (a club); the query says HOW
to show it (sorting, filters, a search). A route with no query must
still work.

NEVER TRUST A ROUTE. Anyone can type /clubs/knitting or ?sort=banana.
ClubPage shows a friendly "no such club" screen, and the list falls back
to the default sort for a value it doesn't know.

THE TRAP (verified in Flet 1.1.4): go from /clubs/chess to
/clubs/robotics with "Next club". It's the SAME route, so the Router
keeps the same ClubPage component, and its use_state values carry over.
The two RSVP cards show it: tick "Going" on one club, press "Next club".
  * Without key: still ticked, on a club you never picked.
  * With key=club.id: a new club is a new component, so it starts fresh.

Run it (in a browser, watch the address bar):
    flet run --web examples/03_params_and_query.py
"""

import flet as ft
from clubs import CLUBS, find_club

SORTS = {"name": lambda c: c.name, "members": lambda c: -c.members}
CATEGORIES = sorted({c.category for c in CLUBS})


def go(route: str, **query):
    ft.context.page.navigate(route, **query)


def read_query() -> dict:
    """The query string, checked: unknown values fall back to defaults."""
    query = ft.context.page.query.to_dict
    sort = query.get("sort", "name")
    cat = query.get("cat")
    return {
        "sort": sort if sort in SORTS else "name",
        "cat": cat if cat in CATEGORIES else None,
    }


@ft.component
def ClubListPage():
    q = read_query()
    clubs = sorted((c for c in CLUBS if q["cat"] in (None, c.category)), key=SORTS[q["sort"]])

    def with_query(**changes):
        """The current query with some values changed; None removes one."""
        merged = {**q, **changes}
        return {k: v for k, v in merged.items() if v is not None and not (k == "sort" and v == "name")}

    return ft.Column(
        spacing=8,
        controls=[
            ft.Row(
                wrap=True,
                controls=[
                    ft.Text("Sort", color=ft.Colors.ON_SURFACE_VARIANT),
                    *[
                        ft.Chip(label=ft.Text(s), selected=q["sort"] == s, on_select=lambda e, s=s: go("/clubs", **with_query(sort=s)))
                        for s in SORTS
                    ],
                ],
            ),
            ft.Row(
                wrap=True,
                controls=[
                    ft.Text("Category", color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.Chip(label=ft.Text("All"), selected=q["cat"] is None, on_select=lambda e: go("/clubs", **with_query(cat=None))),
                    *[
                        ft.Chip(label=ft.Text(c), selected=q["cat"] == c, on_select=lambda e, c=c: go("/clubs", **with_query(cat=c)))
                        for c in CATEGORIES
                    ],
                ],
            ),
            *[
                ft.ListTile(
                    leading=ft.Icon(c.icon),
                    title=ft.Text(c.name),
                    subtitle=ft.Text(f"{c.category} · {c.members} members"),
                    trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                    on_click=lambda e, c=c: go(f"/clubs/{c.id}"),
                )
                for c in clubs
            ],
        ],
    )


@ft.component
def RsvpCard(club_name: str, title: str):
    """Local state, to show what happens to it when the route changes."""
    going, set_going = ft.use_state(False)
    return ft.Container(
        expand=True,
        padding=12,
        border_radius=12,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        content=ft.Column(
            spacing=4,
            controls=[
                ft.Text(title, size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Checkbox(label="Going", value=going, on_change=lambda e: set_going(e.control.value)),
                ft.Text(f"{'Going to' if going else 'Not going to'} {club_name}", size=12),
            ],
        ),
    )


@ft.component
def ClubPage():
    club_id = ft.use_route_params().get("club_id")
    club = find_club(club_id)
    if club is None:
        return ft.Column(
            controls=[
                ft.Icon(ft.Icons.SEARCH_OFF, size=48, color=ft.Colors.ERROR),
                ft.Text(f"No club called “{club_id}”", theme_style=ft.TextThemeStyle.TITLE_LARGE),
                ft.TextButton("All clubs", icon=ft.Icons.ARROW_BACK, on_click=lambda: go("/clubs")),
            ]
        )
    next_club = CLUBS[(CLUBS.index(club) + 1) % len(CLUBS)]
    return ft.Column(
        controls=[
            ft.Row([ft.Icon(club.icon, size=36, color=ft.Colors.PRIMARY), ft.Text(club.name, theme_style=ft.TextThemeStyle.HEADLINE_SMALL)]),
            ft.Text(club.about),
            ft.Text(f"Meets: {club.meets}", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    RsvpCard(club.name, "WITHOUT key"),
                    RsvpCard(club.name, "WITH key=club.id", key=club.id),
                ],
            ),
            ft.Row(
                [
                    ft.TextButton("All clubs", icon=ft.Icons.ARROW_BACK, on_click=lambda: go("/clubs")),
                    ft.FilledTonalButton(f"Next club: {next_club.name}", icon=ft.Icons.ARROW_FORWARD, on_click=lambda: go(f"/clubs/{next_club.id}")),
                ],
                wrap=True,
            ),
        ]
    )


@ft.component
def Layout():
    page = ft.context.page
    return ft.Column(
        expand=True,
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Container(
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                padding=ft.Padding.symmetric(horizontal=16, vertical=8),
                content=ft.Column(
                    spacing=2,
                    controls=[
                        ft.Text(f"route  {page.route}", weight=ft.FontWeight.BOLD, selectable=True),
                        ft.Text(f"params {ft.use_route_params()}   query {page.query.to_dict}", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Row(
                            wrap=True,
                            spacing=6,
                            controls=[
                                ft.OutlinedButton(r, on_click=lambda e, r=r: page.navigate(r))
                                for r in ["/clubs", "/clubs?sort=members", "/clubs/film", "/clubs/knitting", "/clubs?sort=banana"]
                            ],
                        ),
                    ],
                ),
            ),
            ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, controls=[ft.Container(padding=16, content=ft.use_route_outlet())]),
        ],
    )


ROUTES = [
    ft.Route(
        component=Layout,
        children=[
            ft.Route(index=True, component=ClubListPage),  # "/" shows the list too
            ft.Route(path="clubs", component=ClubListPage),
            ft.Route(path="clubs/:club_id", component=ClubPage),
        ],
    ),
]


@ft.component
def App():
    return ft.View(
        route="/",
        padding=0,
        appbar=ft.AppBar(title=ft.Text("Campus Clubs"), center_title=False),
        controls=[ft.Router(ROUTES)],
    )


def main(page: ft.Page):
    page.title = "Parameters and query strings"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
