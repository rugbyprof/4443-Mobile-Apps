"""
Example 05 - Tabs, Each With Its Own Stack
==========================================
Most phone apps combine the two ideas: TABS at the bottom, and a STACK
inside each tab. This one has three tabs, and the same club screen
opens inside any of them:

    Discover  /                 → /clubs/chess      (back: Discover)
    My clubs  /mine             → /mine/chess       (back: My clubs)
    Search    /search           → /search/chess     (back: Search)

    ROUTES = [
        ft.Route(path="/",      component=DiscoverView, children=[ft.Route(path="clubs/:club_id", component=ClubView)]),
        ft.Route(path="mine",   component=MineView,     children=[ft.Route(path=":club_id", component=ClubView)]),
        ft.Route(path="search", component=SearchView,   children=[ft.Route(path=":club_id", component=ClubView)]),
    ]

Each tab's root is a top-level route, so it sits alone at the bottom of
the stack (no back arrow). Every view shows the same TabBar, which works
out the selected tab from the route with is_route_active().

SHARING DATA BETWEEN SCREENS. A Router calls route components with NO
arguments, so screens can't receive props from App. Shared data goes in
an observable model, provided by CONTEXT around the Router (Module 05):

    ClubsContext(state, lambda: ft.Router(ROUTES, manage_views=True))

    state = ft.use_context(ClubsContext)     # in any screen

Here the model holds the clubs you've joined, the search text, and the
last route you saw in each tab. Try:
  * Join a club in Discover: My clubs and the badge update at once.
  * Type in Search, switch tabs, come back: the text is still there,
    because it's in the model, not in the Search screen.
  * Open a club in My clubs, switch to Discover, then back to My clubs:
    you're back on that club. Each tab REMEMBERS its stack. Tap the
    tab you're already on to jump to its root.

Run it:
    flet run examples/05_tabs_with_stacks.py
"""

from dataclasses import dataclass

import flet as ft
from clubs import CLUBS, find_club

TAB_ROOTS = ("/", "/mine", "/search")


@ft.observable
@dataclass
class ClubsState:
    joined: tuple = ("chess",)
    search: str = ""
    tab_routes: tuple = TAB_ROOTS  # the last route seen in each tab


ClubsContext = ft.create_context(None)


def go(route: str):
    ft.context.page.navigate(route)


def tab_of(location: str) -> int:
    for i, root in enumerate(TAB_ROOTS[1:], start=1):
        if location == root or location.startswith(root + "/"):
            return i
    return 0


@ft.component
def TabBar():
    state = ft.use_context(ClubsContext)
    location = ft.use_route_location()
    current = tab_of(location)

    def changed(e):
        new = e.control.selected_index
        routes = list(state.tab_routes)
        routes[current] = location  # remember where we were in this tab
        state.tab_routes = tuple(routes)
        go(TAB_ROOTS[new] if new == current else routes[new])

    return ft.NavigationBar(
        selected_index=current,
        on_change=changed,
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.EXPLORE_OUTLINED, selected_icon=ft.Icons.EXPLORE, label="Discover"),
            ft.NavigationBarDestination(
                icon=ft.Icon(ft.Icons.GROUPS_OUTLINED, badge=ft.Badge(label=str(len(state.joined)), label_visible=bool(state.joined))),
                selected_icon=ft.Icon(ft.Icons.GROUPS, badge=ft.Badge(label=str(len(state.joined)), label_visible=bool(state.joined))),
                label="My clubs",
            ),
            ft.NavigationBarDestination(icon=ft.Icons.SEARCH, label="Search"),
        ],
    )


def tab_view(title: str, controls: list) -> ft.View:
    return ft.View(
        route=ft.use_view_path(),
        appbar=ft.AppBar(title=ft.Text(title), center_title=False, bgcolor=ft.Colors.SURFACE_CONTAINER),
        navigation_bar=TabBar(),
        scroll=ft.ScrollMode.AUTO,
        controls=controls,
    )


def club_tile(club, base: str, joined: bool) -> ft.Control:
    return ft.ListTile(
        leading=ft.Icon(club.icon),
        title=ft.Text(club.name),
        subtitle=ft.Text(f"{club.category} · {club.members} members"),
        trailing=ft.Icon(ft.Icons.CHECK_CIRCLE, color=ft.Colors.PRIMARY) if joined else ft.Icon(ft.Icons.CHEVRON_RIGHT),
        on_click=lambda e: go(f"{base}/{club.id}"),
    )


# ---- tab roots ----
@ft.component
def DiscoverView():
    state = ft.use_context(ClubsContext)
    return tab_view("Discover", [club_tile(c, "/clubs", c.id in state.joined) for c in CLUBS])


@ft.component
def MineView():
    state = ft.use_context(ClubsContext)
    mine = [c for c in CLUBS if c.id in state.joined]
    if not mine:
        return tab_view("My clubs", [ft.Text("You haven't joined any clubs yet.", color=ft.Colors.ON_SURFACE_VARIANT)])
    return tab_view("My clubs", [club_tile(c, "/mine", True) for c in mine])


@ft.component
def SearchView():
    state = ft.use_context(ClubsContext)
    text = state.search.strip().lower()
    hits = [c for c in CLUBS if text and (text in c.name.lower() or text in c.about.lower())]

    def typed(e):
        state.search = e.control.value

    return tab_view(
        "Search",
        [
            ft.TextField(label="Search clubs", prefix_icon=ft.Icons.SEARCH, value=state.search, on_change=typed),
            *[club_tile(c, "/search", c.id in state.joined) for c in hits],
            ft.Text("No clubs match." if text and not hits else "", color=ft.Colors.ON_SURFACE_VARIANT),
        ],
    )


# ---- the screen every tab shares ----
@ft.component
def ClubView():
    state = ft.use_context(ClubsContext)
    club = find_club(ft.use_route_params().get("club_id"))
    if club is None:
        return tab_view("No such club", [ft.Text("That club doesn't exist.")])
    joined = club.id in state.joined

    def toggle():
        state.joined = tuple(j for j in state.joined if j != club.id) if joined else state.joined + (club.id,)

    return tab_view(
        club.name,
        [
            ft.Row([ft.Icon(club.icon, size=40, color=ft.Colors.PRIMARY), ft.Text(club.category, color=ft.Colors.ON_SURFACE_VARIANT)]),
            ft.Text(club.about),
            ft.Text(f"Meets: {club.meets}", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.FilledButton("Leave club", icon=ft.Icons.LOGOUT, on_click=toggle)
            if joined
            else ft.FilledButton("Join club", icon=ft.Icons.GROUP_ADD, on_click=toggle),
            ft.Text(f"(you are in the {['Discover', 'My clubs', 'Search'][tab_of(ft.use_route_location())]} tab's stack)", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ],
    )


ROUTES = [
    ft.Route(path="/", component=DiscoverView, children=[ft.Route(path="clubs/:club_id", component=ClubView)]),
    ft.Route(path="mine", component=MineView, children=[ft.Route(path=":club_id", component=ClubView)]),
    ft.Route(path="search", component=SearchView, children=[ft.Route(path=":club_id", component=ClubView)]),
]


@ft.component
def App(state: ClubsState):
    return ClubsContext(state, lambda: ft.Router(ROUTES, manage_views=True))


def main(page: ft.Page):
    page.title = "Tabs with stacks"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App, ClubsState())


if __name__ == "__main__":
    ft.run(main)
