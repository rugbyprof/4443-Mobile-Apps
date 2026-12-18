"""
Example 07 - Campus Events: a Multi-Screen App (practical application)
======================================================================
Browse campus events, book tickets, and show them at the door. Every
idea from this module, in one app:

    Events    /                          the list (?cat=Music filters it)
              /events/:event_id          an event              (stack)
              /events/:event_id/book     book tickets          (modal, needs sign-in)
    Tickets   /tickets                   your tickets          (needs sign-in)
              /tickets/:ticket_id        one ticket, to show at the door
    Profile   /profile                   sign in / out
              /login?next=...            alone in the stack
    anything else                        a "not found" screen

  * The route table is the map of the app: read ROUTES first.
  * Three tabs, each with its own stack, and each remembers where you
    were (Example 05).
  * Path parameters pick the event or ticket; a query string filters the
    list (Example 03). Unknown ids get a friendly screen.
  * Booking is a MODAL route under the event, so closing it returns to
    that event (Example 06). It needs you signed in: the guard sends you
    to /login?next=/events/3/book and brings you back.
  * Shared data (who's signed in, your tickets, seats left) lives in an
    observable Store, provided by context around the Router.

Try a deep link in the browser, e.g. /events/jazz/book or /tickets:
    flet run --web examples/07_multi_screen_app.py

Run it:
    flet run examples/07_multi_screen_app.py
"""

from dataclasses import dataclass

import flet as ft

# ===========================================================================
# Data
# ===========================================================================


@dataclass(frozen=True)
class Event:
    id: str
    title: str
    category: str
    icon: ft.IconData
    when: str
    where: str
    price: int  # whole dollars; 0 = free
    capacity: int
    about: str


EVENTS = [
    Event("jazz", "Jazz on the Lawn", "Music", ft.Icons.MUSIC_NOTE, "Fri 24 Jan, 18:00", "Main lawn", 5, 120,
          "The university big band plays standards as the sun goes down. Bring a blanket."),
    Event("quiz", "Pub Quiz", "Social", ft.Icons.QUIZ, "Wed 29 Jan, 19:30", "Student bar", 0, 60,
          "Teams of up to six. Rounds on science, film, sport and the campus itself."),
    Event("hack", "Weekend Hackathon", "Tech", ft.Icons.CODE, "Sat 1 Feb, 09:00", "Bolin 220", 0, 40,
          "24 hours, one theme, pizza at midnight. Beginners very welcome."),
    Event("choir", "Winter Choir Concert", "Music", ft.Icons.QUEUE_MUSIC, "Sun 2 Feb, 15:00", "Chapel", 8, 200,
          "Seasonal music from the university choir and guest soloists."),
    Event("talk", "Careers in Games", "Tech", ft.Icons.SPORTS_ESPORTS, "Tue 4 Feb, 12:00", "Lecture hall B", 0, 150,
          "Three alumni on how they got into games, and what they wish they'd known."),
    Event("salsa", "Salsa Night", "Social", ft.Icons.NIGHTLIFE, "Thu 6 Feb, 20:00", "Gym", 3, 4,
          "A short lesson, then dancing. No partner needed. Very few places left!"),
]
EVENTS_BY_ID = {e.id: e for e in EVENTS}
CATEGORIES = sorted({e.category for e in EVENTS})
MAX_PER_BOOKING = 4


@dataclass(frozen=True)
class Ticket:
    id: str
    event_id: str
    quantity: int
    holder: str


@ft.observable
@dataclass
class Store:
    user: str | None = None
    tickets: tuple = ()
    tab_routes: tuple = ("/", "/tickets", "/profile")  # last route seen in each tab

    def seats_left(self, event: Event) -> int:
        return event.capacity - sum(t.quantity for t in self.tickets if t.event_id == event.id)

    def book(self, event: Event, quantity: int) -> Ticket:
        ticket = Ticket(f"{event.id}-{len(self.tickets) + 1:03d}", event.id, quantity, self.user or "guest")
        self.tickets = self.tickets + (ticket,)
        return ticket

    def ticket(self, ticket_id: str | None) -> Ticket | None:
        return next((t for t in self.tickets if t.id == ticket_id), None)


StoreContext = ft.create_context(None)


def money(dollars: int) -> str:
    return "Free" if dollars == 0 else f"${dollars}"


# ===========================================================================
# Navigation helpers
# ===========================================================================

TAB_ROOTS = ("/", "/tickets", "/profile")


def go(route: str, **query):
    ft.context.page.navigate(route, **query)


def tab_of(location: str) -> int:
    for i, root in enumerate(TAB_ROOTS[1:], start=1):
        if location == root or location.startswith(root + "/"):
            return i
    return 0


def safe_next(value: str | None, default: str = "/") -> str:
    if not value or not value.startswith("/") or value.startswith("//") or "://" in value or "\\" in value:
        return default
    return value


def use_require_login() -> str | None:
    """The signed-in user, or None after sending them to sign in (Example 06)."""
    store = ft.use_context(StoreContext)
    location = ft.use_route_location()

    def check():
        if store.user is None:
            go("/login", next=location)

    ft.use_effect(check, dependencies=[store.user])
    return store.user


@ft.component
def TabBar():
    store = ft.use_context(StoreContext)
    location = ft.use_route_location()
    current = tab_of(location)
    count = len(store.tickets)

    def changed(e):
        new = e.control.selected_index
        routes = list(store.tab_routes)
        routes[current] = location
        store.tab_routes = tuple(routes)
        go(TAB_ROOTS[new] if new == current else routes[new])

    def badge_icon(icon):
        return ft.Icon(icon, badge=ft.Badge(label=str(count), label_visible=count > 0))

    return ft.NavigationBar(
        selected_index=current,
        on_change=changed,
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.EVENT_OUTLINED, selected_icon=ft.Icons.EVENT, label="Events"),
            ft.NavigationBarDestination(icon=badge_icon(ft.Icons.CONFIRMATION_NUMBER_OUTLINED), selected_icon=badge_icon(ft.Icons.CONFIRMATION_NUMBER), label="Tickets"),
            ft.NavigationBarDestination(icon=ft.Icons.PERSON_OUTLINE, selected_icon=ft.Icons.PERSON, label="Profile"),
        ],
    )


def screen(title: str, controls: list, tabs: bool = True, **view_args) -> ft.View:
    """Every route's View: same app bar style, the tab bar unless told not to."""
    return ft.View(
        route=ft.use_view_path(),
        appbar=ft.AppBar(title=ft.Text(title), center_title=False, bgcolor=ft.Colors.SURFACE_CONTAINER),
        navigation_bar=TabBar() if tabs else None,
        scroll=ft.ScrollMode.AUTO,
        controls=controls,
        **view_args,
    )


def missing(what: str, back_label: str, back_route: str) -> list:
    return [
        ft.Icon(ft.Icons.SEARCH_OFF, size=48, color=ft.Colors.ERROR),
        ft.Text(what, theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.TextButton(back_label, icon=ft.Icons.ARROW_BACK, on_click=lambda: go(back_route)),
    ]


def info_row(icon: ft.IconData, text: str) -> ft.Control:
    return ft.Row([ft.Icon(icon, size=18, color=ft.Colors.ON_SURFACE_VARIANT), ft.Text(text)], spacing=8)


# ===========================================================================
# Events tab
# ===========================================================================


@ft.component
def EventsView():
    store = ft.use_context(StoreContext)
    cat = ft.context.page.query.to_dict.get("cat")
    cat = cat if cat in CATEGORIES else None
    shown = [e for e in EVENTS if cat in (None, e.category)]

    def tile(e: Event) -> ft.Control:
        left = store.seats_left(e)
        return ft.ListTile(
            leading=ft.Icon(e.icon, color=ft.Colors.PRIMARY),
            title=ft.Text(e.title),
            subtitle=ft.Text(f"{e.when} · {money(e.price)}" + (" · sold out" if left <= 0 else f" · {left} left" if left <= 10 else "")),
            trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
            on_click=lambda _: go(f"/events/{e.id}"),
        )

    chips = [ft.Chip(label=ft.Text("All"), selected=cat is None, on_select=lambda e: go("/"))] + [
        ft.Chip(label=ft.Text(c), selected=cat == c, on_select=lambda e, c=c: go("/", cat=c)) for c in CATEGORIES
    ]
    return screen("Campus Events", [ft.Row(chips, wrap=True), *[tile(e) for e in shown]])


@ft.component
def EventView():
    store = ft.use_context(StoreContext)
    event = EVENTS_BY_ID.get(ft.use_route_params().get("event_id"))
    if event is None:
        return screen("Not found", missing("There's no such event.", "All events", "/"))
    left = store.seats_left(event)
    mine = sum(t.quantity for t in store.tickets if t.event_id == event.id)
    return screen(
        event.title,
        [
            ft.Container(
                height=140,
                border_radius=16,
                bgcolor=ft.Colors.PRIMARY_CONTAINER,
                alignment=ft.Alignment.CENTER,
                content=ft.Icon(event.icon, size=64, color=ft.Colors.ON_PRIMARY_CONTAINER),
            ),
            info_row(ft.Icons.SCHEDULE, event.when),
            info_row(ft.Icons.PLACE, event.where),
            info_row(ft.Icons.SELL, money(event.price)),
            info_row(ft.Icons.EVENT_SEAT, "Sold out" if left <= 0 else f"{left} of {event.capacity} places left"),
            ft.Text(event.about),
            *([ft.Text(f"You have {mine} ticket{'s' if mine != 1 else ''} for this.", color=ft.Colors.PRIMARY)] if mine else []),
            ft.FilledButton(
                "Book tickets",
                icon=ft.Icons.CONFIRMATION_NUMBER,
                disabled=left <= 0,
                on_click=lambda: go(f"/events/{event.id}/book"),
            ),
        ],
    )


@ft.component
def BookView():
    store = ft.use_context(StoreContext)
    user = use_require_login()
    event = EVENTS_BY_ID.get(ft.use_route_params().get("event_id"))
    quantity, set_quantity = ft.use_state(1)
    if event is None:
        return screen("Not found", missing("There's no such event.", "All events", "/"), tabs=False, fullscreen_dialog=True)
    if user is None:
        return screen("Book tickets", [ft.ProgressRing()], tabs=False, fullscreen_dialog=True)

    most = min(MAX_PER_BOOKING, store.seats_left(event))
    if most <= 0:
        return screen("Sold out", [ft.Text("Sorry, there are no places left.")], tabs=False, fullscreen_dialog=True)
    quantity = min(quantity, most)  # seats may have gone since we opened

    def confirm():
        ticket = store.book(event, quantity)
        go(f"/tickets/{ticket.id}")

    return screen(
        "Book tickets",
        [
            ft.Text(event.title, theme_style=ft.TextThemeStyle.TITLE_LARGE),
            ft.Text(f"{event.when} · {event.where}", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Row(
                [
                    ft.Text("Tickets"),
                    ft.IconButton(ft.Icons.REMOVE, tooltip="Fewer", disabled=quantity <= 1, on_click=lambda: set_quantity(quantity - 1)),
                    ft.Text(str(quantity), theme_style=ft.TextThemeStyle.TITLE_LARGE),
                    ft.IconButton(ft.Icons.ADD, tooltip="More", disabled=quantity >= most, on_click=lambda: set_quantity(quantity + 1)),
                ]
            ),
            ft.Text(f"Up to {most} per booking", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(f"Total: {money(event.price * quantity)}", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
            ft.Text(f"Booking as {user}", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.FilledButton("Confirm booking", icon=ft.Icons.CHECK, on_click=confirm),
        ],
        tabs=False,
        fullscreen_dialog=True,  # slides up, with a ✕
    )


# ===========================================================================
# Tickets tab
# ===========================================================================


@ft.component
def TicketsView():
    store = ft.use_context(StoreContext)
    user = use_require_login()
    if user is None:
        return screen("Tickets", [ft.ProgressRing()])
    if not store.tickets:
        return screen("Tickets", [ft.Text("No tickets yet.", color=ft.Colors.ON_SURFACE_VARIANT), ft.FilledTonalButton("Find an event", on_click=lambda: go("/"))])
    return screen(
        "Tickets",
        [
            ft.ListTile(
                leading=ft.Icon(EVENTS_BY_ID[t.event_id].icon),
                title=ft.Text(EVENTS_BY_ID[t.event_id].title),
                subtitle=ft.Text(f"{t.quantity} × · {EVENTS_BY_ID[t.event_id].when}"),
                trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                on_click=lambda _, t=t: go(f"/tickets/{t.id}"),
            )
            for t in reversed(store.tickets)
        ],
    )


@ft.component
def TicketView():
    store = ft.use_context(StoreContext)
    user = use_require_login()
    ticket = store.ticket(ft.use_route_params().get("ticket_id"))
    if user is None:
        return screen("Ticket", [ft.ProgressRing()])
    if ticket is None:
        return screen("Not found", missing("There's no such ticket.", "My tickets", "/tickets"))
    event = EVENTS_BY_ID[ticket.event_id]
    return screen(
        "Your ticket",
        [
            ft.Container(
                padding=20,
                border_radius=16,
                bgcolor=ft.Colors.SECONDARY_CONTAINER,
                content=ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(event.title, theme_style=ft.TextThemeStyle.TITLE_LARGE, color=ft.Colors.ON_SECONDARY_CONTAINER),
                        ft.Text(f"{event.when} · {event.where}", color=ft.Colors.ON_SECONDARY_CONTAINER),
                        ft.Icon(ft.Icons.QR_CODE_2, size=140, color=ft.Colors.ON_SECONDARY_CONTAINER),
                        ft.Text(ticket.id.upper(), theme_style=ft.TextThemeStyle.HEADLINE_SMALL, color=ft.Colors.ON_SECONDARY_CONTAINER),
                        ft.Text(f"Admits {ticket.quantity} · {ticket.holder}", color=ft.Colors.ON_SECONDARY_CONTAINER),
                    ],
                ),
            ),
            ft.TextButton("About this event", icon=ft.Icons.INFO_OUTLINE, on_click=lambda: go(f"/events/{event.id}")),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )


# ===========================================================================
# Profile tab and sign-in
# ===========================================================================


@ft.component
def ProfileView():
    store = ft.use_context(StoreContext)

    def sign_out():
        store.user = None
        store.tickets = ()
        store.tab_routes = TAB_ROOTS

    if store.user is None:
        return screen("Profile", [ft.Text("You're not signed in."), ft.FilledButton("Sign in", icon=ft.Icons.LOGIN, on_click=lambda: go("/login", next="/profile"))])
    return screen(
        "Profile",
        [
            ft.ListTile(leading=ft.CircleAvatar(content=ft.Text(store.user[0].upper())), title=ft.Text(store.user), subtitle=ft.Text(f"{len(store.tickets)} bookings")),
            ft.OutlinedButton("Sign out", icon=ft.Icons.LOGOUT, on_click=sign_out),
        ],
    )


@ft.component
def LoginView():
    store = ft.use_context(StoreContext)
    name, set_name = ft.use_state("")
    target = safe_next(ft.context.page.query.to_dict.get("next"))

    def sign_in():
        if name.strip():
            store.user = name.strip()
            go(target)

    return screen(
        "Sign in",
        [
            ft.Text("Sign in to book and see your tickets."),
            ft.TextField(label="Your name", value=name, autofocus=True, on_change=lambda e: set_name(e.control.value), on_submit=lambda e: sign_in()),
            ft.FilledButton("Sign in", icon=ft.Icons.LOGIN, disabled=not name.strip(), on_click=sign_in),
            ft.TextButton("Not now", on_click=lambda: go("/")),
        ],
        tabs=False,
    )


@ft.component
def NotFound():
    return ft.Column(
        controls=[
            ft.Container(height=40),
            *missing(f"Nothing lives at {ft.context.page.route}", "Go to events", "/"),
        ],
    )


# ===========================================================================
# The map of the app
# ===========================================================================

ROUTES = [
    ft.Route(path="/", component=EventsView, children=[
        ft.Route(path="events/:event_id", component=EventView, children=[
            ft.Route(path="book", component=BookView, modal=True),
        ]),
    ]),
    ft.Route(path="tickets", component=TicketsView, children=[
        ft.Route(path=":ticket_id", component=TicketView),
    ]),
    ft.Route(path="profile", component=ProfileView),
    ft.Route(path="login", component=LoginView),
]


@ft.component
def App(store: Store):
    return StoreContext(store, lambda: ft.Router(ROUTES, not_found=NotFound, manage_views=True))


def main(page: ft.Page):
    page.title = "Campus Events"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App, Store())


if __name__ == "__main__":
    ft.run(main)
