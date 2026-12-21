"""
Example 03 - Search, Filters and a Detail Sheet
===============================================
(Start the server first: python server/campus_api.py)

The server does the searching: the app sends what you typed as a QUERY
PARAMETER, and shows what comes back.

    GET /events?q=hack&when=upcoming      the list
    GET /events/4                          one event, fresh, for the sheet

SEARCH AS YOU TYPE raises two problems:

  1. Too many requests. "hack night" is 10 keystrokes: 10 requests.
     DEBOUNCE: wait until typing pauses (0.3 s) before sending.

  2. Answers arrive OUT OF ORDER. Each keystroke's handler runs on its
     own, so if "h" is slow and "ha" is fast, "h" lands LAST and
     replaces the right results with the wrong ones. Switch on "Short
     searches are slow", switch off "Ignore stale answers", then type
     "ha" quickly: the list says "Results for “h”" under a box that
     says "ha".
     The fix: number each search, and only accept the answer to the
     LATEST one.

        latest = ft.use_ref(0)
        async def search(q):
            latest.current += 1
            mine = latest.current
            await asyncio.sleep(0.3)                 # debounce
            if mine != latest.current: return        # typed more: give up
            result = await api.events(q=q)
            if mine != latest.current: return        # a newer search started
            set_events(result)

  A ref, not state: it changes without re-rendering, and every handler
  sees the same one at once (Module 10's infinite-scroll guard).

THE DETAIL SHEET fetches the event again by id, so it's fresh, and
handles 404: the event may have been deleted since the list loaded.
Try it: open an event, delete it in the server's /docs page, then
press ⟳ in the sheet.

Run it:
    flet run examples/03_search_and_detail.py
"""

import asyncio
from datetime import datetime

import flet as ft
from campus_client import ApiError, CampusClient, when_text

DEBOUNCE = 0.3
api = CampusClient()


@ft.component
def EventSheet(event_id, on_close):
    """Loads one event when it appears; its own loading/error states."""
    event, set_event = ft.use_state(None)
    error, set_error = ft.use_state("")
    loading, set_loading = ft.use_state(True)

    async def load():
        set_loading(True)
        try:
            set_event(await api.event(event_id))
            set_error("")
        except ApiError as problem:
            set_error("This event no longer exists." if problem.status == 404 else problem.message)
        set_loading(False)

    ft.use_effect(load, [event_id])

    if loading and event is None:
        body = [ft.Container(height=120, alignment=ft.Alignment.CENTER, content=ft.ProgressRing())]
    elif error:
        body = [ft.ListTile(leading=ft.Icon(ft.Icons.ERROR_OUTLINE, color=ft.Colors.ERROR), title=ft.Text(error))]
    else:
        now = datetime.now()
        body = [
            ft.Text(event.title, theme_style=ft.TextThemeStyle.TITLE_LARGE),
            ft.ListTile(content_padding=0, leading=ft.Icon(ft.Icons.SCHEDULE), title=ft.Text(when_text(event.starts_at, now))),
            ft.ListTile(content_padding=0, leading=ft.Icon(ft.Icons.PLACE_OUTLINED), title=ft.Text(event.location)),
            ft.ListTile(
                content_padding=0,
                leading=ft.Icon(ft.Icons.GROUPS_OUTLINED),
                title=ft.Text(f"{event.going} going, {event.spaces_left} spaces left" if not event.full else f"Full ({event.capacity} going)"),
            ),
            ft.ProgressBar(value=event.going / event.capacity, color=ft.Colors.ERROR if event.full else None),
        ]
    return ft.Container(
        padding=ft.Padding.only(left=20, right=12, bottom=24),
        content=ft.Column(
            tight=True,
            spacing=4,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.END,
                    controls=[
                        ft.IconButton(ft.Icons.REFRESH, tooltip="Load again", on_click=load, disabled=loading),
                        ft.IconButton(ft.Icons.CLOSE, tooltip="Close", on_click=lambda e: on_close()),
                    ],
                ),
                *body,
            ],
        ),
    )


@ft.component
def App():
    query, set_query = ft.use_state("")
    when, set_when = ft.use_state("upcoming")
    events, set_events = ft.use_state([])
    results_for, set_results_for = ft.use_state(None)   # the query these results answer
    busy, set_busy = ft.use_state(True)
    error, set_error = ft.use_state("")
    open_id, set_open_id = ft.use_state(None)
    slow_short, set_slow_short = ft.use_state(False)
    guard, set_guard = ft.use_state(True)
    latest = ft.use_ref(0)

    async def search(q, w):
        latest.current += 1
        mine = latest.current
        set_busy(True)
        await asyncio.sleep(DEBOUNCE)
        if guard and mine != latest.current:
            return  # you kept typing; a newer search will run
        try:
            if slow_short and len(q.strip()) <= 1:
                await asyncio.sleep(1.5)  # pretend: short searches find a lot, and are slow
            result = await api.events(q=q.strip(), when=w)
        except ApiError as problem:
            if not guard or mine == latest.current:
                set_error(problem.message)
                set_busy(False)
            return
        if guard and mine != latest.current:
            return  # stale: a newer search started while this one waited
        set_events(result)
        set_results_for(q.strip())
        set_error("")
        set_busy(False)

    async def first_load():
        await search("", "upcoming")

    ft.use_effect(first_load, [])

    def typed(e):
        set_query(e.control.value)
        return search(e.control.value, when)  # returning the coroutine: Flet awaits it

    def filter_changed(e):
        set_when(e.control.selected[0])
        return search(query, e.control.selected[0])

    ft.use_dialog(
        ft.BottomSheet(
            show_drag_handle=True,
            on_dismiss=lambda e: set_open_id(None),
            content=EventSheet(open_id, on_close=lambda: set_open_id(None), key=str(open_id)),
        )
        if open_id
        else None
    )

    now = datetime.now()
    mismatch = results_for is not None and results_for != query.strip()
    status = (
        f"{len(events)} result{'s' if len(events) != 1 else ''}" + (f" for “{results_for}”" if results_for else "")
    )

    if error:
        body = ft.Container(padding=24, content=ft.Text(error, color=ft.Colors.ERROR))
    elif not events and not busy:
        body = ft.Container(padding=24, content=ft.Text("Nothing matches. Try another word, or All.", color=ft.Colors.ON_SURFACE_VARIANT))
    else:
        body = ft.ListView(
            expand=True,
            controls=[
                ft.ListTile(
                    title=ft.Text(e.title),
                    subtitle=ft.Text(f"{when_text(e.starts_at, now)} · {e.location}"),
                    trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                    on_click=lambda _, i=e.id: set_open_id(i),
                )
                for e in events
            ],
        )

    return ft.View(
        route="/",
        padding=0,
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(title=ft.Text("Search events"), center_title=False),
        controls=[
            ft.Container(
                padding=ft.Padding.only(left=12, right=12, top=8),
                content=ft.Column(
                    spacing=8,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.TextField(
                            hint_text="Search title or place",
                            prefix_icon=ft.Icons.SEARCH,
                            value=query,
                            dense=True,
                            border=ft.OutlineInputBorder(border_radius=24),
                            on_change=typed,
                        ),
                        ft.SegmentedButton(
                            selected=[when],
                            show_selected_icon=False,
                            segments=[ft.Segment(value=v, label=ft.Text(v.title())) for v in ("upcoming", "past", "all")],
                            on_change=filter_changed,
                        ),
                        ft.Row(
                            wrap=True,
                            spacing=0,
                            controls=[
                                ft.Checkbox(label="Short searches are slow", value=slow_short, on_change=lambda e: set_slow_short(e.control.value)),
                                ft.Checkbox(label="Ignore stale answers", value=guard, on_change=lambda e: set_guard(e.control.value)),
                            ],
                        ),
                        ft.Row(
                            controls=[
                                ft.Text(status, expand=True, color=ft.Colors.ERROR if mismatch else ft.Colors.ON_SURFACE_VARIANT,
                                        weight=ft.FontWeight.BOLD if mismatch else None),
                                ft.ProgressRing(width=16, height=16, stroke_width=2, visible=busy),
                            ]
                        ),
                    ],
                ),
            ),
            body,
        ],
    )


def main(page: ft.Page):
    page.title = "Search events"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
