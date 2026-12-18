"""
Example 07 - Practical: Campus Pulse, a Live Data Dashboard
===========================================================
(Start the server first: python server/live_api.py)

Everything in this module, in one screen that keeps itself up to date:

    Weather      every 15 s, with the last hour as a sparkline (every 60 s)
    Occupancy    every 10 s: how full the library, gym... are
    Buses        every 30 s, but the countdowns tick EVERY SECOND on the phone
    Parking      every 20 s
    Feed         a stream that reconnects by itself if it drops

DECISIONS WORTH NOTICING

* ONE CUSTOM HOOK FOR "KEEP THIS FRESH". use_live(fetch, every, ...)
  holds the data, the error, when it was updated, and the polling loop
  (Example 04). Each card calls it, so each card fetches, fails and
  recovers ON ITS OWN, and a slow bus server never holds up the weather.
  Because each card's loop starts when the card appears, the first load
  happens all at once (Example 02) without asking for it.

* POLL THE DATA, TICK THE CLOCK LOCALLY. The server says WHEN a bus
  arrives, not "in 4 minutes". The phone counts down with use_clock(1),
  so the countdown moves every second while the timetable is fetched
  every 30. Fewer requests, smoother screen.

* OLD DATA BEATS NO DATA. When an update fails, the card keeps what it
  had, and its footer says so in red: "Couldn't update · showing 14:05".
  Only a card that never loaded shows just the error.

* PAUSE MEANS STOP, NOT HIDE. ⏸ ends every loop and closes the stream
  (the effects depend on `paused`, so Flet cancels them). ⟳ "Refresh all"
  bumps a number the effects depend on: each loop restarts and fetches
  at once. When the app is in the background, the loops wait at
  page.wait_until_visible() and the stream closes.

Try it with a misbehaving server:
    python server/live_api.py --fail-rate 0.3
Stop the server for a while, then start it again: every card recovers.

Run it:
    flet run examples/07_campus_pulse.py
"""

import asyncio
from dataclasses import dataclass
from datetime import datetime

import flet as ft
from live_client import (LiveError, ago_text, backoff, countdown_text, feed, get_buses, get_history,
                         get_occupancy, get_parking, get_weather)
from live_ui import dash_card, sparkline, use_clock

WIDE = {"xs": 12, "md": 6}


# ===========================================================================
# The custom hook
# ===========================================================================


@dataclass(frozen=True)
class Live:
    data: object                    # the last good answer, or None
    error: str                      # why the last try failed, or ""
    updated_at: datetime | None     # when `data` arrived
    busy: bool                      # a request is out right now
    every: float


def use_live(fetch, every: float, paused: bool, refresh_token: int) -> Live:
    """Keep `await fetch()` fresh: fetch now, then every `every` seconds,
    backing off after failures. Keeps the last good data when a try fails.
    Stops while `paused`; restarts (and fetches at once) when
    `refresh_token` changes. Waits while the app is hidden."""
    page = ft.context.page
    data, set_data = ft.use_state(None)
    error, set_error = ft.use_state("")
    updated_at, set_updated_at = ft.use_state(None)
    busy, set_busy = ft.use_state(False)

    async def loop():
        set_busy(False)                 # in case the last loop was cancelled mid-request
        if paused:
            return
        failures = 0
        while True:
            await page.wait_until_visible()
            set_busy(True)
            try:
                data = await fetch()
            except LiveError as e:
                set_busy(False)
                set_error(e.message)
                failures += 1
            else:
                set_busy(False)
                set_data(data)
                set_updated_at(datetime.now())
                set_error("")
                failures = 0
            # No `finally: set_busy(False)`: when the card goes away, Flet cancels
            # this loop, and there's no card left to update.
            await asyncio.sleep(backoff(failures, every, cap=max(60, every)))

    ft.use_effect(loop, [paused, refresh_token])
    return Live(data, error, updated_at, busy, every)


# ===========================================================================
# Pieces shared by the cards
# ===========================================================================


@ft.component
def Freshness(live: Live, paused: bool):
    """The footer line. It has its own clock, so only it re-renders each second."""
    now = use_clock(1)
    if live.error and live.data is not None:
        return ft.Text(f"Couldn't update: {live.error} · showing {live.updated_at:%H:%M:%S}",
                       size=12, color=ft.Colors.ERROR)
    if paused:
        return ft.Text("Paused", size=12, color=ft.Colors.ON_SURFACE_VARIANT)
    if live.updated_at is None:
        return ft.Text("Loading…" if not live.error else "Trying again soon…", size=12, color=ft.Colors.ON_SURFACE_VARIANT)
    return ft.Text(f"Updated {ago_text(live.updated_at, now)} · every {live.every:g} s",
                   size=12, color=ft.Colors.ON_SURFACE_VARIANT)


def live_card(title: str, icon, live: Live, paused: bool, draw, col=WIDE) -> ft.Control:
    """A card for a Live value: a spinner until the first answer, the error if
    there's never been one, otherwise draw(data). Then the footer."""
    if live.data is not None:
        body = draw(live.data)
    elif live.error:
        body = ft.Text(live.error, color=ft.Colors.ERROR)
    else:
        body = ft.Container(height=48, alignment=ft.Alignment.CENTER_LEFT, content=ft.ProgressRing(width=20, height=20))
    return dash_card(title, icon, ft.Column(spacing=8, controls=[body, Freshness(live, paused)]),
                     busy=live.busy and live.data is not None, col=col)


def fill_color(fill: float):
    return ft.Colors.ERROR if fill >= 0.9 else ft.Colors.TERTIARY if fill >= 0.7 else ft.Colors.PRIMARY


# ===========================================================================
# The cards
# ===========================================================================


@ft.component
def WeatherCard(paused: bool, token: int):
    weather = use_live(get_weather, 15, paused, token)
    history = use_live(lambda: get_history(60), 60, paused, token)

    def draw(w):
        temps = [r.temp_c for r in history.data or []]
        return ft.Column(spacing=4, controls=[
            ft.Row(vertical_alignment=ft.CrossAxisAlignment.END, controls=[
                ft.Text(f"{w.temp_c:.1f}°C", theme_style=ft.TextThemeStyle.DISPLAY_SMALL),
                ft.Text(w.condition, theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
            ]),
            ft.Text(f"Feels like {w.feels_like_c:.1f}°C · humidity {w.humidity}% · wind {w.wind_kph:g} km/h",
                    color=ft.Colors.ON_SURFACE_VARIANT, size=13),
            sparkline(temps, width=300, height=44) if len(temps) > 1 else ft.Container(height=44),
            ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, width=300, controls=[
                ft.Text(f"{min(temps):.1f}° – {max(temps):.1f}° in the last hour" if temps else "", size=11,
                        color=ft.Colors.ON_SURFACE_VARIANT),
            ]),
        ])

    return live_card("Weather", ft.Icons.WB_SUNNY_OUTLINED, weather, paused, draw)


@ft.component
def OccupancyCard(paused: bool, token: int):
    live = use_live(get_occupancy, 10, paused, token)

    def draw(places):
        rows = []
        for p in places:
            word = "Nearly full" if p.fill >= 0.9 else "Busy" if p.fill >= 0.7 else "Quiet" if p.fill < 0.3 else ""
            rows.append(ft.Column(spacing=2, controls=[
                ft.Row(controls=[ft.Text(p.name, expand=True), ft.Text(word, size=12, color=fill_color(p.fill)),
                                 ft.Text(f"{p.count} / {p.capacity}", size=12, color=ft.Colors.ON_SURFACE_VARIANT)]),
                ft.ProgressBar(value=p.fill, color=fill_color(p.fill), border_radius=3),
            ]))
        return ft.Column(spacing=8, controls=rows)

    return live_card("Occupancy", ft.Icons.GROUPS_OUTLINED, live, paused, draw)


@ft.component
def BusesCard(paused: bool, token: int):
    live = use_live(get_buses, 30, paused, token)
    now = use_clock(1)                              # the countdowns tick here, without requests

    def draw(buses):
        coming = [b for b in buses if (b.arrives_at - now).total_seconds() > -30][:5]
        if not coming:
            return ft.Text("No buses due.", color=ft.Colors.ON_SURFACE_VARIANT)
        return ft.Column(spacing=0, controls=[
            ft.ListTile(
                dense=True, content_padding=0,
                leading=ft.CircleAvatar(content=ft.Text(b.route), radius=16),
                title=ft.Text(b.destination),
                subtitle=ft.Text(f"{b.arrives_at:%H:%M}" + (f" · {b.late_minutes:g} min late" if b.late_minutes else ""),
                                 color=ft.Colors.ERROR if b.late_minutes >= 2 else None),
                trailing=ft.Text(countdown_text(b.arrives_at, now), theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
            )
            for b in coming
        ])

    return live_card("Buses · Library stop", ft.Icons.DIRECTIONS_BUS_OUTLINED, live, paused, draw)


@ft.component
def ParkingCard(paused: bool, token: int):
    live = use_live(get_parking, 20, paused, token)

    def draw(lots):
        return ft.Column(spacing=8, controls=[
            ft.Column(spacing=2, controls=[
                ft.Row(controls=[ft.Text(lot.name, expand=True),
                                 ft.Text("Full" if lot.free == 0 else f"{lot.free} free", size=12,
                                         color=fill_color(1 - lot.free / lot.total))]),
                ft.ProgressBar(value=1 - lot.free / lot.total, color=fill_color(1 - lot.free / lot.total), border_radius=3),
            ])
            for lot in lots
        ])

    return live_card("Parking", ft.Icons.LOCAL_PARKING, live, paused, draw)


@ft.component
def FeedCard(paused: bool, token: int):
    """A stream instead of polling, with its own reconnect loop."""
    page = ft.context.page
    items, set_items = ft.use_state([])
    status, set_status = ft.use_state("Connecting…")
    ok, set_ok = ft.use_state(False)

    async def listen():
        if paused:
            set_status("Paused")
            set_ok(False)
            return
        failures = 0
        while True:
            await page.wait_until_visible()
            set_status("Connecting…")
            try:
                async for item in feed(per_second=1):
                    if failures or not ok:
                        failures = 0
                        set_ok(True)
                        set_status("Live")
                    set_items(lambda current: [item, *current][:6])
                    if not page.app_visible:
                        break                       # nobody's looking: close the stream
                else:
                    raise LiveError("The stream ended")
                set_status("Paused while the app is hidden")
            except LiveError as e:
                delay = backoff(failures, 2, cap=30)
                failures += 1
                set_ok(False)
                set_status(f"Disconnected: {e.message} Reconnecting in {delay:g} s…")
                await asyncio.sleep(delay)

    ft.use_effect(listen, [paused, token])

    return dash_card(
        "Happening now", ft.Icons.SENSORS if ok else ft.Icons.SENSORS_OFF,
        ft.Column(spacing=6, controls=[
            *[ft.Row(controls=[ft.Text(f"{i.at:%H:%M:%S}", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                               ft.Text(i.text, size=13, expand=True)]) for i in items],
            ft.Text(status, size=12, color=ft.Colors.ON_SURFACE_VARIANT if ok or paused else ft.Colors.ERROR),
        ]),
        col=12,
    )


# ===========================================================================
# The app
# ===========================================================================


@ft.component
def App():
    paused, set_paused = ft.use_state(False)
    token, set_token = ft.use_state(0)

    return ft.View(
        route="/",
        scroll=ft.ScrollMode.AUTO,
        appbar=ft.AppBar(
            title=ft.Text("Campus pulse"),
            center_title=False,
            actions=[
                ft.IconButton(ft.Icons.PLAY_ARROW if paused else ft.Icons.PAUSE, tooltip="Resume" if paused else "Pause",
                              on_click=lambda e: set_paused(not paused)),
                ft.IconButton(ft.Icons.REFRESH, tooltip="Refresh all", disabled=paused,
                              on_click=lambda e: set_token(token + 1)),
            ],
        ),
        controls=[
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=4),
                content=ft.Text("Paused: nothing is being fetched." if paused else
                                "Live: each card keeps itself up to date.",
                                size=12, color=ft.Colors.TERTIARY if paused else ft.Colors.ON_SURFACE_VARIANT),
            ),
            ft.ResponsiveRow(spacing=8, run_spacing=8, controls=[
                WeatherCard(paused, token),
                OccupancyCard(paused, token),
                BusesCard(paused, token),
                ParkingCard(paused, token),
                FeedCard(paused, token),
            ]),
        ],
    )


def main(page: ft.Page):
    page.title = "Campus pulse"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_ORANGE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
