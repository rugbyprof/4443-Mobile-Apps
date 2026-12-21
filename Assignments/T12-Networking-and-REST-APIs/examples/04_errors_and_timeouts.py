"""
Example 04 - When Things Go Wrong
=================================
(Start the server first: python server/campus_api.py)

On a phone, the network fails ALL THE TIME: a lift, a tunnel, campus
Wi-Fi that wants you to log in first. An app that only works when
everything goes right doesn't work. Tap each case to see what comes
back, what the user should be told, and where.

Two kinds of failure:

  THE SERVER ANSWERED, with an error status
      4xx  the request was wrong: fix it, don't just retry
           401 not signed in · 404 gone · 409 clashes · 422 bad data
      5xx  the server had trouble: trying again later may work
  NO ANSWER AT ALL: httpx raises an exception
      ConnectError        nobody there (server down, wrong address, offline)
      TimeoutException    somebody there, but too slow
  ...plus answers that aren't what you expected (HTML instead of JSON).

campus_client turns ALL of these into ONE exception, ApiError, with a
message for people. The app has a single `except ApiError` per request.

    try:
        await api.rsvp(event.id)
    except ApiError as error:
        show(error.message)            # "Sorry, this event is full"

Where to show it depends on the error, not on the code:
    a field's problem (422)        under that field
    "that didn't work" (409, 404)  a SnackBar
    "nothing works" (no server)    in place of the content, with Retry

TIMEOUTS: httpx waits 5 s by default. Too short, and slow-but-fine
answers fail; too long, and people stare at a spinner. Pick one on
purpose (campus_client uses 5 s; the "Too slow" case uses 2 s).

RETRYING helps with 5xx and "no answer", and only for requests that
are safe to repeat: see retrying() in campus_client.

Run it:
    flet run examples/04_errors_and_timeouts.py
"""

import time
from datetime import datetime

import flet as ft
from campus_client import BASE_URL, ApiError, CampusClient, retrying

api = CampusClient()


# Each case: title, what it demonstrates, where to show it, and the request.
CASES = [
    ("200 OK", "It worked", "Nowhere: just show the data",
     lambda: api.request("GET", "/demo/status/200")),
    ("404 Not Found", "An event that doesn't exist", "SnackBar, or the sheet's own message",
     lambda: api.event(999)),
    ("401 Unauthorized", "Deleting without the API key", "Ask the user to sign in",
     lambda: CampusClient(api_key="").delete_event(1)),
    ("409 Conflict", "RSVP to a full event", "SnackBar: the server's own words",
     lambda: api.rsvp(2)),
    ("422 Unprocessable", "Create an event with no title", "Under each field, from error.fields",
     lambda: api.create_event("  ", datetime(2099, 1, 1, 12), "", 0)),
    ("500 Server Error", "A bug on the server", "SnackBar; maybe report it",
     lambda: api.request("GET", "/demo/status/500")),
    ("503 Busy", "The server is overloaded", "SnackBar with Retry",
     lambda: api.request("GET", "/demo/status/503")),
    ("Too slow", "Answers in 5 s; we wait 2 s", "In place of the content, with Retry",
     lambda: CampusClient(timeout=2).request("GET", "/demo/slow", params={"seconds": 5})),
    ("Server down", "Nobody listening on that port", "In place of the content, with Retry",
     lambda: CampusClient("http://127.0.0.1:1").events()),
    ("Not JSON", "Campus Wi-Fi's login page instead", "Like no connection: the Wi-Fi wants a login",
     lambda: api._json("GET", "/demo/not-json")),
]


@ft.component
def ResultCard(result):
    if result is None:
        return ft.Card(content=ft.Container(padding=16, content=ft.Text("Tap a case below.", color=ft.Colors.ON_SURFACE_VARIANT)))
    title, ok, status, message, fields, seconds, where, log = result
    colour = ft.Colors.PRIMARY if ok else ft.Colors.ERROR
    lines = [
        ft.Row(
            controls=[
                ft.Icon(ft.Icons.CHECK_CIRCLE if ok else ft.Icons.ERROR, color=colour),
                ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_MEDIUM, expand=True),
                ft.Text(f"{seconds:.1f} s", color=ft.Colors.ON_SURFACE_VARIANT),
            ]
        ),
        ft.Text(f"status: {status if status is not None else 'none (no answer)'}"),
    ]
    if not ok:
        lines.append(ft.Text(spans=[ft.TextSpan("error.message: ", ft.TextStyle(weight=ft.FontWeight.BOLD)), ft.TextSpan(message)]))
    if fields:
        lines.append(ft.Text(spans=[ft.TextSpan("error.fields: ", ft.TextStyle(weight=ft.FontWeight.BOLD)), ft.TextSpan(str(fields))]))
    lines += [ft.Text(line, color=ft.Colors.ON_SURFACE_VARIANT, size=12) for line in log]
    lines.append(ft.Text(f"Show it: {where}", italic=True, color=ft.Colors.ON_SURFACE_VARIANT))
    return ft.Card(content=ft.Container(padding=16, content=ft.Column(tight=True, spacing=4, controls=lines)))


@ft.component
def App():
    result, set_result = ft.use_state(None)
    running, set_running = ft.use_state(None)

    async def run(title, where, call, log=None):
        set_running(title)
        log = log if log is not None else []
        started = time.perf_counter()
        try:
            response = await call()
            status = getattr(response, "status_code", 200)
            set_result((title, True, status, "", {}, time.perf_counter() - started, where, log))
        except ApiError as error:
            set_result((title, False, error.status, error.message, error.fields, time.perf_counter() - started, where, log))
        set_running(None)

    async def flaky():
        log = []

        def note(attempt, error, wait):
            log.append(f"attempt {attempt}: {error.status} {error.message} -> waiting {wait:g} s")

        await run("Retry (flaky server)", "Nowhere, if a retry works; otherwise SnackBar",
                  lambda: retrying(lambda: api.request("GET", "/demo/flaky"), on_retry=note), log)

    def case_tile(title, what, where, call):
        return ft.ListTile(
            title=ft.Text(title),
            subtitle=ft.Text(what),
            dense=True,
            trailing=ft.ProgressRing(width=18, height=18, stroke_width=2) if running == title else ft.Icon(ft.Icons.PLAY_ARROW),
            disabled=running is not None,
            on_click=lambda e: run(title, where, call),
        )

    return ft.View(
        route="/",
        padding=ft.Padding.symmetric(horizontal=8),
        spacing=4,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(title=ft.Text("When things go wrong"), center_title=False),
        controls=[
            ResultCard(result),
            ft.ListView(
                expand=True,
                controls=[
                    *[case_tile(*case) for case in CASES],
                    ft.ListTile(
                        title=ft.Text("Retry (flaky server)"),
                        subtitle=ft.Text("Fails twice, then works: up to 3 tries"),
                        dense=True,
                        trailing=ft.ProgressRing(width=18, height=18, stroke_width=2) if running == "Retry (flaky server)" else ft.Icon(ft.Icons.REPLAY),
                        disabled=running is not None,
                        on_click=flaky,
                    ),
                    ft.Container(padding=8, content=ft.Text(f"Server: {BASE_URL}", size=12, color=ft.Colors.ON_SURFACE_VARIANT)),
                ],
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "When things go wrong"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
