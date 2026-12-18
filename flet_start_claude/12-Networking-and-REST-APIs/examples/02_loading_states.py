"""
Example 02 - Fetching Data: Loading, Error, Empty, Done
=======================================================
(Start the server first: python server/campus_api.py)

Data from a server isn't there yet when the screen first draws, and it
might never come. So every screen that fetches has FOUR states, and you
design all four:

    loading   a spinner, and a word about what's coming
    error     what went wrong, in plain words, and a Retry button
    empty     it worked, but there's nothing: say so
    done      the data

    status, set_status = ft.use_state("loading")
    async def load():
        set_status("loading")
        try:
            set_events(await api.events())
            set_status("done")
        except ApiError as error:
            set_error(error.message)
            set_status("error")
    ft.use_effect(load, [])          # fetch once, when the screen appears

The switches let you see each state without breaking anything: a slow
network, a server that isn't there, a search with no results.

WHY ASYNC? The heart at the top beats ten times a second. Press
"Blocking": it calls httpx.get(), which waits 3 s, and Flet runs a
plain (non-async) handler on the same loop that draws the screen. The
heart stops, buttons don't respond, and the "waiting..." text never
shows. Press "Async": `await http.get(...)` lets everything else carry
on while it waits. From now on, every request in an app is awaited.

Run it:
    flet run examples/02_loading_states.py
"""

import asyncio
import time
from datetime import datetime

import flet as ft
import httpx
from campus_client import BASE_URL, ApiError, CampusClient, when_text


@ft.component
def Heartbeat():
    """Re-renders every 0.1 s, so you can SEE when the app is frozen."""
    ticks, set_ticks = ft.use_state(0)

    async def beat():
        while True:
            await asyncio.sleep(0.1)
            set_ticks(lambda n: n + 1)

    ft.use_effect(beat, [])
    return ft.Row(
        spacing=6,
        controls=[
            ft.Icon(ft.Icons.FAVORITE if ticks % 10 < 5 else ft.Icons.FAVORITE_BORDER, color=ft.Colors.ERROR, size=18),
            ft.Text(f"App alive for {ticks / 10:.1f} s", color=ft.Colors.ON_SURFACE_VARIANT),
        ],
    )


@ft.component
def WhyAsync():
    note, set_note = ft.use_state("Press a button, and watch the heart.")

    def blocking():  # WRONG in an app: a plain handler that waits
        set_note("Blocking: waiting 3 s…")  # you never see this
        started = time.perf_counter()
        httpx.get(f"{BASE_URL}/demo/slow", params={"seconds": 3}, timeout=10)
        set_note(f"Blocking: done after {time.perf_counter() - started:.1f} s. Did the heart stop?")

    async def awaiting():  # RIGHT: an async handler that awaits
        set_note("Async: waiting 3 s…")  # shows at once
        started = time.perf_counter()
        async with httpx.AsyncClient(timeout=10) as http:
            await http.get(f"{BASE_URL}/demo/slow", params={"seconds": 3})
        set_note(f"Async: done after {time.perf_counter() - started:.1f} s. The heart kept beating.")

    return ft.Card(
        content=ft.Container(
            padding=12,
            content=ft.Column(
                tight=True,
                spacing=8,
                controls=[
                    ft.Text("Why async?", theme_style=ft.TextThemeStyle.TITLE_SMALL),
                    Heartbeat(),
                    ft.Row(
                        controls=[
                            ft.OutlinedButton("Blocking", icon=ft.Icons.BLOCK, on_click=blocking),
                            ft.FilledTonalButton("Async", icon=ft.Icons.BOLT, on_click=awaiting),
                        ]
                    ),
                    ft.Text(note, color=ft.Colors.ON_SURFACE_VARIANT),
                ],
            ),
        )
    )


def centred(*controls):
    return ft.Container(
        expand=True,
        alignment=ft.Alignment.CENTER,
        padding=24,
        content=ft.Column(
            tight=True,
            spacing=12,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=list(controls),
        ),
    )


@ft.component
def App():
    status, set_status = ft.use_state("loading")   # loading / error / done
    events, set_events = ft.use_state([])
    error, set_error = ft.use_state("")
    slow, set_slow = ft.use_state(False)
    wrong_address, set_wrong_address = ft.use_state(False)
    nonsense, set_nonsense = ft.use_state(False)

    async def load():
        set_status("loading")
        if slow:
            await asyncio.sleep(2)  # pretend the network is slow
        api = CampusClient("http://127.0.0.1:1" if wrong_address else BASE_URL)
        try:
            set_events(await api.events(q="xyzzy" if nonsense else ""))
            set_status("done")
        except ApiError as problem:
            set_error(problem.message)
            set_status("error")

    ft.use_effect(load, [])  # once, when the screen first appears

    # ---- the four states ------------------------------------------------------
    now = datetime.now()
    if status == "loading":
        body = centred(ft.ProgressRing(), ft.Text("Loading events…"))
    elif status == "error":
        body = centred(
            ft.Icon(ft.Icons.CLOUD_OFF, size=48, color=ft.Colors.ERROR),
            ft.Text("Couldn't load the events", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
            ft.Text(error, text_align=ft.TextAlign.CENTER, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.FilledButton("Retry", icon=ft.Icons.REFRESH, on_click=load),
        )
    elif not events:
        body = centred(
            ft.Icon(ft.Icons.EVENT_BUSY, size=48, color=ft.Colors.OUTLINE),
            ft.Text("No events found", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
            ft.Text("The request worked; there's just nothing to show.", color=ft.Colors.ON_SURFACE_VARIANT),
        )
    else:
        body = ft.ListView(
            expand=True,
            controls=[
                ft.ListTile(
                    title=ft.Text(e.title),
                    subtitle=ft.Text(f"{when_text(e.starts_at, now)} · {e.location}"),
                    trailing=ft.Text(f"{e.going}/{e.capacity}", color=ft.Colors.ERROR if e.full else None),
                )
                for e in events
            ],
        )

    def switch(label, value, setter):
        return ft.Switch(label=label, value=value, on_change=lambda e: setter(e.control.value))

    return ft.View(
        route="/",
        padding=ft.Padding.symmetric(horizontal=12),
        spacing=8,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(
            title=ft.Text("Loading states"),
            center_title=False,
            actions=[ft.IconButton(ft.Icons.REFRESH, tooltip="Load again", on_click=load)],
        ),
        controls=[
            WhyAsync(),
            ft.Text("Try each state: switch one on, then press ⟳", theme_style=ft.TextThemeStyle.LABEL_LARGE),
            switch("Slow network (adds 2 s)", slow, set_slow),
            switch("Server down (wrong address)", wrong_address, set_wrong_address),
            switch("Search for nonsense (no results)", nonsense, set_nonsense),
            ft.Divider(height=1),
            body,
        ],
    )


def main(page: ft.Page):
    page.title = "Loading states"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
