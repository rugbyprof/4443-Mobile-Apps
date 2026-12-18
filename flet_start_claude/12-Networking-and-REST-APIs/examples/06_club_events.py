"""
Example 06 - Practical: Club Events
===================================
(Start the server first: python server/campus_api.py)

A complete client for the Campus API: the kind of app a club would put
on members' phones.

    Upcoming / Going / Past    the events, with search
    Tap an event               a sheet with fresh details and "I'm going"
    ⚙ Settings                 the server's address and an API key, saved
                               on the device (SharedPreferences, Module 07)
    With an API key            + to create; Edit and Delete in the sheet

DECISIONS WORTH NOTICING

* FETCH ONCE, FILTER HERE. A club has dozens of events, so the app loads
  them all (GET /events?when=all) and searches and filters on the
  phone: instant, and it still works offline. A shop with 50,000
  products would search on the server instead (Example 03).

* KEEP OLD DATA WHEN A REFRESH FAILS. If the server can't be reached
  but events were loaded before, keep showing them, with a Banner:
  "Offline · showing events from 14:05", Retry and Settings. Only with
  nothing to show does the error take over the screen.

* REFRESH WITHOUT A BLANK SCREEN. The first load shows a spinner; later
  ones keep the list and show a thin bar under the app bar.

* RETRY READS, NOT WRITES. Loading uses retrying() (Example 04);
  creating an event doesn't: if the answer was lost, a retry would
  create it twice.

* THE API KEY IS A SETTING, NOT CODE. Without one, the app is
  read-only (no +, no Edit). Never put a real secret in an app you
  ship: anyone can unzip it and read it.

* "GOING" IS REMEMBERED ON THIS DEVICE. The server only counts RSVPs;
  the app remembers which ones were yours (saved in SharedPreferences).

Try it with a bad network:
    python server/campus_api.py --delay 1 --fail-rate 0.3

From a phone: start the server with --host 0.0.0.0, then put your
laptop's address (e.g. http://192.168.1.20:8000) in ⚙ Settings.

Run it:
    flet run examples/06_club_events.py
"""

import asyncio
from dataclasses import replace
from datetime import datetime, time, timedelta

import flet as ft
from campus_client import BASE_URL, ApiError, CampusClient, retrying, when_text

PREFS = "club_events."
DANGER = ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR)


async def confirm(page, question, yes):
    future = asyncio.get_running_loop().create_future()

    def answer(value):
        if not future.done():
            future.set_result(value)
        page.pop_dialog()

    page.show_dialog(
        ft.AlertDialog(
            modal=True,
            title=ft.Text(question),
            actions=[
                ft.TextButton("Cancel", on_click=lambda e: answer(False)),
                ft.FilledButton(yes, style=DANGER, on_click=lambda e: answer(True)),
            ],
            on_dismiss=lambda e: future.done() or future.set_result(False),
        )
    )
    return await future


# ===========================================================================
# Pieces of UI
# ===========================================================================


@ft.component
def EventCard(event, now, going, on_open):
    fill = event.going / event.capacity if event.capacity else 0
    return ft.Card(
        content=ft.Container(
            padding=ft.Padding.symmetric(horizontal=16, vertical=12),
            on_click=lambda e: on_open(event.id),
            content=ft.Column(
                spacing=4,
                tight=True,
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text(event.title, theme_style=ft.TextThemeStyle.TITLE_MEDIUM, expand=True),
                            *([ft.Icon(ft.Icons.CHECK_CIRCLE, color=ft.Colors.PRIMARY, size=20, tooltip="You're going")] if going else []),
                        ]
                    ),
                    ft.Text(f"{when_text(event.starts_at, now)} · {event.location}", color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.Row(
                        controls=[
                            ft.ProgressBar(value=fill, expand=True, color=ft.Colors.ERROR if event.full else None),
                            ft.Text("Full" if event.full else f"{event.spaces_left} left", size=12,
                                    color=ft.Colors.ERROR if event.full else ft.Colors.ON_SURFACE_VARIANT),
                        ]
                    ),
                ],
            ),
        )
    )


def event_sheet(event, now, going, busy, message, can_edit, on_rsvp, on_edit, on_delete, on_dismiss):
    """The detail sheet. `event` is None while it's loading for the first time."""
    if event is None:
        body = [ft.Container(height=140, alignment=ft.Alignment.CENTER,
                             content=ft.Text(message) if message else ft.ProgressRing())]
    else:
        if going:
            rsvp = ft.OutlinedButton("Can't go after all", icon=ft.Icons.EVENT_BUSY, on_click=lambda e: on_rsvp(event))
        elif event.full:
            rsvp = ft.FilledButton("Full", icon=ft.Icons.BLOCK, disabled=True)
        else:
            rsvp = ft.FilledButton("I'm going", icon=ft.Icons.CHECK, on_click=lambda e: on_rsvp(event))
        body = [
            ft.Row(controls=[
                ft.Text(event.title, theme_style=ft.TextThemeStyle.TITLE_LARGE, expand=True),
                ft.ProgressRing(width=18, height=18, stroke_width=2, visible=busy),
            ]),
            ft.ListTile(content_padding=0, leading=ft.Icon(ft.Icons.SCHEDULE), title=ft.Text(when_text(event.starts_at, now))),
            ft.ListTile(content_padding=0, leading=ft.Icon(ft.Icons.PLACE_OUTLINED), title=ft.Text(event.location)),
            ft.ListTile(content_padding=0, leading=ft.Icon(ft.Icons.GROUPS_OUTLINED),
                        title=ft.Text(f"{event.going} of {event.capacity} going")),
            *([ft.Text(message, color=ft.Colors.ERROR)] if message else []),
            ft.Row(
                alignment=ft.MainAxisAlignment.END,
                controls=[
                    *([ft.TextButton("Delete", style=ft.ButtonStyle(color=ft.Colors.ERROR), on_click=lambda e: on_delete(event)),
                       ft.TextButton("Edit", icon=ft.Icons.EDIT_OUTLINED, on_click=lambda e: on_edit(event))] if can_edit else []),
                    *([rsvp] if event.starts_at > now else []),
                ],
            ),
        ]
    return ft.BottomSheet(
        show_drag_handle=True,
        on_dismiss=on_dismiss,
        content=ft.Container(
            padding=ft.Padding.only(left=20, right=20, bottom=24),
            content=ft.Column(tight=True, spacing=4, controls=body),
        ),
    )


def event_form(is_new, draft, errors, form_error, saving, on_change, on_pick, on_save, on_cancel):
    starts = datetime.combine(draft["day"], draft["time"])
    can_save = bool(draft["title"].strip()) and not saving

    def field(name, label, **kwargs):
        return ft.TextField(label=label, value=draft[name], error=errors.get(name), read_only=saving,
                            on_change=lambda e: on_change(name, e.control.value),
                            on_submit=lambda e: on_save() if can_save else None, **kwargs)

    return ft.AlertDialog(
        modal=True,
        title=ft.Text("New event" if is_new else "Edit event"),
        content=ft.Column(
            tight=True,
            spacing=12,
            width=340,
            controls=[
                field("title", "Title", autofocus=is_new),
                ft.Row(controls=[
                    ft.OutlinedButton(f"{starts:%a %d %b}", icon=ft.Icons.EVENT, disabled=saving, on_click=lambda e: on_pick("date")),
                    ft.OutlinedButton(f"{starts:%H:%M}", icon=ft.Icons.SCHEDULE, disabled=saving, on_click=lambda e: on_pick("time")),
                ]),
                *([ft.Text(errors["starts_at"], color=ft.Colors.ERROR, size=12)] if errors.get("starts_at") else []),
                field("location", "Where"),
                field("capacity", "Capacity", keyboard_type=ft.KeyboardType.NUMBER),
                *([ft.Text(form_error, color=ft.Colors.ERROR)] if form_error else []),
            ],
        ),
        actions=[
            ft.TextButton("Cancel", disabled=saving, on_click=lambda e: on_cancel()),
            ft.FilledButton(ft.ProgressRing(width=16, height=16, stroke_width=2) if saving else "Save",
                            disabled=not can_save, on_click=lambda e: on_save()),
        ],
    )


def settings_dialog(server, key, test_result, testing, on_server, on_key, on_test, on_save, on_cancel):
    return ft.AlertDialog(
        modal=True,
        title=ft.Text("Settings"),
        content=ft.Column(
            tight=True,
            spacing=12,
            width=340,
            controls=[
                ft.TextField(label="Server address", value=server, hint_text="http://192.168.1.20:8000",
                             keyboard_type=ft.KeyboardType.URL, on_change=lambda e: on_server(e.control.value)),
                ft.TextField(label="API key (organisers only)", value=key, password=True, can_reveal_password=True,
                             on_change=lambda e: on_key(e.control.value)),
                ft.Row(controls=[
                    ft.OutlinedButton("Test connection", icon=ft.Icons.WIFI_FIND, disabled=testing, on_click=lambda e: on_test()),
                    ft.ProgressRing(width=18, height=18, stroke_width=2, visible=testing),
                ]),
                *([ft.Text(test_result[1], color=ft.Colors.PRIMARY if test_result[0] else ft.Colors.ERROR)] if test_result else []),
            ],
        ),
        actions=[
            ft.TextButton("Cancel", on_click=lambda e: on_cancel()),
            ft.FilledButton("Save", on_click=lambda e: on_save()),
        ],
    )


# ===========================================================================
# The app
# ===========================================================================


@ft.component
def App(prefs, saved):
    page = ft.context.page

    # settings
    server, set_server = ft.use_state(saved["server"])
    api_key, set_api_key = ft.use_state(saved["api_key"])
    mine, set_mine = ft.use_state(saved["going"])        # ids I'm going to (this device)
    api = CampusClient(server, api_key)

    # data
    events, set_events = ft.use_state(None)              # None = never loaded
    loading, set_loading = ft.use_state(False)
    load_error, set_load_error = ft.use_state(None)      # ApiError of the last load, or None
    updated_at, set_updated_at = ft.use_state(None)

    # view
    tab, set_tab = ft.use_state("upcoming")
    query, set_query = ft.use_state("")

    # dialogs
    open_id, set_open_id = ft.use_state(None)
    sheet_busy, set_sheet_busy = ft.use_state(False)
    sheet_message, set_sheet_message = ft.use_state("")
    editing, set_editing = ft.use_state(None)
    draft, set_draft = ft.use_state({})
    errors, set_errors = ft.use_state({})
    form_error, set_form_error = ft.use_state("")
    saving, set_saving = ft.use_state(False)
    picking, set_picking = ft.use_state(None)
    settings_draft, set_settings_draft = ft.use_state(None)   # (server, key) while the dialog is open
    test_result, set_test_result = ft.use_state(None)
    testing, set_testing = ft.use_state(False)

    def snack(text):
        page.show_dialog(ft.SnackBar(ft.Text(text)))

    async def remember_going(ids):
        set_mine(ids)
        await prefs.set(PREFS + "going", ",".join(str(i) for i in sorted(ids)))

    def put(event):
        """Replace one event in the list with a fresher copy."""
        set_events(lambda cur: [event if e.id == event.id else e for e in (cur or [])])

    # ---- loading --------------------------------------------------------------
    async def load(client=None):
        set_loading(True)
        try:
            fresh = await retrying(lambda: (client or api).events(when="all"))
            set_events(fresh)
            set_updated_at(datetime.now())
            set_load_error(None)
        except ApiError as error:
            set_load_error(error)
        set_loading(False)

    ft.use_effect(load, [])

    # ---- the detail sheet ------------------------------------------------------
    async def open_event(event_id):
        set_open_id(event_id)
        set_sheet_message("")
        set_sheet_busy(True)
        try:
            put(await api.event(event_id))       # fresh numbers for the sheet
        except ApiError as error:
            if error.status == 404:
                set_events(lambda cur: [e for e in (cur or []) if e.id != event_id])
                set_sheet_message("This event was cancelled.")
            else:
                set_sheet_message(error.message)
        set_sheet_busy(False)

    async def toggle_rsvp(event):
        going = event.id in mine
        put(replace(event, going=event.going + (-1 if going else 1)))     # guess...
        await remember_going(mine - {event.id} if going else mine | {event.id})
        try:
            put(await (api.cancel_rsvp(event.id) if going else api.rsvp(event.id)))   # ...check
        except ApiError as error:
            put(event)                                                    # ...undo
            await remember_going(mine)
            set_sheet_message(error.message)

    async def delete(event):
        if not await confirm(page, f"Delete “{event.title}”?", "Delete"):
            return
        try:
            await api.delete_event(event.id)
        except ApiError as error:
            if error.status != 404:
                set_sheet_message(error.message)
                return
        set_open_id(None)
        set_events(lambda cur: [e for e in (cur or []) if e.id != event.id])
        snack(f"Deleted “{event.title}”")

    # ---- create / edit (wait for the server) --------------------------------------
    def open_form(event):
        start = event.starts_at if event != "new" else datetime.combine(datetime.now().date() + timedelta(days=7), time(18))
        set_draft({"title": "" if event == "new" else event.title,
                   "location": "" if event == "new" else event.location,
                   "capacity": "20" if event == "new" else str(event.capacity),
                   "day": start.date(), "time": start.time()})
        set_errors({})
        set_form_error("")
        set_open_id(None)
        set_editing(event)

    def change(name, value):
        set_draft(lambda d: {**d, name: value})
        set_errors(lambda errs: {k: v for k, v in errs.items() if k != name})

    async def save():
        set_saving(True)
        set_form_error("")
        starts = datetime.combine(draft["day"], draft["time"])
        capacity = int(draft["capacity"]) if draft["capacity"].strip().isdigit() else draft["capacity"]
        try:
            if editing == "new":
                created = await api.create_event(draft["title"], starts, draft["location"], capacity)
                set_events(lambda cur: (cur or []) + [created])
                snack(f"Created “{created.title}”")
            else:
                wanted = {"title": draft["title"], "location": draft["location"], "capacity": capacity, "starts_at": starts}
                changes = {k: v for k, v in wanted.items() if v != getattr(editing, k)}
                if changes:
                    put(await api.update_event(editing.id, **changes))
                snack("Saved" if changes else "Nothing changed")
            set_editing(None)
        except ApiError as error:
            set_errors(error.fields)
            set_form_error("" if error.fields else error.message)
        set_saving(False)

    # ---- settings -------------------------------------------------------------------
    async def test_connection():
        set_testing(True)
        try:
            await CampusClient(settings_draft[0], timeout=3).request("GET", "/health")
            set_test_result((True, "Connected ✓"))
        except ApiError as error:
            set_test_result((False, error.message))
        set_testing(False)

    async def save_settings():
        new_server, new_key = settings_draft[0].strip().rstrip("/"), settings_draft[1].strip()
        await prefs.set(PREFS + "server", new_server)
        await prefs.set(PREFS + "api_key", new_key)
        set_server(new_server)
        set_api_key(new_key)
        set_settings_draft(None)
        await load(CampusClient(new_server, new_key))   # the new address, straight away

    # ---- the dialogs -----------------------------------------------------------------
    now = datetime.now()
    by_id = {e.id: e for e in (events or [])}
    ft.use_dialog(
        event_sheet(by_id.get(open_id), now, open_id in mine, sheet_busy, sheet_message, bool(api_key),
                    on_rsvp=toggle_rsvp, on_edit=open_form, on_delete=delete,
                    on_dismiss=lambda e: set_open_id(None))
        if open_id
        else None
    )
    ft.use_dialog(
        event_form(editing == "new", draft, errors, form_error, saving, on_change=change, on_pick=set_picking,
                   on_save=save, on_cancel=lambda: set_editing(None))
        if editing
        else None
    )
    ft.use_dialog(
        ft.DatePicker(value=draft.get("day"), first_date=now - timedelta(days=1), last_date=now + timedelta(days=365),
                      on_change=lambda e: (set_picking(None), change("day", e.control.value.astimezone().date())),
                      on_dismiss=lambda e: set_picking(None))
        if picking == "date"
        else None
    )
    ft.use_dialog(
        ft.TimePicker(value=draft.get("time"), on_change=lambda e: (set_picking(None), change("time", e.control.value)),
                      on_dismiss=lambda e: set_picking(None))
        if picking == "time"
        else None
    )
    ft.use_dialog(
        settings_dialog(settings_draft[0], settings_draft[1], test_result, testing,
                        on_server=lambda v: (set_settings_draft(lambda d: (v, d[1])), set_test_result(None)),
                        on_key=lambda v: set_settings_draft(lambda d: (d[0], v)),
                        on_test=test_connection, on_save=save_settings, on_cancel=lambda: set_settings_draft(None))
        if settings_draft
        else None
    )
    offline = load_error is not None and events is not None
    ft.use_dialog(
        ft.Banner(
            leading=ft.Icon(ft.Icons.CLOUD_OFF, color=ft.Colors.ERROR),
            content=ft.Text(f"Offline · showing events from {updated_at:%H:%M}. {load_error.message}" if offline else ""),
            actions=[
                ft.TextButton("Settings", on_click=lambda e: (set_settings_draft((server, api_key)), set_test_result(None))),
                ft.TextButton("Retry", on_click=lambda e: load()),
            ],
        )
        if offline and not settings_draft
        else None
    )

    # ---- the page ----------------------------------------------------------------------
    def centred(*controls):
        return ft.Container(expand=True, alignment=ft.Alignment.CENTER, padding=24,
                            content=ft.Column(tight=True, spacing=12, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                              controls=list(controls)))

    if events is None and load_error is None:
        body = centred(ft.ProgressRing(), ft.Text("Loading events…"))
    elif events is None:
        body = centred(
            ft.Icon(ft.Icons.CLOUD_OFF, size=48, color=ft.Colors.ERROR),
            ft.Text("Can't load the events", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
            ft.Text(load_error.message, text_align=ft.TextAlign.CENTER, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[
                ft.OutlinedButton("Settings", icon=ft.Icons.SETTINGS, on_click=lambda e: (set_settings_draft((server, api_key)), set_test_result(None))),
                ft.FilledButton("Retry", icon=ft.Icons.REFRESH, disabled=loading, on_click=lambda e: load()),
            ]),
        )
    else:
        words = query.casefold().split()
        shown = [
            e for e in events
            if all(w in f"{e.title} {e.location}".casefold() for w in words)
            and {"upcoming": e.starts_at >= now, "going": e.id in mine and e.starts_at >= now, "past": e.starts_at < now}[tab]
        ]
        shown.sort(key=lambda e: e.starts_at, reverse=tab == "past")
        empty_text = {"upcoming": "No upcoming events.", "going": "You haven't said you're going to anything yet.",
                      "past": "No past events."}[tab]
        body = ft.ListView(
            expand=True,
            padding=ft.Padding.only(left=8, right=8, bottom=80),
            controls=[EventCard(e, now, e.id in mine, open_event, key=e.id) for e in shown]
            or [ft.Container(padding=24, content=ft.Text("Nothing matches your search." if words else empty_text,
                                                         color=ft.Colors.ON_SURFACE_VARIANT))],
        )

    return ft.View(
        route="/",
        padding=0,
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(
            title=ft.Text("Club events"),
            center_title=False,
            actions=[
                ft.IconButton(ft.Icons.REFRESH, tooltip="Refresh", disabled=loading, on_click=lambda e: load()),
                ft.IconButton(ft.Icons.SETTINGS_OUTLINED, tooltip="Settings",
                              on_click=lambda e: (set_settings_draft((server, api_key)), set_test_result(None))),
            ],
        ),
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD, tooltip="New event", on_click=lambda e: open_form("new"))
        if api_key and events is not None
        else None,
        controls=[
            ft.ProgressBar(height=3, visible=loading and events is not None),  # refreshing: keep the list
            ft.Container(
                padding=ft.Padding.only(left=12, right=12, top=8, bottom=4),
                content=ft.Column(spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
                    ft.TextField(hint_text="Search", prefix_icon=ft.Icons.SEARCH, value=query, dense=True,
                                 border=ft.OutlineInputBorder(border_radius=24), on_change=lambda e: set_query(e.control.value)),
                    ft.SegmentedButton(
                        selected=[tab],
                        show_selected_icon=False,
                        segments=[
                            ft.Segment(value="upcoming", label=ft.Text("Upcoming")),
                            ft.Segment(value="going", label=ft.Text(f"Going ({sum(1 for e in (events or []) if e.id in mine and e.starts_at >= now)})")),
                            ft.Segment(value="past", label=ft.Text("Past")),
                        ],
                        on_change=lambda e: set_tab(e.control.selected[0]),
                    ),
                ]),
            ),
            body,
        ],
    )


async def main(page: ft.Page):
    page.title = "Club events"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    prefs = ft.SharedPreferences()
    going = await prefs.get(PREFS + "going") or ""
    saved = {
        "server": await prefs.get(PREFS + "server") or BASE_URL,
        "api_key": await prefs.get(PREFS + "api_key") or "",
        "going": frozenset(int(i) for i in going.split(",") if i.isdigit()),
    }
    page.render_views(App, prefs, saved)


if __name__ == "__main__":
    ft.run(main)
