"""
Exercise 12 - Study Rooms
=========================
Book a study room from your phone. The rooms and bookings live on the
Campus API server (the same one as the examples):

    GET    /rooms                               the rooms
    GET    /rooms/{id}/bookings?day=2026-03-10  one room's bookings that day
    POST   /bookings                            book   -> 201, or 409 if it overlaps
    DELETE /bookings/{id}                       cancel -> 204

Start the server first, in its own terminal:
    python server/campus_api.py
and look at http://127.0.0.1:8000/docs to see the requests for yourself.

    PART A - talking to the server (no screen)
        Finish A1-A7. Then check them (no server needed; the test
        brings a pretend one):
            python exercise/room_booking.py --test
        All 10 checks must PASS before you start Part B.

    PART B - the app
        Finish B1-B5, then run it:
            flet run exercise/room_booking.py

Read the whole file first. Room, Booking, BookingError, slots(),
cancel_booking() (a worked example for A5-A7), the self-test, App and
main are provided.
"""

import asyncio
import inspect
import os
import sys
from dataclasses import dataclass
from datetime import date, datetime, timedelta

import flet as ft
import httpx

BASE_URL = os.environ.get("CAMPUS_API", "http://127.0.0.1:8000")
OPEN_HOUR, CLOSE_HOUR = 8, 20   # rooms are open 08:00-20:00
MAX_HOURS = 3


@dataclass(frozen=True)
class Room:
    id: int
    name: str
    seats: int


@dataclass(frozen=True)
class Booking:
    id: int
    room_id: int
    day: date
    start: int      # the hour it starts: 14 means 14:00
    end: int        # the hour it ends: 16 means it runs until 16:00
    who: str


class BookingError(Exception):
    """The one exception the app catches: words for people, plus details."""

    def __init__(self, message: str, status: int | None = None, fields: dict | None = None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.fields = fields or {}


def slots(bookings, open_hour: int = OPEN_HOUR, close_hour: int = CLOSE_HOUR) -> list:
    """The day as rows for the screen, in order:
        [("free", 8), ("booked", <Ada 9-11>), ("free", 11), ...]
    A booking takes ONE row however long it is."""
    by_start = {b.start: b for b in bookings}
    rows, hour = [], open_hour
    while hour < close_hour:
        booking = by_start.get(hour)
        if booking:
            rows.append(("booked", booking))
            hour = booking.end
        else:
            rows.append(("free", hour))
            hour += 1
    return rows


# ===========================================================================
# PART A - talking to the server
# ===========================================================================


# ---- A1 -------------------------------------------------------------------
def booking_from_json(data: dict) -> Booking:
    """One booking from the server's JSON:
        {"id": 3, "room_id": 1, "day": "2026-03-10",
         "start": "14:00", "end": "16:00", "who": "Ada"}
    -> Booking(3, 1, date(2026, 3, 10), 14, 16, "Ada")
    Hint: date.fromisoformat(...); for "14:00", int(text.split(":")[0])."""
    # TODO A1
    return Booking(0, 0, date.today(), 0, 0, "?")


# ---- A2 -------------------------------------------------------------------
def booking_json(room_id: int, day: date, start: int, hours: int, who: str) -> dict:
    """The JSON body for POST /bookings, the other way round:
        booking_json(1, date(2026, 3, 10), 9, 2, " Ada ") ==
        {"room_id": 1, "day": "2026-03-10", "start": "09:00", "end": "11:00", "who": "Ada"}
    Two-digit hours (f"{9:02}:00" is "09:00"); `who` without spaces around."""
    # TODO A2
    return {}


# ---- A3 -------------------------------------------------------------------
def free_starts(bookings, hours: int, open_hour: int = OPEN_HOUR, close_hour: int = CLOSE_HOUR) -> list:
    """Every hour a booking of `hours` hours could START at: it must end
    by close_hour, and overlap no booking. Two bookings overlap when
    each starts before the other ends: a.start < b.end and b.start < a.end.
        bookings 9-11 and 14-15, hours=2  ->  [11, 12, 15, 16, 17, 18]"""
    # TODO A3
    return []


# ---- A4 -------------------------------------------------------------------
def error_from(response: httpx.Response) -> BookingError:
    """A BookingError for a 4xx/5xx response, using the server's words:
      {"detail": "Overlaps Ada's booking, 09:00-11:00"}
            -> message = that string, fields = {}
      {"detail": [{"loc": ["body", "who"], "msg": "Who is booking?"}, ...]}
            -> message = "Please check the form", fields = {"who": "Who is booking?"}
            (the field is the LAST item of "loc")
      anything else (no body, not JSON, no "detail")
            -> message = f"The server said {response.status_code}"
    status is always response.status_code.
    Hint: response.json() raises ValueError when the body isn't JSON."""
    # TODO A4
    return BookingError("?")


# ---- worked example for A5-A7 (provided) ------------------------------------
async def cancel_booking(http: httpx.AsyncClient, booking_id: int) -> None:
    """DELETE /bookings/{id}. A 404 means it's already gone: that's fine.
    The pattern for A5-A7: send, check is_error, raise error_from(...)."""
    response = await http.delete(f"/bookings/{booking_id}")
    if response.is_error and response.status_code != 404:
        raise error_from(response)


# ---- A5 -------------------------------------------------------------------
async def get_rooms(http: httpx.AsyncClient) -> list:
    """GET /rooms -> a list of Room. Raise error_from(response) for an
    error status. The JSON is a list of {"id": 1, "name": "...", "seats": 4}.
    Hint: Room(**item) works, because the keys match the fields."""
    # TODO A5
    return []


# ---- A6 -------------------------------------------------------------------
async def get_bookings(http: httpx.AsyncClient, room_id: int, day: date) -> list:
    """GET /rooms/{room_id}/bookings?day=YYYY-MM-DD -> a list of Booking
    (A1), sorted by start. Pass the day with params=, not by gluing it
    into the URL yourself."""
    # TODO A6
    return []


# ---- A7 -------------------------------------------------------------------
async def book(http: httpx.AsyncClient, room_id: int, day: date, start: int, hours: int, who: str) -> Booking:
    """POST /bookings with booking_json(...) as the JSON body (json=...).
    201 -> the new Booking (from the response). Otherwise raise
    error_from(response): 409 if it overlaps, 422 if the data is wrong."""
    # TODO A7
    raise BookingError("TODO A7")


# ===========================================================================
# Self-test for Part A (provided):  python exercise/room_booking.py --test
# ===========================================================================

DAY = date(2026, 3, 10)


def _pretend_server(request: httpx.Request) -> httpx.Response:
    import json

    path, method = request.url.path, request.method
    if path == "/rooms":
        return httpx.Response(200, json=[{"id": 1, "name": "Quiet room A", "seats": 4}, {"id": 3, "name": "Group room", "seats": 10}])
    if path == "/rooms/1/bookings" and request.url.params.get("day") == "2026-03-10":
        return httpx.Response(200, json=[
            {"id": 2, "room_id": 1, "day": "2026-03-10", "start": "14:00", "end": "15:00", "who": "Ben"},
            {"id": 1, "room_id": 1, "day": "2026-03-10", "start": "09:00", "end": "11:00", "who": "Ada"},
        ])
    if path == "/rooms/9/bookings":
        return httpx.Response(404, json={"detail": "Room not found"})
    if path == "/bookings" and method == "POST":
        body = json.loads(request.content)
        if not body["who"]:
            return httpx.Response(422, json={"detail": [{"loc": ["body", "who"], "msg": "Who is booking?"}]})
        if body["start"] == "10:00":
            return httpx.Response(409, json={"detail": "Overlaps Ada's booking, 09:00-11:00"})
        return httpx.Response(201, json={"id": 7, **body})
    return httpx.Response(500)


def _test():
    results = []

    def attempt(name, check):
        try:
            ok = bool(asyncio.run(check()) if inspect.iscoroutinefunction(check) else check())
        except Exception as error:
            name, ok = f"{name}  ({type(error).__name__}: {error})", False
        results.append(ok)
        print(("PASS  " if ok else "FAIL  ") + name)

    def http():
        return httpx.AsyncClient(base_url="http://test", transport=httpx.MockTransport(_pretend_server))

    async def error_of(coro):
        try:
            await coro
        except BookingError as error:
            return error
        return None

    ada = Booking(1, 1, DAY, 9, 11, "Ada")
    ben = Booking(2, 1, DAY, 14, 15, "Ben")

    attempt("A1 booking_from_json()", lambda: booking_from_json(
        {"id": 3, "room_id": 1, "day": "2026-03-10", "start": "14:00", "end": "16:00", "who": "Ada"}) == Booking(3, 1, DAY, 14, 16, "Ada"))
    attempt("A2 booking_json(): two-digit hours, trimmed name", lambda: booking_json(1, DAY, 9, 2, " Ada ") == {
        "room_id": 1, "day": "2026-03-10", "start": "09:00", "end": "11:00", "who": "Ada"} and booking_json(2, DAY, 18, 2, "B")["end"] == "20:00")
    attempt("A3 free_starts(): around bookings", lambda: free_starts([ada, ben], 2) == [11, 12, 15, 16, 17, 18]
            and free_starts([ada, ben], 1) == [8, 11, 12, 13, 15, 16, 17, 18, 19])
    attempt("A3 free_starts(): ends by closing time; empty day", lambda: free_starts([], 3) == list(range(8, 18))
            and free_starts([Booking(5, 1, DAY, 8, 20, "Exam")], 1) == [])
    attempt("A4 error_from(): a message, or field errors", lambda: (
        (e1 := error_from(httpx.Response(409, json={"detail": "Overlaps"}))).message == "Overlaps" and e1.status == 409 and e1.fields == {}
        and (e2 := error_from(httpx.Response(422, json={"detail": [{"loc": ["body", "who"], "msg": "Who is booking?"}]}))).fields == {"who": "Who is booking?"}
        and e2.message == "Please check the form"))
    attempt("A4 error_from(): no body, or not JSON", lambda: error_from(httpx.Response(503)).message == "The server said 503"
            and error_from(httpx.Response(500, text="<h1>Oops</h1>")).message == "The server said 500")

    async def rooms():
        async with http() as h:
            return await get_rooms(h) == [Room(1, "Quiet room A", 4), Room(3, "Group room", 10)]

    async def bookings():
        async with http() as h:
            got = await get_bookings(h, 1, DAY)
            missing = await error_of(get_bookings(h, 9, DAY))
            return got == [ada, ben] and missing.status == 404 and missing.message == "Room not found"

    async def books():
        async with http() as h:
            made = await book(h, 1, DAY, 16, 2, "Chloé")
            return made == Booking(7, 1, DAY, 16, 18, "Chloé")

    async def refused():
        async with http() as h:
            clash = await error_of(book(h, 1, DAY, 10, 1, "Dev"))
            nameless = await error_of(book(h, 1, DAY, 16, 1, "  "))
            return clash.status == 409 and "Overlaps" in clash.message and nameless.fields == {"who": "Who is booking?"}

    attempt("A5 get_rooms()", rooms)
    attempt("A6 get_bookings(): params, sorted; 404 raises", bookings)
    attempt("A7 book(): 201 -> Booking", books)
    attempt("A7 book(): 409 and 422 raise BookingError", refused)
    print(f"\n{sum(results)}/{len(results)} checks passed")


# ===========================================================================
# PART B - the app
# ===========================================================================


# ---- B1 -------------------------------------------------------------------
def room_chips(rooms, selected_id, on_select) -> ft.Control:
    """A Row (wrap=True) with one ft.Chip per room:
        label     ft.Text(f"{room.name} · {room.seats}")
        leading   ft.Icon(ft.Icons.MEETING_ROOM_OUTLINED)
        selected  room.id == selected_id
        on_select on_select(room.id)
    Careful with the loop variable in the lambda (Module 05):
        on_select=lambda e, room_id=room.id: on_select(room_id)"""
    # TODO B1
    return ft.Text("TODO B1: one chip per room", color=ft.Colors.ERROR)


# ---- B2 -------------------------------------------------------------------
def slot_row(slot, past: bool, on_book, on_cancel) -> ft.Control:
    """One row of the timetable, from slots():
      ("free", hour)
          ListTile: leading ft.Text(f"{hour:02}:00"), title ft.Text("Free")
          in ON_SURFACE_VARIANT, trailing TextButton "Book" -> on_book(hour),
          disabled when `past` (that hour has gone)
      ("booked", booking)
          ListTile: leading ft.Text(f"{booking.start:02}:00"), title the
          booking's who, subtitle f"{start:02}:00-{end:02}:00", trailing
          IconButton(ft.Icons.CLOSE, tooltip="Cancel") -> on_cancel(booking),
          and bgcolor=ft.Colors.SECONDARY_CONTAINER so it stands out"""
    # TODO B2
    return ft.ListTile(title=ft.Text("TODO B2"), subtitle=ft.Text(str(slot)))


# ---- B3 -------------------------------------------------------------------
def booking_dialog(title: str, who: str, hours: int, allowed_hours, who_error, message, saving,
                   on_who, on_hours, on_save, on_cancel) -> ft.AlertDialog:
    """The "book this hour" dialog. App shows it with use_dialog.
        modal=True, title ft.Text(title)  (e.g. "Quiet room A · Thu 17 Dec, 14:00")
        content: a Column(tight=True) with
            TextField label "Your name", value=who, error=who_error,
              autofocus=True, read_only=saving, on_change -> on_who(value),
              on_submit -> on_save()
            ft.Text("How long?")
            SegmentedButton, selected=[str(hours)], segments "1", "2", "3"
              labelled "1 h", "2 h", "3 h"; a segment is disabled=True when
              that length isn't in allowed_hours (it would overlap or run
              past closing); on_change -> on_hours(int(selected[0]))
            ft.Text(message, color=ERROR) when there is a message
        actions: TextButton "Cancel" -> on_cancel() (disabled while saving),
                 FilledButton "Book" -> on_save(): disabled while saving or
                 while who is blank; shows a small ProgressRing while saving"""
    # TODO B3
    return ft.AlertDialog(title=ft.Text("TODO B3: the dialog", color=ft.Colors.ERROR), actions=[ft.TextButton("Close", on_click=lambda e: on_cancel())])


# ---- B4 -------------------------------------------------------------------
async def save_booking(page, room, day, start, hours, who, set_saving, set_message, set_who_error,
                       on_booked, reload):
    """Pressed "Book": WAIT FOR THE SERVER (Example 05's form).
        1. set_saving(True), clear the message and the who error
        2. async with httpx.AsyncClient(base_url=BASE_URL, timeout=5) as http:
               booking = await book(http, room.id, day, start, hours, who)
        3. Success: on_booked(booking), then a SnackBar
           f"Booked {room.name}, {start:02}:00-{start + hours:02}:00"
        4. BookingError:
             fields (422)  set_who_error(error.fields.get("who")), and
                           set_message(...) with any OTHER field's message
             409           set_message(error.message), and await reload():
                           someone else got there first, so show the
                           up-to-date timetable behind the dialog
             otherwise     set_message(error.message)
           httpx.HTTPError (no answer): set_message("Can't reach the server. Try again.")
        5. set_saving(False) in every case (try/finally)"""
    # TODO B4
    return


# ---- B5 -------------------------------------------------------------------
async def cancel_optimistically(page, booking, set_bookings):
    """Pressed ✕ on a booking: GUESS, THEN CHECK (Example 05's ♡).
        1. Remove it from the screen at once:
               set_bookings(lambda current: [b for b in current if b.id != booking.id])
        2. async with httpx.AsyncClient(base_url=BASE_URL, timeout=5) as http:
               await cancel_booking(http, booking.id)
           then a SnackBar f"Cancelled {booking.who}'s booking"
        3. If that raises BookingError or httpx.HTTPError: put it back
           (sorted by start) and show a SnackBar
           "Couldn't cancel: " + the reason ("can't reach the server" for
           HTTPError)."""
    # TODO B5
    return


# ===========================================================================
# Provided: the app
# ===========================================================================


@ft.component
def App():
    page = ft.context.page
    today = date.today()

    rooms, set_rooms = ft.use_state(None)          # None until loaded
    rooms_error, set_rooms_error = ft.use_state("")
    room_id, set_room_id = ft.use_state(None)
    day, set_day = ft.use_state(today)
    bookings, set_bookings = ft.use_state([])
    loading, set_loading = ft.use_state(False)
    day_error, set_day_error = ft.use_state("")
    latest = ft.use_ref(0)                         # Example 03's stale-answer guard

    booking_at, set_booking_at = ft.use_state(None)    # the hour being booked, or None
    who, set_who = ft.use_state("")
    hours, set_hours = ft.use_state(1)
    saving, set_saving = ft.use_state(False)
    message, set_message = ft.use_state("")
    who_error, set_who_error = ft.use_state(None)

    async def load_rooms():
        set_rooms_error("")
        try:
            async with httpx.AsyncClient(base_url=BASE_URL, timeout=5) as http:
                found = await get_rooms(http)
            set_rooms(found)
            if found and room_id is None:
                set_room_id(found[0].id)
        except BookingError as error:
            set_rooms_error(error.message)
        except httpx.HTTPError:
            set_rooms_error(f"Can't reach the server at {BASE_URL}. Is it running?")

    async def load_day(for_room=None, for_day=None):
        for_room, for_day = for_room or room_id, for_day or day
        if for_room is None:
            return
        latest.current += 1
        mine = latest.current
        set_loading(True)
        try:
            async with httpx.AsyncClient(base_url=BASE_URL, timeout=5) as http:
                found = await get_bookings(http, for_room, for_day)
            if mine == latest.current:
                set_bookings(found)
                set_day_error("")
        except (BookingError, httpx.HTTPError) as error:
            if mine == latest.current:
                set_day_error(error.message if isinstance(error, BookingError) else "Can't reach the server.")
        if mine == latest.current:
            set_loading(False)

    ft.use_effect(load_rooms, [])
    ft.use_effect(load_day, [room_id, day])     # again whenever the room or day changes

    room = next((r for r in (rooms or []) if r.id == room_id), None)

    def open_booking(hour):
        set_booking_at(hour)
        set_hours(1)
        set_message("")
        set_who_error(None)

    def booked(booking):
        set_bookings(lambda current: sorted(current + [booking], key=lambda b: b.start))
        set_booking_at(None)

    allowed = [h for h in range(1, MAX_HOURS + 1) if booking_at in free_starts(bookings, h)] if booking_at is not None else []
    # After a reload, the length chosen may no longer fit: use the longest that does.
    length = hours if hours in allowed else max(allowed, default=1)
    ft.use_dialog(
        booking_dialog(
            f"{room.name} · {day:%a %d %b}, {booking_at:02}:00",
            who, length, allowed, who_error, message, saving,
            on_who=lambda v: (set_who(v), set_who_error(None)),
            on_hours=set_hours,
            on_save=lambda: save_booking(page, room, day, booking_at, length, who, set_saving, set_message,
                                         set_who_error, booked, load_day) if who.strip() and not saving else None,
            on_cancel=lambda: set_booking_at(None),
        )
        if booking_at is not None and room
        else None
    )

    # ---- the page ----------------------------------------------------------
    now = datetime.now()

    def gone(slot):
        """Has this hour already started? (At 15:40, 15:00 has gone.)"""
        hour = slot[1] if slot[0] == "free" else slot[1].start
        return day == today and hour < now.hour + (1 if now.minute else 0)

    if rooms is None:
        body = ft.Container(padding=24, content=ft.Column(tight=True, controls=[
            ft.Text(rooms_error, color=ft.Colors.ERROR) if rooms_error else ft.ProgressRing(),
            *([ft.FilledButton("Retry", icon=ft.Icons.REFRESH, on_click=load_rooms)] if rooms_error else []),
        ]))
    elif not rooms:
        body = ft.Container(padding=24, content=ft.Text(
            "No rooms to show. (Does get_rooms() return them yet? That's A5.)", color=ft.Colors.ON_SURFACE_VARIANT))
    elif day_error:
        body = ft.Container(padding=24, content=ft.Column(tight=True, controls=[
            ft.Text(day_error, color=ft.Colors.ERROR),
            ft.FilledButton("Retry", icon=ft.Icons.REFRESH, on_click=lambda e: load_day()),
        ]))
    else:
        body = ft.ListView(
            expand=True,
            controls=[
                slot_row(slot, past=gone(slot), on_book=open_booking,
                         on_cancel=lambda b: cancel_optimistically(page, b, set_bookings))
                for slot in slots(bookings)
            ],
        )

    days = [today + timedelta(days=i) for i in range(4)]
    return ft.View(
        route="/",
        padding=0,
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(
            title=ft.Text("Study rooms"),
            center_title=False,
            actions=[ft.IconButton(ft.Icons.REFRESH, tooltip="Refresh", on_click=lambda e: load_day())],
        ),
        controls=[
            ft.ProgressBar(height=3, visible=loading),
            ft.Container(
                padding=ft.Padding.only(left=12, right=12, top=8, bottom=8),
                content=ft.Column(spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
                    room_chips(rooms or [], room_id, set_room_id),
                    ft.SegmentedButton(
                        selected=[day.isoformat()],
                        show_selected_icon=False,
                        segments=[ft.Segment(value=d.isoformat(), label=ft.Text(
                            "Today" if d == today else "Tomorrow" if d == today + timedelta(days=1) else f"{d:%a %d}")) for d in days],
                        on_change=lambda e: set_day(date.fromisoformat(e.control.selected[0])),
                    ),
                ]),
            ),
            ft.Divider(height=1),
            body,
        ],
    )


def main(page: ft.Page):
    page.title = "Study rooms"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test()
    else:
        ft.run(main)
