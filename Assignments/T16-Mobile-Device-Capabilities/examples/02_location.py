"""
Example 02 - Location, Step by Step
===================================
The raw flet-geolocator API, one button per call, so you can see what
each one returns. (Later examples hide all this behind device.py.)

  1. PERMISSION
     Check     get_permission_status() and is_location_service_enabled():
               asks the device, never the user
     Ask       request_permission(): shows the system prompt, IF it still may
     Settings  open_app_settings() / open_location_settings() (not in a browser)

  2. WHERE AM I?
     Last known     get_last_known_position(): instant, but may be old (not in a browser)
     Current        get_current_position(): fresh, but can take seconds. Watch the timer
     Every reading has an ACCURACY in metres: the true spot is probably
     inside a circle that big. Phones outdoors: 3-10 m. Indoors, or a
     laptop using Wi-Fi: 20 m to several km.

  3. FOLLOW ME
     Setting on_position_change starts a stream of positions; setting it
     back to None stops it. distance_filter: only report after moving
     that many metres (fewer updates, less battery).
     Each row shows the distance from the reading before, measured twice:
     by the plugin (distance_between) and by distance_m() in device.py.

Try:
  * In a browser: press Current. The browser asks. Say "Block", then
    press Check: DENIED_FOREVER (after "Block") vs DENIED (before asking).
    Undo it with the icon left of the address bar.
  * On your phone (flet run --android ...): deny once, then press Ask
    again. Android asks a second time; iOS doesn't. Then Open Settings.
  * Follow me on a phone, outdoors, and walk 50 m. Try each distance filter.

Run it:
    flet run --web examples/02_location.py
    flet run --android examples/02_location.py
"""

import asyncio
import time
from datetime import datetime, timezone

import flet as ft
import flet_geolocator as ftg

from device import accuracy_words, distance_m, format_accuracy, format_coords, maps_url

ACCURACY_CHOICES = {
    "Low": ftg.GeolocatorPositionAccuracy.LOW,       # Wi-Fi / phone masts: quick, cheap, ~100s of m
    "High": ftg.GeolocatorPositionAccuracy.HIGH,     # satellites when possible: slower, more battery
}


def age_text(when: datetime | None) -> str:
    if when is None:
        return "time unknown"
    seconds = (datetime.now(timezone.utc) - when).total_seconds()
    if seconds < 5:
        return "just now"
    if seconds < 90:
        return f"{seconds:.0f} s ago"
    if seconds < 5400:
        return f"{seconds / 60:.0f} min ago"
    return f"{seconds / 3600:.1f} h ago"


def section(title: str, *controls: ft.Control) -> ft.Card:
    return ft.Card(content=ft.Container(padding=16, content=ft.Column(tight=True, spacing=10, controls=[
        ft.Text(title, weight=ft.FontWeight.BOLD, size=16), *controls,
    ])))


def position_view(label: str, p: ftg.GeolocatorPosition | None, took: float | None) -> ft.Control:
    if p is None:
        return ft.Text(f"{label}: nothing yet", color=ft.Colors.ON_SURFACE_VARIANT)
    extras = []
    if p.altitude:
        extras.append(f"altitude {p.altitude:.0f} m")
    if p.speed:
        extras.append(f"speed {p.speed:.1f} m/s")
    if p.mocked:
        extras.append("MOCKED (a fake-GPS app)")
    return ft.Column(tight=True, spacing=2, controls=[
        ft.Text(f"{label}" + (f" · took {took:.1f} s" if took is not None else ""), color=ft.Colors.ON_SURFACE_VARIANT),
        ft.Text(format_coords(p.latitude, p.longitude), size=18, weight=ft.FontWeight.BOLD, selectable=True),
        ft.Text(f"{format_accuracy(p.accuracy or 0)} · {accuracy_words(p.accuracy or 0)} · {age_text(p.timestamp)}"),
        ft.Text(" · ".join(extras), size=12, color=ft.Colors.ON_SURFACE_VARIANT, visible=bool(extras)),
        ft.TextButton("Open in a map", icon=ft.Icons.MAP_OUTLINED, url=maps_url(p.latitude, p.longitude)),
    ])


@ft.component
def App():
    page = ft.context.page
    geo = ft.use_ref(lambda: ftg.Geolocator()).current     # one Geolocator for the life of the app

    status, set_status = ft.use_state(None)                 # GeolocatorPermissionStatus
    service_on, set_service_on = ft.use_state(None)
    note, set_note = ft.use_state("")                       # the last thing that happened
    busy, set_busy = ft.use_state("")                       # which call is running
    started, set_started = ft.use_state(0.0)
    last_known, set_last_known = ft.use_state(None)
    current, set_current = ft.use_state(None)
    took, set_took = ft.use_state(None)
    accuracy_name, set_accuracy_name = ft.use_state("High")
    following, set_following = ft.use_state(False)
    filter_m, set_filter_m = ft.use_state(0)
    trail, set_trail = ft.use_state([])                     # newest first: (position, plugin_m, ours_m)
    errors, set_errors = ft.use_state(0)
    now, set_now = ft.use_state(time.monotonic())

    last_position = ft.use_ref(None)                        # for "distance from the reading before"

    async def tick():                                       # redraw the timer, only while a call runs
        while busy:
            await asyncio.sleep(0.2)
            set_now(time.monotonic())

    ft.use_effect(tick, [busy])

    def config() -> ftg.GeolocatorConfiguration:
        return ftg.GeolocatorConfiguration(accuracy=ACCURACY_CHOICES[accuracy_name], distance_filter=filter_m)

    async def call(name: str, job):
        """Run one geolocator call, show what it returned or raised."""
        set_busy(name)
        set_started(time.monotonic())
        try:
            return await job()
        except Exception as ex:
            set_note(f"{name}: {type(ex).__name__}: {ex}")
        finally:
            set_busy("")

    async def refresh_status():
        set_service_on(await geo.is_location_service_enabled())
        s = await geo.get_permission_status()
        set_status(s)
        return s

    async def check(e=None):
        async def job():
            s = await refresh_status()
            set_note(f"get_permission_status() -> {s.name}")
        await call("Check", job)

    async def ask(e):
        async def job():
            s = await geo.request_permission()
            set_status(s)
            set_note(f"request_permission() -> {s.name}")
        await call("Ask", job)

    async def open_settings(e, which):
        async def job():
            ok = await (geo.open_app_settings() if which == "app" else geo.open_location_settings())
            set_note(f"open_{which}_settings() -> {ok}. Come back and press Check.")
        await call("Settings", job)

    async def get_last_known(e):
        async def job():
            p = await geo.get_last_known_position()
            set_last_known(p)
            set_note("get_last_known_position() -> " + ("None (nothing cached)" if p is None else "a position"))
        await call("Last known", job)

    async def get_current(e):
        async def job():
            t0 = time.monotonic()
            p = await geo.get_current_position(config())
            set_took(time.monotonic() - t0)
            set_current(p)
            set_note(f"get_current_position() -> accuracy {format_accuracy(p.accuracy or 0)}")
            await refresh_status()                          # the call may have asked for permission
        await call("Current", job)

    async def moved(e: ftg.GeolocatorPositionChangeEvent):
        p = e.position
        before, last_position.current = last_position.current, p
        plugin_m = ours_m = None
        if before is not None:
            ours_m = distance_m(before.latitude, before.longitude, p.latitude, p.longitude)
            plugin_m = await geo.distance_between(before.latitude, before.longitude, p.latitude, p.longitude)
        set_trail(lambda old: [(p, plugin_m, ours_m)] + old[:19])

    def failed(e):
        set_errors(lambda n: n + 1)
        set_note(f"on_error: {e.data}")

    def follow(on: bool):
        geo.configuration = config()
        geo.on_position_change = moved if on else None      # a handler starts the stream, None stops it
        geo.on_error = failed if on else None
        geo.update()
        set_following(on)
        if on:
            set_trail([])
            last_position.current = None

    def change_filter(m: int):
        set_filter_m(m)
        if following:                                       # restart the stream with the new filter
            geo.configuration = ftg.GeolocatorConfiguration(accuracy=ACCURACY_CHOICES[accuracy_name], distance_filter=m)
            geo.update()

    ft.use_effect(check, [])                                # Check once at start: it never prompts

    waiting = f" {now - started:.1f} s" if busy else ""
    spinner = lambda name: ft.ProgressRing(width=16, height=16, stroke_width=2) if busy == name else None
    status_name = "?" if status is None else status.name

    walked = sum(ours or 0 for _, _, ours in trail)
    trail_rows = [
        ft.Row(controls=[
            ft.Text(p.timestamp.astimezone().strftime("%H:%M:%S") if p.timestamp else "--", font_family="monospace", size=12),
            ft.Text(format_accuracy(p.accuracy or 0), size=12, width=60),
            ft.Text("start" if ours is None else f"+{ours:.1f} m (plugin {plugin:.1f})" if plugin is not None else f"+{ours:.1f} m",
                    size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ])
        for p, plugin, ours in trail
    ]

    return ft.View(
        route="/",
        appbar=ft.AppBar(title=ft.Text("Location"), center_title=False),
        scroll=ft.ScrollMode.AUTO,
        padding=12,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            section(
                "1. Permission",
                ft.Row(wrap=True, controls=[
                    ft.Text("Status:"), ft.Text(status_name, font_family="monospace", weight=ft.FontWeight.BOLD),
                    ft.Text("· location services:"),
                    ft.Text("?" if service_on is None else "on" if service_on else "OFF", weight=ft.FontWeight.BOLD),
                ]),
                ft.Row(wrap=True, spacing=8, controls=[
                    ft.OutlinedButton("Check", icon=spinner("Check") or ft.Icons.SEARCH, on_click=check),
                    ft.FilledButton("Ask", icon=ft.Icons.LOCATION_ON, on_click=ask, disabled=bool(busy)),
                    ft.OutlinedButton("App settings", icon=ft.Icons.SETTINGS, visible=not page.web,
                                      on_click=lambda e: open_settings(e, "app")),
                    ft.OutlinedButton("Location settings", icon=ft.Icons.TUNE, visible=not page.web,
                                      on_click=lambda e: open_settings(e, "location")),
                ]),
            ),
            section(
                "2. Where am I?",
                ft.Row(wrap=True, spacing=8, controls=[
                    ft.Text("Accuracy:"),
                    ft.SegmentedButton(
                        selected=[accuracy_name], show_selected_icon=False,
                        segments=[ft.Segment(value=n, label=ft.Text(n)) for n in ACCURACY_CHOICES],
                        on_change=lambda e: set_accuracy_name(e.control.selected[0]),
                    ),
                ]),
                ft.Row(wrap=True, spacing=8, controls=[
                    ft.OutlinedButton("Last known", icon=ft.Icons.HISTORY, visible=not page.web,
                                      on_click=get_last_known, disabled=bool(busy)),
                    ft.FilledButton("Current" + (waiting if busy == "Current" else ""),
                                    icon=ft.Icons.MY_LOCATION, on_click=get_current, disabled=bool(busy)),
                    spinner("Current") or ft.Container(),
                ]),
                position_view("Last known", last_known, None) if not page.web else ft.Container(),
                position_view("Current", current, took),
            ),
            section(
                "3. Follow me",
                ft.Switch(label="Follow my position (on_position_change)", value=following,
                          on_change=lambda e: follow(e.control.value)),
                ft.Row(wrap=True, spacing=6, controls=[
                    ft.Text("Report every:"),
                    *[ft.Chip(label=ft.Text("any move" if m == 0 else f"{m} m"), selected=filter_m == m,
                              show_checkmark=False, on_select=lambda e, m=m: change_filter(m)) for m in (0, 10, 50)],
                ]),
                ft.Text(f"{len(trail)} readings · walked about {walked:.0f} m" + (f" · {errors} errors" if errors else ""),
                        color=ft.Colors.ON_SURFACE_VARIANT),
                *trail_rows,
            ),
            ft.Container(
                padding=12, border_radius=8, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                content=ft.Text(note or "Press a button.", font_family="monospace", size=12, selectable=True),
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "Location"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BROWN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
