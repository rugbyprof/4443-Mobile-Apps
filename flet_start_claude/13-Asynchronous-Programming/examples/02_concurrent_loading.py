"""
Example 02 - Loading a Dashboard: One by One, or All at Once
============================================================
(Start the server first: python server/live_api.py)

A dashboard needs four things from the server. Each takes a while:

    weather 0.4 s · occupancy 0.6 s · parking 0.8 s · buses 1.0 s

ONE BY ONE: each request waits for the one before it.
    weather = await get_weather()
    places = await get_occupancy()       # ...only asked once the weather has come back
    ...                                  # total: 0.4 + 0.6 + 0.8 + 1.0 = 2.8 s

ALL AT ONCE: ask for all four, then wait for all four.
    weather, places, lots, buses = await asyncio.gather(
        get_weather(), get_occupancy(), get_parking(), get_buses())
                                         # total: the slowest one, about 1.0 s

The timeline draws each request as a bar, from when it was asked to when
it was answered. One by one makes a staircase; all at once, the bars
start together.

WHEN ONE FAILS (switch on "Parking server down"):
    All or nothing     gather() raises, and the whole dashboard shows an error,
                       even though three of the four answers were fine.
    Each on its own    each card shows its own data as soon as it arrives, or
                       its own error. gather(..., return_exceptions=True) gives
                       you each result OR its exception, in order.
For a dashboard, "each on its own" is almost always right: three good
cards beat one error message.

Run it:
    flet run examples/02_concurrent_loading.py
"""

import asyncio
import time
from datetime import datetime

import flet as ft
from live_client import LiveError, countdown_text, get_buses, get_occupancy, get_parking, get_weather
from live_ui import dash_card

SOURCES = [
    ("Weather", ft.Icons.WB_SUNNY_OUTLINED),
    ("Occupancy", ft.Icons.GROUPS_OUTLINED),
    ("Parking", ft.Icons.LOCAL_PARKING),
    ("Buses", ft.Icons.DIRECTIONS_BUS_OUTLINED),
]
SCALE = 3.5          # the timeline shows 0-3.5 s
TRACK = 220          # its width in pixels


def fetcher(name: str, parking_down: bool):
    """The request for one card, as a function that returns a coroutine."""
    return {
        "Weather": lambda: get_weather(),
        "Occupancy": lambda: get_occupancy(),
        "Parking": lambda: get_parking(fail=1) if parking_down else get_parking(),
        "Buses": lambda: get_buses(),
    }[name]


def summary(name: str, data) -> ft.Control:
    """A few lines about each source's data."""
    if name == "Weather":
        return ft.Text(f"{data.temp_c:.1f}°C · {data.condition}", theme_style=ft.TextThemeStyle.TITLE_LARGE)
    if name == "Occupancy":
        return ft.Column(spacing=2, controls=[ft.Text(f"{p.name}: {p.count} of {p.capacity}") for p in data[:3]])
    if name == "Parking":
        return ft.Column(spacing=2, controls=[ft.Text(f"{lot.name}: {lot.free} free") for lot in data[:3]])
    now = datetime.now()
    return ft.Column(spacing=2, controls=[ft.Text(f"{b.route} → {b.destination}: {countdown_text(b.arrives_at, now)}")
                                          for b in data[:3]])


def timeline_row(name: str, entry, elapsed: float) -> ft.Control:
    """One request as a bar: from when it was asked to when it was answered."""
    bars = []
    if entry:
        start, end, ok = entry
        stop = end if end is not None else elapsed
        bars.append(ft.Container(
            left=start / SCALE * TRACK, top=2, height=16, border_radius=4,
            width=max(2, (min(stop, SCALE) - start) / SCALE * TRACK),
            bgcolor=ft.Colors.TERTIARY if end is None else ft.Colors.PRIMARY if ok else ft.Colors.ERROR,
        ))
    label = "" if not entry else "…" if entry[1] is None else f"{entry[1] - entry[0]:.1f} s" + ("" if entry[2] else " ✕")
    return ft.Row(
        spacing=8,
        controls=[
            ft.Text(name, width=74, size=13),
            ft.Container(width=TRACK, height=20, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST, border_radius=4,
                         content=ft.Stack(bars, width=TRACK, height=20)),
            ft.Text(label, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ],
    )


@ft.component
def App():
    together, set_together = ft.use_state(False)
    each_own, set_each_own = ft.use_state(True)
    parking_down, set_parking_down = ft.use_state(False)

    loading, set_loading = ft.use_state(False)
    timeline, set_timeline = ft.use_state({})       # name -> (start, end or None, ok or None)
    cards, set_cards = ft.use_state({})             # name -> data, or a LiveError
    whole_error, set_whole_error = ft.use_state("")
    total, set_total = ft.use_state(None)
    elapsed, set_elapsed = ft.use_state(0.0)
    t0 = ft.use_ref(0.0)

    def since() -> float:
        return time.perf_counter() - t0.current

    async def track(name: str):
        """Ask for one source, and draw its bar while it's out."""
        set_timeline(lambda t: {**t, name: (since(), None, None)})
        try:
            data = await fetcher(name, parking_down)()
        except LiveError:
            set_timeline(lambda t: {**t, name: (t[name][0], since(), False)})
            raise
        set_timeline(lambda t: {**t, name: (t[name][0], since(), True)})
        return data

    async def track_and_show(name: str):
        """Each on its own: show this card as soon as ITS answer comes."""
        try:
            data = await track(name)
        except LiveError as error:
            data = error
        set_cards(lambda c: {**c, name: data})

    async def load():
        set_loading(True)
        set_timeline({})
        set_cards({})
        set_whole_error("")
        set_total(None)
        t0.current = time.perf_counter()
        names = [name for name, _ in SOURCES]
        try:
            if each_own:
                if together:
                    await asyncio.gather(*[track_and_show(n) for n in names])
                else:
                    for n in names:
                        await track_and_show(n)
            else:                                   # all or nothing
                if together:
                    results = await asyncio.gather(*[track(n) for n in names])
                else:
                    results = [await track(n) for n in names]
                set_cards(dict(zip(names, results)))
        except LiveError as error:
            set_whole_error(f"Couldn't load the dashboard: {error.message}")
        finally:
            set_total(since())
            set_loading(False)

    async def tick():
        """While loading, redraw the timeline often, so the bars grow."""
        while loading:
            set_elapsed(since())
            await asyncio.sleep(0.05)

    ft.use_effect(tick, [loading])
    ft.use_effect(load, [])

    def card(name, icon):
        data = cards.get(name)
        if isinstance(data, LiveError):
            body, footer = ft.Text(data.message, color=ft.Colors.ERROR), ""
        elif data is None:
            body, footer = ft.Text("…" if loading else "—", color=ft.Colors.ON_SURFACE_VARIANT), ""
        else:
            body, footer = summary(name, data), ""
        return dash_card(name, icon, body, footer, busy=loading and name in timeline and timeline[name][1] is None,
                         col={"xs": 12, "sm": 6})

    return ft.View(
        route="/",
        scroll=ft.ScrollMode.AUTO,
        appbar=ft.AppBar(title=ft.Text("Loading a dashboard"), center_title=False),
        controls=[
            ft.SegmentedButton(
                selected=["together" if together else "one"],
                show_selected_icon=False,
                segments=[ft.Segment(value="one", label=ft.Text("One by one")),
                          ft.Segment(value="together", label=ft.Text("All at once"))],
                on_change=lambda e: set_together(e.control.selected[0] == "together"),
            ),
            ft.SegmentedButton(
                selected=["each" if each_own else "all"],
                show_selected_icon=False,
                segments=[ft.Segment(value="all", label=ft.Text("All or nothing")),
                          ft.Segment(value="each", label=ft.Text("Each on its own"))],
                on_change=lambda e: set_each_own(e.control.selected[0] == "each"),
            ),
            ft.Switch(label="Parking server down", value=parking_down, on_change=lambda e: set_parking_down(e.control.value)),
            ft.FilledButton("Load", icon=ft.Icons.DOWNLOAD, disabled=loading, on_click=load),
            ft.Column(spacing=4, controls=[timeline_row(name, timeline.get(name), elapsed) for name, _ in SOURCES]),
            ft.Text(f"Total: {total:.1f} s" if total is not None else "Loading…" if loading else "",
                    theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
            ft.Container(
                visible=bool(whole_error), padding=12, border_radius=8, bgcolor=ft.Colors.ERROR_CONTAINER,
                content=ft.Text(whole_error, color=ft.Colors.ON_ERROR_CONTAINER),
            ),
            ft.ResponsiveRow(visible=not whole_error, controls=[card(name, icon) for name, icon in SOURCES]),
        ],
    )


def main(page: ft.Page):
    page.title = "Loading a dashboard"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_ORANGE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
