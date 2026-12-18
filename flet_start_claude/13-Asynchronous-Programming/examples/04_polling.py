"""
Example 04 - Live Data by Polling
=================================
(Start the server first: python server/live_api.py)

POLLING: ask the server again every few seconds. It's the simplest way
to keep a screen up to date, and the right one when data changes
slowly (weather, occupancy, a bus timetable).

The loop is an async EFFECT that depends on the settings:

    async def poll():
        while True:
            await page.wait_until_visible()    # paused while the app is hidden
            ok = await refresh()
            failures = 0 if ok else failures + 1
            await asyncio.sleep(backoff(failures, every))

    ft.use_effect(poll, [every, trouble])

Change "Refresh every" and watch the log: Flet CANCELS the old loop
(CancelledError at its `await asyncio.sleep`) and starts a new one. Leave
the screen and it's cancelled too. No loop is ever left running for a
screen that isn't there.

Careful: when a loop is cancelled because its screen has gone, there is
no screen to update. So a cancelled effect cleans up connections and
files, never state: no set_...() in its `except CancelledError` or
`finally`. (Here, each new loop reports that the old one was cancelled.)

Four details that make a poller behave:

  * BACK OFF ON FAILURE. Switch on "Server trouble": the wait doubles
    after each failure (2, 4, 8, 16 s...), so a struggling server isn't
    hammered. The old data stays, marked as old. One success, and it's
    back to normal.
  * DON'T OVERLAP. "Refresh now" while a poll is out would send a second
    request for the same thing. An asyncio.Lock lets only one refresh
    run at a time; a tap during one is ignored.
  * PAUSE WHEN HIDDEN. Nobody's looking: save the battery, the data
    plan, and the server. page.wait_until_visible() returns at once
    while the app is visible, and waits while it's in the background.
  * "UPDATED 12 s AGO" TICKS ON ITS OWN. It's a tiny component with its
    own one-second clock (a custom hook, use_clock), so the rest of the
    screen doesn't re-render every second.

Run it:
    flet run examples/04_polling.py
"""

import asyncio
import time
from datetime import datetime

import flet as ft
from live_client import LiveError, ago_text, backoff, get_weather
from live_ui import dash_card, sparkline, use_clock

CHOICES = {"2 s": 2, "5 s": 5, "15 s": 15, "Off": None}


@ft.component
def UpdatedAgo(at, next_at, problem):
    """Only THIS re-renders every second."""
    now = use_clock(1)
    if at is None:
        return ft.Text("Not loaded yet", size=12, color=ft.Colors.ON_SURFACE_VARIANT)
    line = f"Updated {ago_text(at, now)}"
    if next_at:
        line += f" · next try in {max(0, round((next_at - now).total_seconds()))} s"
    if problem:
        return ft.Text(f"{line}\nCouldn't update: {problem}", size=12, color=ft.Colors.ERROR)
    return ft.Text(line, size=12, color=ft.Colors.ON_SURFACE_VARIANT)


@ft.component
def App():
    page = ft.context.page
    every_label, set_every_label = ft.use_state("5 s")
    trouble, set_trouble = ft.use_state(False)
    visible, set_visible = ft.use_state(True)

    weather, set_weather = ft.use_state(None)
    temps, set_temps = ft.use_state([])
    updated_at, set_updated_at = ft.use_state(None)
    next_at, set_next_at = ft.use_state(None)
    problem, set_problem = ft.use_state("")
    busy, set_busy = ft.use_state(False)
    log, set_log = ft.use_state([])
    lock = ft.use_ref(None)
    loops = ft.use_ref(0)                       # how many loops have been started
    running = ft.use_ref(0)                     # the number of the loop running now, or 0
    every = CHOICES[every_label]

    def note(text: str):
        set_log(lambda lines: [f"{datetime.now():%H:%M:%S}  {text}", *lines][:12])

    async def refresh(why: str) -> bool:
        """One request. Returns True if it worked. Never two at once."""
        if lock.current is None:
            lock.current = asyncio.Lock()
        if lock.current.locked():
            note(f"{why}: skipped, a refresh is already running")
            return True
        async with lock.current:
            set_busy(True)
            started = time.perf_counter()
            try:
                w = await (get_weather(fail=1) if trouble else get_weather())
            except LiveError as error:
                set_busy(False)
                set_problem(error.message)
                note(f"{why}: ✕ {error.message}")
                return False
            set_busy(False)
            set_weather(w)
            set_temps(lambda t: [*t, w.temp_c][-40:])
            set_updated_at(datetime.now())
            set_problem("")
            note(f"{why}: ✓ {w.temp_c:.1f}°C in {time.perf_counter() - started:.1f} s")
            return True

    async def poll():
        if running.current:
            note(f"Loop {running.current} was cancelled")
            running.current = 0
        set_busy(False)                         # in case it was cancelled mid-request
        if every is None:
            set_next_at(None)
            note("Polling is off")
            return
        loops.current += 1
        running.current = loops.current
        note(f"Loop {loops.current} started: every {every} s")
        failures = 0
        while True:
            if not page.app_visible:
                note("Paused: the app is hidden")
            await page.wait_until_visible()
            failures = 0 if await refresh("Poll") else failures + 1
            delay = backoff(failures, every)
            if failures:
                note(f"Failure {failures} in a row: waiting {delay:g} s")
            set_next_at(datetime.fromtimestamp(time.time() + delay))
            await asyncio.sleep(delay)

    ft.use_effect(poll, [every, trouble])

    def lifecycle(e):
        set_visible(page.app_visible)
        note(f"App lifecycle: {e.state.value}")

    def listen():
        page.on_app_lifecycle_state_change = lifecycle   # Flet keeps page.app_visible up to date
        return lambda: setattr(page, "on_app_lifecycle_state_change", None)

    ft.use_effect(listen, [])

    body = (ft.ProgressRing() if weather is None and not problem else
            ft.Text(problem, color=ft.Colors.ERROR) if weather is None else
            ft.Column(spacing=4, controls=[
                ft.Row(vertical_alignment=ft.CrossAxisAlignment.END, controls=[
                    ft.Text(f"{weather.temp_c:.1f}°C", theme_style=ft.TextThemeStyle.DISPLAY_SMALL,
                            color=ft.Colors.ON_SURFACE_VARIANT if problem else None),
                    ft.Text(weather.condition, theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                ]),
                ft.Text(f"Feels like {weather.feels_like_c:.1f}°C · humidity {weather.humidity}% · wind {weather.wind_kph:g} km/h",
                        color=ft.Colors.ON_SURFACE_VARIANT),
                sparkline(temps, width=320, height=44),
                ft.Text(f"The last {len(temps)} readings", size=11, color=ft.Colors.ON_SURFACE_VARIANT),
            ]))

    return ft.View(
        route="/",
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(
            title=ft.Text("Weather, live"),
            center_title=False,
            actions=[ft.IconButton(ft.Icons.REFRESH, tooltip="Refresh now", on_click=lambda e: refresh("Refresh now"))],
        ),
        controls=[
            dash_card("Weather", ft.Icons.WB_SUNNY_OUTLINED, ft.Column(spacing=8, controls=[
                body, UpdatedAgo(updated_at, next_at if every else None, problem)]), busy=busy),
            ft.Text("Refresh every"),
            ft.SegmentedButton(
                selected=[every_label],
                show_selected_icon=False,
                segments=[ft.Segment(value=k, label=ft.Text(k)) for k in CHOICES],
                on_change=lambda e: set_every_label(e.control.selected[0]),
            ),
            ft.Switch(label="Server trouble (every request fails)", value=trouble,
                      on_change=lambda e: set_trouble(e.control.value)),
            ft.Text("The app is hidden: polling is paused.", visible=not visible, color=ft.Colors.TERTIARY),
            ft.Text("Log", theme_style=ft.TextThemeStyle.TITLE_SMALL),
            ft.Column(spacing=2, controls=[ft.Text(line, size=12, font_family="monospace") for line in log]),
        ],
    )


def main(page: ft.Page):
    page.title = "Weather, live"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_ORANGE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
