"""
Exercise 13 - Laundry Watch
===========================
Which washers and dryers are free in each hall, right now, and a
message when YOUR load is done. The machines live on the Campus Live
API server (the same one as the examples):

    GET  /laundry/halls                         the halls
    GET  /laundry/halls/{id}/machines           one hall's machines
    POST /laundry/machines/{id}/start?minutes=30    start a free one (409 if not)

Pine Hall's Wi-Fi is terrible: it's slow, and every third answer takes
about 6 seconds. The app must not let one slow hall hold up the others.

Start the server first, in its own terminal:
    python server/live_api.py

    PART A - the async logic (no screen)
        Finish A1-A7. Then check them (no server needed; the test
        brings a pretend one):
            python exercise/laundry_watch.py --test
        All 10 checks must PASS before you start Part B.

    PART B - the app
        Finish B1-B5, then run it:
            flet run exercise/laundry_watch.py

Read the whole file first. Hall, Machine, LaundryError, get_halls() (a
worked example), the self-test, App and main are provided.
"""

import asyncio
import inspect
import math
import os
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timedelta

import flet as ft
import httpx

BASE_URL = os.environ.get("LIVE_API", "http://127.0.0.1:8000")
EVERY = 10          # seconds between polls when all is well
MAX_WAIT = 60       # never wait longer than this between polls
HALL_TIMEOUT = 3    # seconds to wait for ONE hall before giving up on it


@dataclass(frozen=True)
class Hall:
    id: int
    name: str


@dataclass(frozen=True)
class Machine:
    id: int
    hall_id: int
    label: str                  # "W1" (washer 1), "D2" (dryer 2)
    kind: str                   # "washer" or "dryer"
    status: str                 # "free", "running" or "broken"
    ends_at: datetime | None    # when a running machine finishes; None otherwise


class LaundryError(Exception):
    """The one exception the app catches: words for people, plus the status."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.message = message
        self.status = status


def _detail(response: httpx.Response) -> str:
    """The server's own words ({"detail": "..."}), or "The server said 503"."""
    try:
        detail = response.json().get("detail")
    except ValueError:
        detail = None
    return detail if isinstance(detail, str) else f"The server said {response.status_code}"


# ---- worked example for A3 and A7 (provided) --------------------------------
async def get_halls(http: httpx.AsyncClient) -> list:
    """GET /laundry/halls -> a list of Hall. Raises LaundryError on an error status."""
    response = await http.get("/laundry/halls")
    if response.is_error:
        raise LaundryError(_detail(response), response.status_code)
    return [Hall(h["id"], h["name"]) for h in response.json()]


# ===========================================================================
# PART A - the async logic
# ===========================================================================


# ---- A1 -------------------------------------------------------------------
def machine_from_json(data: dict) -> Machine:
    """One machine from the server's JSON:
        {"id": 7, "hall_id": 2, "label": "W1", "kind": "washer",
         "status": "running", "ends_at": "2026-03-10T14:32:00"}
    ends_at becomes a datetime (datetime.fromisoformat), or stays None
    when the JSON has null."""
    # TODO A1
    return Machine(0, 0, "?", "washer", "free", None)


# ---- A2 -------------------------------------------------------------------
def status_text(machine: Machine, now: datetime) -> str:
    """What the tile says:
        broken                          "Out of order"
        free                            "Free"
        running, ends_at already passed "Done"
        running, under a minute left    "Less than a minute"
        running, otherwise              "12 min left"  (whole minutes, rounded UP:
                                                        61 s left is "2 min left")"""
    # TODO A2
    return "?"


# ---- A3 -------------------------------------------------------------------
async def fetch_hall(http: httpx.AsyncClient, hall_id: int) -> list:
    """GET /laundry/halls/{hall_id}/machines -> a list of Machine, washers
    first, then dryers, each in label order (W1, W2, D1, D2...).
    An error status raises LaundryError(_detail(response), status), like
    get_halls()."""
    # TODO A3
    return []


# ---- A4 -------------------------------------------------------------------
async def fetch_all(http: httpx.AsyncClient, hall_ids, timeout: float = HALL_TIMEOUT) -> dict:
    """Fetch EVERY hall AT THE SAME TIME, giving each one `timeout` seconds.
    Returns {hall_id: list of Machine, or a LaundryError}, so one slow or
    broken hall can't spoil the others:
        timed out (asyncio.TimeoutError)   LaundryError(f"No answer within {timeout:g} s")
        no answer (httpx.HTTPError)        LaundryError("Can't reach the server")
        LaundryError from fetch_hall       that error, as it is
    Hints: a small `async def one(hall_id)` that returns the machines or the
    error; asyncio.wait_for(fetch_hall(...), timeout); asyncio.gather(...)."""
    # TODO A4
    return {}


# ---- A5 -------------------------------------------------------------------
def newly_finished(old, new, watched) -> list:
    """The machines to tell the user about: in `watched` (a set of ids),
    "running" in `old`, and no longer "running" in `new`. old and new are
    lists of Machine; a machine missing from either (its hall didn't
    answer) is never reported. Keep the order of `new`."""
    # TODO A5
    return []


# ---- A6 -------------------------------------------------------------------
async def poll(fetch, on_result, every: float = EVERY, sleep=asyncio.sleep):
    """Keep polling until cancelled:
        results = await fetch()          # a dict like fetch_all()'s
        on_result(results)
        then `await sleep(delay)` and go round again.
    The delay is `every`. But when EVERY hall failed (all the values are
    LaundryError: the server is probably down), wait longer: after one
    such poll 2 x every, after two in a row 4 x every, then 8 x..., never
    more than MAX_WAIT. As soon as any hall answers, it's back to `every`.
    (With every=10: 20, 40, 60, 60... then 10 again.)
    Don't catch CancelledError: when the app cancels this loop, it must
    end. (`sleep` is a parameter so the test can pass a fake one.)"""
    # TODO A6
    return


# ---- A7 -------------------------------------------------------------------
async def start_machine(http: httpx.AsyncClient, machine_id: int, minutes: int) -> Machine:
    """POST /laundry/machines/{machine_id}/start with the query parameter
    minutes=... -> the updated Machine. An error status (409 "Someone else
    is using W2", 404...) raises LaundryError(_detail(response), status)."""
    # TODO A7
    raise LaundryError("TODO A7")


# ===========================================================================
# Self-test:  python exercise/laundry_watch.py --test
# ===========================================================================

NOW = datetime(2026, 3, 10, 14, 0, 0)
DELAYS = {1: 0.0, 2: 0.0, 3: 0.0}       # how long the pretend server takes per hall


def _m(id, hall, label, status="free", minutes=None):
    return {"id": id, "hall_id": hall, "label": label, "kind": "washer" if label[0] == "W" else "dryer",
            "status": status, "ends_at": (NOW + timedelta(minutes=minutes)).isoformat() if minutes else None}


async def _pretend_server(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path.startswith("/laundry/halls/") and path.endswith("/machines"):
        hall = int(path.split("/")[3])
        if hall not in DELAYS:
            return httpx.Response(404, json={"detail": "No such hall"})
        await asyncio.sleep(DELAYS[hall])
        return httpx.Response(200, json=[_m(hall * 10 + 3, hall, "D1", "running", 20), _m(hall * 10 + 1, hall, "W2"),
                                         _m(hall * 10 + 2, hall, "W1", "broken")])
    if path == "/laundry/machines/11/start":
        return httpx.Response(200, json=_m(11, 1, "W2", "running", int(request.url.params["minutes"])))
    if path == "/laundry/machines/13/start":
        return httpx.Response(409, json={"detail": "Someone else is using D1"})
    return httpx.Response(404, json={"detail": "Not Found"})


def _test():
    results = []

    def check(name, test):
        try:
            outcome = test()
            if inspect.iscoroutine(outcome):
                outcome = asyncio.run(outcome)
            ok, why = (outcome, "") if not isinstance(outcome, tuple) else outcome
        except Exception as error:                       # a crash is a FAIL, with the reason
            ok, why = False, f"{type(error).__name__}: {error}"
        results.append(bool(ok))
        print(("PASS  " if ok else "FAIL  ") + name + (f"  ({why})" if why and not ok else ""))

    def client():
        return httpx.AsyncClient(base_url="http://test", transport=httpx.MockTransport(_pretend_server))

    # A1
    def a1():
        m = machine_from_json(_m(5, 2, "D1", "running", 12))
        f = machine_from_json(_m(6, 2, "W3"))
        return (m == Machine(5, 2, "D1", "dryer", "running", NOW + timedelta(minutes=12))
                and f.ends_at is None and f.status == "free")
    check("A1 machine_from_json(): a Machine, ends_at a datetime or None", a1)

    # A2
    def run(seconds):
        return Machine(1, 1, "W1", "washer", "running", NOW + timedelta(seconds=seconds))

    def a2a():
        return ([status_text(Machine(1, 1, "W1", "washer", s, None), NOW) for s in ("free", "broken")]
                == ["Free", "Out of order"] and status_text(run(-5), NOW) == "Done" and status_text(run(0), NOW) == "Done")
    check("A2 status_text(): Free, Out of order, Done", a2a)

    def a2b():
        got = [status_text(run(s), NOW) for s in (30, 60, 61, 600)]
        return got == ["Less than a minute", "1 min left", "2 min left", "10 min left"], got
    check("A2 status_text(): minutes left, rounded up", a2b)

    # A3
    async def a3():
        async with client() as http:
            machines = await fetch_hall(http, 1)
            try:
                await fetch_hall(http, 9)
                return False, "hall 9 should raise LaundryError"
            except LaundryError as e:
                if e.status != 404 or e.message != "No such hall":
                    return False, f"got {e.status} {e.message!r}"
        return [m.label for m in machines] == ["W1", "W2", "D1"] and machines[2].ends_at is not None, [m.label for m in machines]
    check("A3 fetch_hall(): Machines, washers first; 404 raises LaundryError", a3)

    # A4
    async def a4a():
        DELAYS.update({1: 0.2, 2: 0.2, 3: 0.2})
        async with client() as http:
            started = time.perf_counter()
            got = await fetch_all(http, [1, 2, 3])
            took = time.perf_counter() - started
        ok = sorted(got) == [1, 2, 3] and all(isinstance(v, list) and len(v) == 3 for v in got.values())
        return ok and took < 0.45, f"took {took:.2f} s (one by one would be 0.6 s)" if ok else f"got {got}"
    check("A4 fetch_all(): all halls at the same time", a4a)

    async def a4b():
        DELAYS.update({1: 0.0, 2: 0.1, 3: 2.0})
        async with client() as http:
            started = time.perf_counter()
            got = await fetch_all(http, [1, 2, 3], timeout=0.3)
            took = time.perf_counter() - started
        slow = got.get(3)
        ok = (isinstance(got.get(1), list) and isinstance(got.get(2), list) and isinstance(slow, LaundryError)
              and slow.message == "No answer within 0.3 s")
        return ok and took < 0.8, f"took {took:.2f} s, got {got.get(3)!r}"
    check("A4 fetch_all(): a slow hall times out on its own", a4b)

    # A5
    def a5():
        def m(id, status):
            return Machine(id, 1, f"W{id}", "washer", status, None)
        old = [m(1, "running"), m(2, "running"), m(3, "free"), m(4, "running")]
        new = [m(4, "free"), m(1, "free"), m(2, "running"), m(3, "free"), m(5, "free")]
        got = newly_finished(old, new, {1, 2, 3, 5})
        return [x.id for x in got] == [1], [x.id for x in got]
    check("A5 newly_finished(): watched, was running, now isn't", a5)

    # A6
    async def a6_run(outcomes):
        """Runs poll() with a fake fetch and a fake sleep that cancels after len(outcomes) polls."""
        seen, delays = [], []
        answers = iter(outcomes)

        async def fake_fetch():
            return next(answers)

        async def fake_sleep(seconds):
            delays.append(seconds)
            if len(delays) == len(outcomes):
                raise asyncio.CancelledError
        try:
            await poll(fake_fetch, seen.append, every=10, sleep=fake_sleep)
            return seen, delays, "returned instead of ending with CancelledError"
        except asyncio.CancelledError:
            return seen, delays, None

    async def a6a():
        bad, good = {1: LaundryError("x"), 2: LaundryError("y")}, {1: [], 2: LaundryError("y")}
        seen, delays, problem = await a6_run([bad, bad, bad, good, bad, bad, bad, bad, bad])
        want = [20, 40, 60, 10, 20, 40, 60, 60, 60]
        return delays == want, f"delays {delays}, expected {want}"
    check("A6 poll(): backs off only when every hall fails; resets", a6a)

    async def a6b():
        good = {1: []}
        seen, delays, problem = await a6_run([good, good, good])
        if problem:
            return False, problem
        return seen == [good, good, good] and delays == [10, 10, 10], f"on_result got {len(seen)}, delays {delays}"
    check("A6 poll(): calls on_result each time; cancelling ends it", a6b)

    # A7
    async def a7():
        async with client() as http:
            started = await start_machine(http, 11, 45)
            try:
                await start_machine(http, 13, 30)
                return False, "a 409 should raise LaundryError"
            except LaundryError as e:
                if e.status != 409 or e.message != "Someone else is using D1":
                    return False, f"got {e.status} {e.message!r}"
        return started.status == "running" and started.ends_at == NOW + timedelta(minutes=45), str(started)
    check("A7 start_machine(): sends minutes=; 409 raises LaundryError", a7)

    print(f"\n{sum(results)}/{len(results)} checks passed")


# ===========================================================================
# PART B - the app
# ===========================================================================


# ---- B1 -------------------------------------------------------------------
def machine_tile(machine: Machine, now: datetime, watched: bool, on_tap) -> ft.Control:
    """One machine, as a tappable tile: a Container (width=104, padding=10,
    border_radius=12, on_click -> on_tap(machine)) holding a Column of
        a Row: ft.Icon(LOCAL_LAUNDRY_SERVICE for a washer, DRY for a dryer),
               the label in bold, and ft.Icon(NOTIFICATIONS_ACTIVE, size=16)
               when `watched`
        ft.Text(status_text(machine, now), size=12)
    bgcolor by what status_text says:
        "Free"           PRIMARY_CONTAINER
        "Done"           TERTIARY_CONTAINER
        "Out of order"   ERROR_CONTAINER
        anything else    SURFACE_CONTAINER_HIGHEST"""
    # TODO B1
    return ft.Text(f"{machine.label}: TODO B1", color=ft.Colors.ERROR)


# ---- B2 -------------------------------------------------------------------
def hall_section(hall: Hall, machines, error: str, updated_at, now: datetime, watched, on_tap) -> ft.Control:
    """One hall: a Column of
        a Row: the hall's name (TITLE_MEDIUM, expand=True), and
               f"{free} of {total} free" (ON_SURFACE_VARIANT) when there are machines
        if `error`:  ft.Text in ERROR, saying
                       f"Didn't answer: {error} · showing {updated_at:%H:%M:%S}"
                       when there are (old) machines to show, otherwise just
                       f"Didn't answer: {error}"
        if machines is None and no error: a small ft.ProgressRing (still loading)
        a Row(wrap=True, spacing=8, run_spacing=8) with machine_tile() for each
        machine (watched=machine.id in watched)
    `machines` is the last good list for this hall (or None), `error` the
    latest failure ("" when the last poll worked)."""
    # TODO B2
    got = error or ("loading" if machines is None else f"{len(machines)} machines arrived")
    return ft.Text(f"{hall.name}: TODO B2 ({got})", color=ft.Colors.ERROR)


# ---- B3 -------------------------------------------------------------------
@ft.component
def StatusLine(updated_at, paused: bool):
    """The line under the app bar, with ITS OWN one-second clock, so it
    counts up without re-rendering the whole app (Example 04's UpdatedAgo):
        now, set_now = ft.use_state(datetime.now())
        an async tick() that loops: await asyncio.sleep(1); set_now(datetime.now())
        ft.use_effect(tick, [])
    Shows, in size 12, ON_SURFACE_VARIANT:
        paused              "Paused: not checking"
        updated_at is None  "Checking…"
        otherwise           f"Checked {seconds} s ago" (whole seconds, from
                            updated_at to now), or "Checked just now" under 2 s"""
    # TODO B3
    return ft.Text("TODO B3: the status line", color=ft.Colors.ERROR)


# ---- B4 -------------------------------------------------------------------
def start_dialog(machine: Machine, hall_name: str, minutes: int, saving: bool, message: str,
                 on_minutes, on_start, on_cancel) -> ft.AlertDialog:
    """The "start this machine" dialog (App shows it with use_dialog):
        modal=True, title ft.Text(f"Start {machine.label} in {hall_name}?")
        content: Column(tight=True, width=300):
            ft.Text("How many minutes? (1 is for testing)")
            SegmentedButton, selected=[str(minutes)], show_selected_icon=False,
              one segment each for 1, 30, 45 and 60, labelled with the number;
              on_change -> on_minutes(int(selected[0]))
            ft.Text(message, color=ERROR), only when there is a message
        actions: TextButton "Cancel" -> on_cancel() (disabled while saving),
                 FilledButton "Start" -> on_start(), disabled while saving,
                 showing a small ProgressRing instead of "Start" while saving"""
    # TODO B4
    return ft.AlertDialog(title=ft.Text("TODO B4: the dialog", color=ft.Colors.ERROR), actions=[ft.TextButton("Close", on_click=lambda e: on_cancel())])


# ---- B5 -------------------------------------------------------------------
async def start_and_watch(page, machine: Machine, minutes: int, starting, set_saving, set_message, on_started):
    """Pressed Start. A double tap must NOT send two requests (Example 06):
        1. if starting.current is True, return at once; otherwise set it to
           True. Both BEFORE any await.
        2. set_saving(True), set_message("")
        3. async with httpx.AsyncClient(base_url=BASE_URL, timeout=5) as http:
               started = await start_machine(http, machine.id, minutes)
           then on_started(started), and a SnackBar
           f"{machine.label} started. We'll tell you when it's done."
        4. LaundryError: set_message(error.message)
           httpx.HTTPError: set_message("Can't reach the server. Try again.")
        5. In every case (finally): set_saving(False), starting.current = False"""
    # TODO B5
    return


# ===========================================================================
# Provided: the app
# ===========================================================================


@ft.component
def App():
    page = ft.context.page
    halls, set_halls = ft.use_state(None)             # None until loaded
    halls_error, set_halls_error = ft.use_state("")
    machines, set_machines = ft.use_state({})         # hall_id -> last good list
    errors, set_errors = ft.use_state({})             # hall_id -> latest error message
    updated, set_updated = ft.use_state({})           # hall_id -> when its list arrived
    checked_at, set_checked_at = ft.use_state(None)
    watched, set_watched = ft.use_state(frozenset())
    paused, set_paused = ft.use_state(False)
    now, set_now = ft.use_state(datetime.now())

    starting_machine, set_starting_machine = ft.use_state(None)   # the dialog's machine, or None
    minutes, set_minutes = ft.use_state(30)
    saving, set_saving = ft.use_state(False)
    message, set_message = ft.use_state("")
    starting = ft.use_ref(False)                      # B5's double-tap guard
    pending, set_pending = ft.use_state({})           # machines YOU started, until a poll confirms them

    # The polling loop lives for a long time, so it would only ever see the
    # values from the render that started it. Refs always hold the latest.
    latest = ft.use_ref({})
    watching = ft.use_ref(frozenset())
    latest.current = machines
    watching.current = watched

    async def load_halls():
        set_halls_error("")
        try:
            async with httpx.AsyncClient(base_url=BASE_URL, timeout=5) as http:
                set_halls(await get_halls(http))
        except LaundryError as error:
            set_halls_error(error.message)
        except httpx.HTTPError:
            set_halls_error(f"Can't reach the server at {BASE_URL}. Is it running?")

    def on_result(results: dict):
        """Called by poll() after each fetch_all()."""
        old = [m for ms in latest.current.values() for m in ms]
        good = {h: r for h, r in results.items() if not isinstance(r, LaundryError)}
        new = [m for ms in good.values() for m in ms]
        confirmed = {m.id for m in new if m.status == "running"}
        set_pending(lambda p: {i: m for i, m in p.items() if i not in confirmed})
        for m in newly_finished(old, new, watching.current):
            hall = next((h.name for h in halls if h.id == m.hall_id), "")
            page.show_dialog(ft.SnackBar(ft.Text(f"🧺 {m.label} in {hall} is done!"), duration=8000))
            set_watched(lambda w, mid=m.id: w - {mid})
        set_machines(lambda current: {**current, **good})
        set_updated(lambda current: {**current, **{h: datetime.now() for h in good}})
        set_errors({h: r.message for h, r in results.items() if isinstance(r, LaundryError)})
        set_checked_at(datetime.now())
        set_now(datetime.now())

    async def watch_halls():
        if not halls or paused:
            return
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=10) as http:      # one client for the whole loop
            await poll(lambda: fetch_all(http, [h.id for h in halls]), on_result, EVERY)

    async def tick():                                  # minutes left keep moving between polls
        while True:
            await asyncio.sleep(5)
            set_now(datetime.now())

    ft.use_effect(load_halls, [])
    ft.use_effect(watch_halls, [halls, paused])
    ft.use_effect(tick, [])

    def tap(machine: Machine):
        if machine.status == "free":
            set_starting_machine(machine)
            set_minutes(30)
            set_message("")
        elif machine.status == "running":
            on = machine.id not in watched
            set_watched(lambda w: w | {machine.id} if on else w - {machine.id})
            page.show_dialog(ft.SnackBar(ft.Text(
                f"Watching {machine.label}: we'll tell you when it's done." if on else f"Stopped watching {machine.label}.")))
        else:
            page.show_dialog(ft.SnackBar(ft.Text(f"{machine.label} is out of order.")))

    def started(machine: Machine):
        # Not straight into `machines`: a poll that was already on its way still
        # says this machine is free. newly_finished() would see running -> free and
        # announce it done at once. So it waits in `pending` until a poll confirms it.
        set_pending(lambda p: {**p, machine.id: machine})
        set_watched(lambda w: w | {machine.id})
        set_starting_machine(None)
        set_now(datetime.now())

    hall_names = {h.id: h.name for h in halls or []}
    ft.use_dialog(
        start_dialog(
            starting_machine, hall_names.get(starting_machine.hall_id, ""), minutes, saving, message,
            on_minutes=set_minutes,
            on_start=lambda: start_and_watch(page, starting_machine, minutes, starting, set_saving, set_message, started),
            on_cancel=lambda: set_starting_machine(None),
        )
        if starting_machine is not None
        else None
    )

    if halls is None:
        body = [ft.Text(halls_error, color=ft.Colors.ERROR) if halls_error else ft.ProgressRing(),
                *([ft.FilledButton("Retry", icon=ft.Icons.REFRESH, on_click=load_halls)] if halls_error else [])]
    else:
        body = []
        for hall in halls:
            shown = machines.get(hall.id)
            if shown is not None:
                shown = [pending.get(m.id, m) for m in shown]
            body += [hall_section(hall, shown, errors.get(hall.id, ""), updated.get(hall.id),
                                  now, watched, tap), ft.Divider(height=8)]

    return ft.View(
        route="/",
        scroll=ft.ScrollMode.AUTO,
        appbar=ft.AppBar(
            title=ft.Text("Laundry watch"),
            center_title=False,
            actions=[ft.IconButton(ft.Icons.PLAY_ARROW if paused else ft.Icons.PAUSE,
                                   tooltip="Resume" if paused else "Pause", on_click=lambda e: set_paused(not paused))],
        ),
        controls=[
            StatusLine(checked_at, paused),
            ft.Text("Tap a free machine to start it, or a running one to be told when it's done.",
                    size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            *body,
        ],
    )


def main(page: ft.Page):
    page.title = "Laundry watch"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.LIGHT_BLUE)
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
