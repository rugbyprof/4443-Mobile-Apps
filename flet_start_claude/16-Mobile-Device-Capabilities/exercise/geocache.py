"""
Module 16 Exercise - Campus Geocache
====================================
A treasure hunt that works anywhere: press "Start here" and four
checkpoints are placed around where you're standing. The app shows how
far away the next one is and in which direction, and celebrates (a buzz,
a system notification) when you get there. Stuck? Ask for a hint, or
shake the phone.

Part A: the logic, without a screen. Check it with:
    python exercise/geocache.py --test

Part B: the app.
    flet run exercise/geocache.py                 desktop: the simulator walks for you
    flet run --android exercise/geocache.py       outdoors, on your phone, for real

Location comes from the composition root in main(): DeviceLocation on a
phone, SimulatedLocation anywhere else. Override with
    HUNT_LOCATION=device | simulator
"""

import asyncio
import math
import os
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

# The module's shared code lives in ../examples (device.py, device_ui.py)
EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
sys.path.insert(0, str(EXAMPLES))

import flet as ft  # noqa: E402

from device import (Access, DeviceLocation, Fix, LocationError, SimulatedLocation, distance_m,  # noqa: E402
                    format_accuracy, offset, support)
from device_ui import SimulatorPanel, access_card, use_simulator  # noqa: E402

RADIUS_M = 15                                  # how close counts as "there"


@dataclass(frozen=True)
class Checkpoint:
    """A checkpoint described RELATIVE to the start: so many metres north and east."""
    name: str
    north_m: float
    east_m: float
    hints: tuple[str, ...]


@dataclass(frozen=True)
class Target:
    """A checkpoint placed on the map: real coordinates."""
    name: str
    lat: float
    lon: float
    hints: tuple[str, ...]


COURSE = [
    Checkpoint("The lookout", 70, 10, ("Head roughly north.", "About a minute's walk.", "Look for the highest spot nearby.")),
    Checkpoint("The crossroads", 60, 90, ("Now east.", "Paths meet here.", "Stand where you could go four ways.")),
    Checkpoint("The quiet corner", -40, 110, ("South, then a little east.", "Away from the busy paths.")),
    Checkpoint("Back to base", 0, 0, ("Where it all began.", "You pressed Start here.")),
]


# ==========================================================================
# PART A: the logic
# ==========================================================================

def bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """A1: The direction from point 1 to point 2, in degrees clockwise from north: 0 to 360."""
    raise NotImplementedError  # TODO A1


POINTS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def compass_point(bearing: float) -> str:
    """A2: The nearest of the 8 compass points. Each covers 45°, centred on its direction:
    N is 337.5 up to (not including) 22.5; 22.5 is NE."""
    raise NotImplementedError  # TODO A2


def format_distance(metres: float) -> str:
    """A3: '8 m' below 1000 m (whole metres), '1.3 km' from 1000 m (one decimal)."""
    raise NotImplementedError  # TODO A3


def arrival(distance: float, accuracy: float, radius: float = RADIUS_M) -> str:
    """A4: How close are we, given that the fix itself is only good to ± accuracy?

        "found"   distance <= radius AND accuracy <= radius
        "unsure"  accuracy > radius AND distance <= accuracy   (the fix is too rough to tell)
        "close"   distance <= 3 * radius
        "far"     anything else
    Check them in that order."""
    raise NotImplementedError  # TODO A4


def build_course(start: tuple[float, float], course: list[Checkpoint]) -> list[Target]:
    """A5: Place each checkpoint relative to `start` (use offset() from device.py), in order."""
    raise NotImplementedError  # TODO A5


def next_hint(hints: tuple[str, ...], shown: int) -> tuple[str, int]:
    """A6: The next hint to show and the new count. When they've all been shown,
    return ("No more hints.", shown) without counting it."""
    raise NotImplementedError  # TODO A6


def best_fix(fixes: list[Fix], now: datetime, max_age_s: float = 30) -> Fix | None:
    """A7: From recent fixes, the one to trust: the MOST ACCURATE (smallest accuracy) among
    those at most max_age_s old. On a tie, the newer one. None if none are fresh."""
    raise NotImplementedError  # TODO A7


# ==========================================================================
# PART B: the app
# ==========================================================================

STATUS_LOOK = {
    "found": ("You're there!", ft.Icons.FLAG, ft.Colors.PRIMARY),
    "close": ("Getting close", ft.Icons.WHATSHOT, ft.Colors.TERTIARY),
    "far": ("Keep going", ft.Icons.DIRECTIONS_WALK, ft.Colors.ON_SURFACE_VARIANT),
    "unsure": ("Location too rough to tell", ft.Icons.GPS_NOT_FIXED, ft.Colors.ERROR),
}


def todo(text: str) -> ft.Control:
    return ft.Container(padding=12, border_radius=8, bgcolor=ft.Colors.ERROR_CONTAINER,
                        content=ft.Text(text, color=ft.Colors.ON_ERROR_CONTAINER))


def target_card(target: Target, number: int, total: int, here: Fix | None) -> ft.Control:
    """B1: Name and number, the distance (big), the direction as a compass point and
    an arrow, the arrival status, and how accurate the fix is."""
    return todo(f"TODO B1 target_card: {target.name}, distance, direction, status")


async def announce(target: Target, number: int, total: int, haptics: ft.HapticFeedback, notifications) -> str:
    """B2: Celebrate finding a checkpoint: a heavy buzz, and a system notification if
    `notifications` isn't None. Return the text for the SnackBar."""
    return f"TODO B2 announce: found {target.name}"


def hint_area(shown_hints: list[str], on_hint, can_shake: bool) -> ft.Control:
    """B3: The hints shown so far (numbered), a Hint button, and "or shake your phone"
    where shaking works."""
    return ft.Column(tight=True, controls=[todo(f"TODO B3 hint_area ({len(shown_hints)} shown)"),
                                          ft.OutlinedButton("Hint", on_click=on_hint)])


def progress_row(found: int, total: int) -> ft.Control:
    """B4: One circle per checkpoint: filled with a flag when found, outlined for the
    current one, faded for the rest."""
    return todo(f"TODO B4 progress_row: {found} of {total} found")


def finish_view(found_at: list[datetime], started_at: datetime, hints_used: int, on_restart) -> ft.Control:
    """B5: Well done; total time (minutes and seconds); the time of each checkpoint
    since the start; hints used; score = 100 per checkpoint - 10 per hint; Play again."""
    return ft.Column(tight=True, controls=[todo(f"TODO B5 finish_view: {len(found_at)} found, {hints_used} hints"),
                                          ft.FilledButton("Play again", on_click=on_restart)])


# --------------------------------------------------------------------------
# Provided: the App. You don't need to change it.
# --------------------------------------------------------------------------

@ft.component
def App(location):
    page = ft.context.page
    s = support(page)
    sim_version = use_simulator(location)

    access, set_access = ft.use_state(None)
    busy, set_busy = ft.use_state(False)
    message, set_message = ft.use_state("")
    targets, set_targets = ft.use_state(None)            # None until "Start here"
    found_at, set_found_at = ft.use_state([])
    started_at, set_started_at = ft.use_state(None)
    shown, set_shown = ft.use_state([])                   # hint texts shown for the CURRENT checkpoint
    hints_used, set_hints_used = ft.use_state(0)
    here, set_here = ft.use_state(None)
    recent = ft.use_ref(lambda: []).current               # the last few fixes, for best_fix()
    tasks = ft.use_ref(lambda: set()).current             # celebrations in progress (keep a reference)

    haptics = ft.use_ref(lambda: ft.HapticFeedback()).current
    notifications = ft.use_ref(lambda: _make_notifications()).current
    notify_ok, set_notify_ok = ft.use_state(False)

    async def check():
        set_access(await location.access())

    ft.use_effect(check, [sim_version])

    def got_fix(f: Fix):
        recent.append(f)
        del recent[:-10]
        try:
            set_here(best_fix(recent, datetime.now(timezone.utc)))
        except NotImplementedError:                       # A7 not done yet: use the newest fix
            set_here(f)

    def watch():
        if access is Access.ALLOWED:
            location.watch(got_fix)
        return lambda: location.watch(None)

    ft.use_effect(watch, [access])

    async def start(e=None):
        set_busy(True)
        set_message("")
        try:
            now = await location.access()
            if now is Access.ASK:
                now = await location.request()
            set_access(now)
            if now is not Access.ALLOWED:
                return
            f = await location.fix()
            if notifications is not None:
                try:
                    set_notify_ok(await notifications.request_permissions())
                except Exception:
                    set_notify_ok(False)
            recent.clear()
            got_fix(f)
            try:
                set_targets(build_course((f.lat, f.lon), COURSE))
            except NotImplementedError:
                set_message("Finish Part A first: python exercise/geocache.py --test")
                return
            set_found_at([])
            set_shown([])
            set_hints_used(0)
            set_started_at(datetime.now())
        except LocationError as ex:
            set_message(ex.message)
        finally:
            set_busy(False)

    def restart(e=None):
        set_targets(None)

    def take_hint(e=None):
        if not targets or len(found_at) >= len(targets):
            return
        try:
            text, count = next_hint(targets[len(found_at)].hints, len(shown))
        except NotImplementedError:
            text, count = "TODO A6 next_hint", len(shown)
        if count > len(shown):
            set_shown(lambda old: old + [text])
            set_hints_used(lambda n: n + 1)
        else:
            page.show_dialog(ft.SnackBar(ft.Text(text)))

    # The ShakeDetector is created ONCE, so its handler would be the take_hint of the first
    # render (when there was no hunt yet). It calls the latest take_hint through a ref instead.
    latest_take_hint = ft.use_ref(None)
    latest_take_hint.current = take_hint

    def make_shaker():
        return ft.ShakeDetector(on_shake=lambda e: latest_take_hint.current()) if s.motion else None

    ft.use_ref(make_shaker)                               # created once, only where shaking works

    async def celebrate(target: Target, number: int, total: int):
        text = await announce(target, number, total, haptics, notifications if notify_ok else None)
        page.show_dialog(ft.SnackBar(ft.Text(text)))

    # Found the current checkpoint? Runs after every render where `here` (or progress) changed.
    def check_arrival():
        if not targets or here is None or len(found_at) >= len(targets):
            return
        number = len(found_at) + 1
        target = targets[number - 1]
        try:
            if arrival(distance_m(here.lat, here.lon, target.lat, target.lon), here.accuracy) != "found":
                return
        except NotImplementedError:
            return
        set_found_at(found_at + [datetime.now()])
        set_shown([])
        # Celebrate in a task of its own: this effect re-runs (and an async effect would be
        # cancelled) as soon as found_at changes.
        task = asyncio.create_task(celebrate(target, number, len(targets)))
        tasks.add(task)
        task.add_done_callback(tasks.discard)

    ft.use_effect(check_arrival, [here, len(found_at), targets is None])

    if targets is None:
        body = [
            ft.Icon(ft.Icons.TRAVEL_EXPLORE, size=64, color=ft.Colors.PRIMARY),
            ft.Text("Campus geocache", size=24, weight=ft.FontWeight.BOLD),
            ft.Text(f"{len(COURSE)} checkpoints will be placed around the spot where you press Start. "
                    "Go outside: satellites can't see you indoors.", text_align=ft.TextAlign.CENTER),
            access_card(access, busy, on_ask=start, on_settings=lambda e: location.open_settings(),
                        can_open_settings=not page.web, why="to place the checkpoints and guide you to them")
            if access is not Access.ALLOWED else
            ft.FilledButton(ft.ProgressRing(width=16, height=16, stroke_width=2) if busy else "Start here",
                            icon=None if busy else ft.Icons.PLAY_ARROW, on_click=start, disabled=busy),
            ft.Text(message, color=ft.Colors.ERROR, visible=bool(message)),
        ]
    elif len(found_at) >= len(targets):
        body = [finish_view(found_at, started_at, hints_used, restart)]
    else:
        current = targets[len(found_at)]
        body = [
            progress_row(len(found_at), len(targets)),
            target_card(current, len(found_at) + 1, len(targets), here),
            hint_area(shown, take_hint, s.motion),
            ft.TextButton("Give up and start again", icon=ft.Icons.RESTART_ALT, on_click=restart),
        ]
    if location.simulated:
        body.append(SimulatorPanel(location, step_m=10))

    return ft.View(
        route="/",
        appbar=ft.AppBar(title=ft.Text("Geocache"), center_title=False),
        scroll=ft.ScrollMode.AUTO, padding=16, spacing=16,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=body,
    )


def _make_notifications():
    try:
        import flet_notifications as ftn
        return ftn.Notifications()
    except ImportError:                                   # pip install flet-notifications
        return None


def main(page: ft.Page):
    page.title = "Geocache"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.AMBER)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    choice = os.environ.get("HUNT_LOCATION", "auto")
    use_device = choice == "device" or (choice == "auto" and support(page).mobile)
    location = DeviceLocation() if use_device else SimulatedLocation(seed=None, jitter_m=1.0)
    page.render_views(App, location)


# ==========================================================================
# Self-test: python exercise/geocache.py --test
# ==========================================================================

def run_tests() -> None:
    from device import START

    results = []

    def check(name, fn):
        try:
            ok = bool(fn())
            results.append((name, ok, ""))
        except NotImplementedError:
            results.append((name, False, "not done yet"))
        except Exception as ex:
            results.append((name, False, f"{type(ex).__name__}: {ex}"))

    n_lat, n_lon = offset(*START, north_m=100)
    e_lat, e_lon = offset(*START, east_m=100)
    s_lat, s_lon = offset(*START, north_m=-100)
    w_lat, w_lon = offset(*START, east_m=-100)
    near = lambda a, b, tol=0.5: abs(a - b) <= tol

    check("A1 bearing: north is 0°, east is 90°",
          lambda: near(bearing_deg(*START, n_lat, n_lon), 0) and near(bearing_deg(*START, e_lat, e_lon), 90))
    check("A1 bearing: south is 180°, west is 270° (never negative)",
          lambda: near(bearing_deg(*START, s_lat, s_lon), 180) and near(bearing_deg(*START, w_lat, w_lon), 270))
    check("A2 compass_point: 0 N, 44 NE, 90 E, 200 S, 22.5 NE, 337.5 N, 359 N, 292 W",
          lambda: [compass_point(b) for b in (0, 44, 90, 200, 22.5, 337.5, 359, 292)]
          == ["N", "NE", "E", "S", "NE", "N", "N", "W"])
    check("A3 format_distance: 7.6 -> '8 m', 999.4 -> '999 m', 1000 -> '1.0 km', 1260 -> '1.3 km'",
          lambda: [format_distance(m) for m in (7.6, 999.4, 1000, 1260)] == ["8 m", "999 m", "1.0 km", "1.3 km"])
    check("A4 arrival: found, close, far",
          lambda: (arrival(8, 5), arrival(30, 5), arrival(100, 5)) == ("found", "close", "far"))
    check("A4 arrival: a rough fix is 'unsure', not 'found'",
          lambda: (arrival(5, 30), arrival(40, 60), arrival(500, 60)) == ("unsure", "unsure", "far"))

    def a5():
        targets = build_course(START, COURSE)
        first = targets[0]
        d = distance_m(*START, first.lat, first.lon)
        return ([t.name for t in targets] == [c.name for c in COURSE]
                and near(d, math.hypot(COURSE[0].north_m, COURSE[0].east_m), 0.1)
                and targets[-1].lat == START[0] and targets[-1].hints == COURSE[-1].hints)

    check("A5 build_course: names in order, first one ~70.7 m away, last one at the start", a5)
    check("A6 next_hint: in order, then 'No more hints.' without counting",
          lambda: (next_hint(("a", "b"), 0), next_hint(("a", "b"), 1), next_hint(("a", "b"), 2))
          == (("a", 1), ("b", 2), ("No more hints.", 2)))

    now = datetime(2026, 12, 17, 12, 0, 0, tzinfo=timezone.utc)
    at = lambda s: now - timedelta(seconds=s)
    fixes = [Fix(1, 1, 30, at(5)), Fix(2, 2, 8, at(20)), Fix(3, 3, 4, at(45)), Fix(4, 4, 8, at(2))]
    check("A7 best_fix: most accurate among fresh fixes; a tie goes to the newer",
          lambda: best_fix(fixes, now) == fixes[3] and best_fix(fixes[:3], now) == fixes[1])
    check("A7 best_fix: None when nothing is fresh, and an empty list is fine",
          lambda: best_fix([Fix(1, 1, 5, at(60))], now) is None and best_fix([], now) is None)

    for name, ok, why in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"   ({why})" if why and not ok else ""))
    passed = sum(ok for _, ok, _ in results)
    print(f"\n{passed}/{len(results)} passed")
    if passed == len(results):
        print("Part A done. Now: flet run exercise/geocache.py")


if __name__ == "__main__":
    if "--test" in sys.argv:
        run_tests()
    else:
        ft.run(main)
