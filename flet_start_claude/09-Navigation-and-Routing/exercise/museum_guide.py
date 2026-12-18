"""
Exercise 09 - Museum Guide
==========================
A phone guide for a small museum. Visitors browse rooms and exhibits, or
type the code printed on a wall label ("B-2") to jump straight to it.

    /                                        the museum: rooms, and a code box
    /rooms/:room_id                          one room's exhibits
    /rooms/:room_id/exhibits/:exhibit_id     one exhibit, with its audio guide
    /favourites                              exhibits you've starred

Every screen shows BREADCRUMBS (Museum › Renaissance › Lady with an
Ermine) built from the route, so visitors always know where they are,
and can jump up more than one level.

    PART A - route helpers (plain Python, no screen)
        Finish A1-A5. Then check them:
            python exercise/museum_guide.py --test
        All 10 checks must PASS before you start Part B.

    PART B - the app
        Finish B1-B5, then run it:
            flet run exercise/museum_guide.py
        and in a browser, to try typed addresses and Back:
            flet run --web exercise/museum_guide.py

Flet's Router does its own matching; your Part A functions are for the
things it doesn't do: building links, breadcrumbs and reading codes.

Read the whole file first. The museum data, the Store, crumb_title(),
HomeView, FavouritesView, NotFound and App are provided.
"""

import re
import sys
from dataclasses import dataclass
from urllib.parse import quote

import flet as ft

# The app's route patterns (the same paths as the route table, written out
# in full). Part A works with these.
HOME = "/"
ROOM = "/rooms/:room_id"
EXHIBIT = "/rooms/:room_id/exhibits/:exhibit_id"
FAVOURITES = "/favourites"
PATTERNS = [HOME, ROOM, EXHIBIT, FAVOURITES]


# ===========================================================================
# PART A - route helpers
# ===========================================================================


# ---- A1 -------------------------------------------------------------------
def split_path(path: str) -> list:
    """The non-empty segments of a path, ignoring any ?query.
        "/rooms/b"        -> ["rooms", "b"]
        "/rooms/b/?x=1"   -> ["rooms", "b"]
        "/" or ""         -> []
    """
    # TODO A1
    return []


# ---- A2 -------------------------------------------------------------------
def match_path(pattern: str, path: str) -> dict | None:
    """Does `path` fit `pattern`? A pattern segment starting with ":" matches
    any one segment and captures it; any other segment must be equal.
        match_path("/rooms/:room_id", "/rooms/b")   -> {"room_id": "b"}
        match_path("/rooms/:room_id", "/rooms")     -> None  (too short)
        match_path("/", "/")                        -> {}    (fits, no params)
    Use split_path() on both, so a ?query on `path` is ignored.
    """
    # TODO A2
    return {}


# ---- A3 -------------------------------------------------------------------
def build_path(pattern: str, **params) -> str:
    """The opposite of match_path: fill a pattern's ":name" segments in.
        build_path(ROOM, room_id="b")   -> "/rooms/b"
    * A missing parameter raises KeyError (a broken link is a bug: fail loudly).
    * Values may be numbers; turn them into strings.
    * Quote each value with quote(str(value), safe="") so a "/" or a space in
      a value can't break the path: "a b/c" -> "a%20b%2Fc".
    """
    # TODO A3
    return pattern


# ---- A4 -------------------------------------------------------------------
def stack_for(path: str, patterns: list = PATTERNS) -> list:
    """The views underneath `path`, bottom first: every PREFIX of the path
    (including "/" and the path itself) that matches one of `patterns`.
        "/rooms/b/exhibits/2" -> ["/", "/rooms/b", "/rooms/b/exhibits/2"]
    ("/rooms" and "/rooms/b/exhibits" aren't screens, so they're skipped.)
    This is how the Router builds its stack, and what the breadcrumbs show.
    """
    # TODO A4
    return [path]


# ---- A5 -------------------------------------------------------------------
def parse_code(text: str) -> tuple | None:
    """A wall-label code -> (room_id, exhibit_id), or None if it isn't one.
    A code is ONE letter (the room), an optional "-" or spaces, then 1 to 3
    digits (the exhibit). Ignore case and surrounding spaces, and drop
    leading zeros from the number:
        "B-2" -> ("b", "2")     " c 3 " -> ("c", "3")
        "A-007" -> ("a", "7")   "B12" -> ("b", "12")
        "", "12-B", "BB-1", "B-", "B-1234" -> None
    Hint: re.fullmatch(r"([a-z])\\s*-?\\s*(\\d{1,3})", text.strip().lower())
    """
    # TODO A5
    return None


# ===========================================================================
# Self-test for Part A (provided):  python exercise/museum_guide.py --test
# ===========================================================================
def _test():
    results = []

    def attempt(name, fn):
        try:
            ok = bool(fn())
        except Exception as error:
            name, ok = f"{name}  ({type(error).__name__}: {error})", False
        results.append(ok)
        print(("PASS  " if ok else "FAIL  ") + name)

    def raises_key_error():
        try:
            build_path(EXHIBIT, room_id="b")
        except KeyError:
            return True
        return False

    attempt("A1 split_path(): segments", lambda: split_path("/rooms/b") == ["rooms", "b"] and split_path("/") == [])
    attempt("A1 split_path(): trailing slash, query, empty", lambda: split_path("/rooms/b/?x=1") == ["rooms", "b"] and split_path("") == [])
    attempt("A2 match_path(): captures parameters", lambda: match_path(ROOM, "/rooms/b") == {"room_id": "b"} and match_path(HOME, "/") == {})
    attempt("A2 match_path(): None when it doesn't fit", lambda: match_path(ROOM, "/rooms") is None and match_path(ROOM, "/halls/b") is None and match_path(ROOM, "/rooms/b/exhibits") is None)
    attempt("A2 match_path(): two parameters, query ignored", lambda: match_path(EXHIBIT, "/rooms/c/exhibits/3?from=code") == {"room_id": "c", "exhibit_id": "3"})
    attempt("A3 build_path(): fills parameters", lambda: build_path(EXHIBIT, room_id="b", exhibit_id=2) == "/rooms/b/exhibits/2" and build_path(FAVOURITES) == "/favourites" and build_path(HOME) == "/")
    attempt("A3 build_path(): KeyError when missing; quotes values", lambda: raises_key_error() and build_path(ROOM, room_id="a b/c") == "/rooms/a%20b%2Fc")
    attempt("A4 stack_for(): only prefixes that are screens", lambda: stack_for("/rooms/b/exhibits/2") == ["/", "/rooms/b", "/rooms/b/exhibits/2"])
    attempt("A4 stack_for(): home and favourites", lambda: stack_for("/") == ["/"] and stack_for("/favourites") == ["/", "/favourites"])
    attempt(
        "A5 parse_code(): good codes, and bad ones",
        lambda: parse_code("B-2") == ("b", "2") and parse_code(" c 3 ") == ("c", "3") and parse_code("A-007") == ("a", "7") and parse_code("B12") == ("b", "12")
        and all(parse_code(bad) is None for bad in ["", "12-B", "BB-1", "B-", "B-1234"]),
    )

    print(f"\n{sum(results)}/{len(results)} checks passed")


# ===========================================================================
# Provided: the museum
# ===========================================================================
@dataclass(frozen=True)
class Exhibit:
    id: str
    title: str
    maker: str
    year: str
    about: str
    audio_seconds: int


@dataclass(frozen=True)
class Room:
    id: str
    name: str
    floor: int
    icon: ft.IconData
    exhibits: tuple


ROOMS = [
    Room("a", "Ancient World", 1, ft.Icons.ACCOUNT_BALANCE, (
        Exhibit("1", "Rosetta Stone (cast)", "Unknown scribes", "196 BC", "The same decree in three scripts: the key that unlocked Egyptian hieroglyphs.", 95),
        Exhibit("2", "Antikythera Mechanism (model)", "Unknown, Greek", "c. 100 BC", "A hand-cranked bronze computer for predicting eclipses, found in a shipwreck.", 120),
        Exhibit("3", "Terracotta Warrior", "Qin dynasty workshops", "c. 210 BC", "One of thousands of life-size soldiers, each with a different face.", 80),
    )),
    Room("b", "Renaissance", 2, ft.Icons.PALETTE, (
        Exhibit("1", "Vitruvian Man (print)", "Leonardo da Vinci", "c. 1490", "Leonardo's study of human proportion, inside a circle and a square.", 70),
        Exhibit("2", "Lady with an Ermine (copy)", "Leonardo da Vinci", "c. 1490", "A portrait of Cecilia Gallerani, holding an ermine: a pun on her name.", 110),
        Exhibit("3", "Printing press (replica)", "After Gutenberg", "c. 1450", "Movable type made books cheap, and spread ideas faster than ever before.", 100),
    )),
    Room("c", "Modern Art", 2, ft.Icons.BRUSH, (
        Exhibit("1", "Composition with Red, Blue and Yellow (print)", "Piet Mondrian", "1930", "Only straight lines and primary colours, balanced with great care.", 60),
        Exhibit("2", "Water Lilies (study)", "Claude Monet", "c. 1915", "Monet painted his garden pond about 250 times.", 90),
    )),
    Room("d", "Science and Invention", 3, ft.Icons.SCIENCE, (
        Exhibit("1", "Difference Engine (section)", "After Charles Babbage", "1832", "A mechanical calculator; Ada Lovelace wrote programs for its successor.", 130),
        Exhibit("2", "Enigma machine", "Chiffriermaschinen AG", "c. 1940", "Cipher machine whose codes were broken at Bletchley Park.", 115),
        Exhibit("3", "First transistor (replica)", "Bell Labs", "1947", "The switch that made every computer since possible.", 85),
        Exhibit("4", "Raspberry Pi", "Raspberry Pi Foundation", "2012", "A credit-card-sized computer made for learning to code.", 75),
    )),
]
ROOMS_BY_ID = {r.id: r for r in ROOMS}


def find_room(room_id: str | None) -> Room | None:
    return ROOMS_BY_ID.get(room_id or "")


def find_exhibit(room: Room | None, exhibit_id: str | None) -> Exhibit | None:
    return next((e for e in room.exhibits if e.id == exhibit_id), None) if room else None


def code_of(room: Room, exhibit: Exhibit) -> str:
    return f"{room.id.upper()}-{exhibit.id}"


@ft.observable
@dataclass
class Store:
    favourites: tuple = ()  # of (room_id, exhibit_id)

    def toggle(self, room_id: str, exhibit_id: str):
        key = (room_id, exhibit_id)
        self.favourites = tuple(f for f in self.favourites if f != key) if key in self.favourites else self.favourites + (key,)


StoreContext = ft.create_context(None)


def go(route: str):
    ft.context.page.navigate(route)


def crumb_title(path: str) -> str:
    """A short title for a path, for the breadcrumbs. Uses your match_path()."""
    if match_path(FAVOURITES, path) is not None:
        return "Favourites"
    if (p := match_path(EXHIBIT, path)) is not None:
        exhibit = find_exhibit(find_room(p["room_id"]), p["exhibit_id"])
        return exhibit.title if exhibit else "?"
    if (p := match_path(ROOM, path)) is not None:
        room = find_room(p["room_id"])
        return room.name if room else "?"
    return "Museum"


def screen(title: str, controls: list, actions=None) -> ft.View:
    """Every route's View: an app bar, the breadcrumbs, then the content."""
    return ft.View(
        route=ft.use_view_path(),
        appbar=ft.AppBar(title=ft.Text(title), center_title=False, bgcolor=ft.Colors.SURFACE_CONTAINER, actions=actions),
        scroll=ft.ScrollMode.AUTO,
        controls=[Breadcrumbs(), *controls],
    )


def missing(text: str) -> list:
    return [
        ft.Icon(ft.Icons.SEARCH_OFF, size=48, color=ft.Colors.ERROR),
        ft.Text(text, theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.TextButton("Back to the museum", icon=ft.Icons.HOME, on_click=lambda: go(HOME)),
    ]


# ===========================================================================
# PART B - the app
# ===========================================================================


# ---- B1 -------------------------------------------------------------------
# The route table. Nest it so the stack (and the back arrow) follows the
# museum: an exhibit sits on its room, a room sits on the museum, and
# Favourites sits on the museum too.
#   "/"                                  HomeView
#     "rooms/:room_id"                   RoomView
#       "exhibits/:exhibit_id"           ExhibitView
#     "favourites"                       FavouritesView
# (Child paths are relative: no leading "/".) The route components are
# defined below; a function body can use a name defined later.
def make_routes() -> list:
    # TODO B1: nest the other three routes under "/" as shown above.
    return [
        ft.Route(path="/", component=HomeView),
    ]


# ---- B2 -------------------------------------------------------------------
@ft.component
def RoomView():
    """One room: read "room_id" with ft.use_route_params().
    * Unknown room: screen("Not found", missing("No room <id>")).
    * Otherwise screen(room.name, ...) with "Floor N" (ON_SURFACE_VARIANT),
      then one ListTile per exhibit: the code (code_of) as `leading` text,
      title, maker and year as subtitle, a ★ (ft.Icons.STAR, PRIMARY) as
      `trailing` if it's a favourite. Clicking goes to
      build_path(EXHIBIT, room_id=..., exhibit_id=...). No f-strings for
      paths: that's what build_path is for.
    """
    # TODO B2
    return screen("TODO B2", [ft.Text("TODO B2: the room's exhibits", color=ft.Colors.ERROR)])


# ---- B3 -------------------------------------------------------------------
@ft.component
def AudioGuide(exhibit: Exhibit):
    """Provided: a pretend audio player with its own state (playing or not)."""
    playing, set_playing = ft.use_state(False)
    length = f"{exhibit.audio_seconds // 60}:{exhibit.audio_seconds % 60:02d}"
    return ft.Container(
        padding=12,
        border_radius=12,
        bgcolor=ft.Colors.SECONDARY_CONTAINER,
        content=ft.Row(
            [
                ft.IconButton(
                    ft.Icons.PAUSE if playing else ft.Icons.PLAY_ARROW,
                    tooltip="Pause" if playing else "Play audio guide",
                    on_click=lambda: set_playing(not playing),
                    icon_color=ft.Colors.ON_SECONDARY_CONTAINER,
                ),
                ft.Text(
                    f"Playing: {exhibit.title}" if playing else f"Audio guide · {length}",
                    color=ft.Colors.ON_SECONDARY_CONTAINER,
                    expand=True,
                ),
            ]
        ),
    )


@ft.component
def ExhibitView():
    """One exhibit: read "room_id" and "exhibit_id" (both levels' params
    arrive together in ft.use_route_params()).
    * Unknown room or exhibit: screen("Not found", missing(...)).
    * Otherwise screen(exhibit.title, ..., actions=[a star IconButton]):
      the star is STAR when it's a favourite, else STAR_BORDER, and
      clicking calls store.toggle(room.id, exhibit.id).
    * Show the code, maker and year, and the about text.
    * Show AudioGuide(exhibit), so that it STOPS when you move to another
      exhibit. (Try it without a key first: start the audio, press Next.
      Example 03 explains what you'll see.)
    * "Previous" and "Next" buttons for the neighbouring exhibits in the
      same room (disabled at the ends), using build_path.
    """
    # TODO B3
    return screen("TODO B3", [ft.Text("TODO B3: the exhibit", color=ft.Colors.ERROR)])


# ---- B4 -------------------------------------------------------------------
@ft.component
def Breadcrumbs():
    """Museum › Renaissance › Lady with an Ermine
    * The crumbs are stack_for(the current location); get the location with
      ft.use_route_location(), and each crumb's text with crumb_title().
    * Every crumb but the last is a TextButton that navigates to its path.
    * The last is plain Text, bold (you're here).
    * Put a "›" Text (ON_SURFACE_VARIANT) between crumbs, in a
      Row(wrap=True, spacing=0) so long titles wrap on a phone.
    """
    # TODO B4
    return ft.Text("TODO B4: breadcrumbs", color=ft.Colors.ERROR)


# ---- B5 -------------------------------------------------------------------
@ft.component
def CodeJump():
    """"Type the code on the label": a TextField and a Go button.
    * Keep the text and an error message in use_state.
    * On Go (or Enter, via on_submit): parse_code(text). If it's None, or
      the room or exhibit doesn't exist, show the error in the field
      (TextField(error=...)) as "No exhibit with code <text>".
    * Otherwise clear the field and navigate to build_path(EXHIBIT, ...).
      The deep link builds the whole stack: back goes to the ROOM.
    * Typing again clears the error.
    """
    # TODO B5
    return ft.Text("TODO B5: the code box", color=ft.Colors.ERROR)


# ===========================================================================
# Provided
# ===========================================================================
@ft.component
def HomeView():
    store = ft.use_context(StoreContext)
    return screen(
        "Museum guide",
        [
            CodeJump(),
            ft.Text("Rooms", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
            *[
                ft.ListTile(
                    leading=ft.Icon(r.icon, color=ft.Colors.PRIMARY),
                    title=ft.Text(r.name),
                    subtitle=ft.Text(f"Floor {r.floor} · {len(r.exhibits)} exhibits"),
                    trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                    on_click=lambda _, r=r: go(build_path(ROOM, room_id=r.id)),
                )
                for r in ROOMS
            ],
        ],
        actions=[
            ft.IconButton(
                ft.Icons.STAR,
                tooltip=f"Favourites ({len(store.favourites)})",
                badge=ft.Badge(label=str(len(store.favourites)), label_visible=bool(store.favourites)),
                on_click=lambda: go(FAVOURITES),
            )
        ],
    )


@ft.component
def FavouritesView():
    store = ft.use_context(StoreContext)
    tiles = []
    for room_id, exhibit_id in store.favourites:
        room = find_room(room_id)
        exhibit = find_exhibit(room, exhibit_id)
        if exhibit:
            tiles.append(
                ft.ListTile(
                    leading=ft.Text(code_of(room, exhibit), weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY),
                    title=ft.Text(exhibit.title),
                    subtitle=ft.Text(room.name),
                    on_click=lambda _, r=room, e=exhibit: go(build_path(EXHIBIT, room_id=r.id, exhibit_id=e.id)),
                )
            )
    return screen("Favourites", tiles or [ft.Text("No favourites yet. Tap ☆ on an exhibit.", color=ft.Colors.ON_SURFACE_VARIANT)])


@ft.component
def NotFound():
    return ft.Column([ft.Container(height=40), *missing(f"Nothing lives at {ft.context.page.route}")])


@ft.component
def App(store: Store):
    return StoreContext(store, lambda: ft.Router(make_routes(), not_found=NotFound, manage_views=True))


def main(page: ft.Page):
    page.title = "Museum guide"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_PURPLE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App, Store())


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test()
    else:
        ft.run(main)
