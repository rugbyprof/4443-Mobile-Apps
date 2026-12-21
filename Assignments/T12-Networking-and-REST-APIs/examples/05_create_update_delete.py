"""
Example 05 - Create, Update, Delete
===================================
(Start the server first: python server/campus_api.py)

Changing data on a server: POST to create, PATCH to change, DELETE to
remove. Two ways to update the screen:

WAIT FOR THE SERVER ("pessimistic")  - the form
    Press Save: the button spins, the fields lock, and the dialog stays
    open until the server answers. Success: close it and put the
    server's version of the event in the list (it has the real id).
    Failure: keep everything the user typed, and show the error.
    Use it when failure is likely, or matters: forms, payments.

GUESS, THEN CHECK ("optimistic")  - the ♡ "I'm going" button
    Change the screen AT ONCE, then send the request. If the server
    says no, put it back and say why. The app feels instant.
    Use it when success is likely and easy to undo: likes, ticks.
    Switch on "Slow network" and press ♡ on the FULL event: the count
    goes up... then back down, with the server's reason.

THE SERVER HAS THE FINAL SAY. The form only checks what's needed to
press Save (a title); the server checks the rest (capacity 1-500, a date
in the future...) and its 422 answer says which field is wrong. Those
messages go under the fields: error.fields["capacity"] and so on.
Try a capacity of 0, or 9999, or a time earlier today.

PATCH sends only what changed: compare the draft with the original.

Writing needs the API key (X-API-Key header). Switch off "Send API key"
and try to save or delete: 401.

Run it:
    flet run examples/05_create_update_delete.py
"""

import asyncio
from dataclasses import replace
from datetime import datetime, time, timedelta

import flet as ft
from campus_client import API_KEY, BASE_URL, ApiError, CampusClient, retrying, when_text

DANGER = ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR)


async def confirm(page, question, yes):
    """Module 11's awaited confirm."""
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


def event_form(is_new, draft, errors, form_error, saving, on_change, on_pick, on_save, on_delete, on_cancel):
    """The add/edit dialog. `draft` is a dict of the fields being typed."""
    starts = datetime.combine(draft["day"], draft["time"])
    can_save = bool(draft["title"].strip()) and not saving

    def field(name, label, **kwargs):
        return ft.TextField(
            label=label,
            value=draft[name],
            error=errors.get(name),
            read_only=saving,
            on_change=lambda e: on_change(name, e.control.value),
            on_submit=lambda e: on_save() if can_save else None,
            **kwargs,
        )

    return ft.AlertDialog(
        modal=True,
        title=ft.Text("New event" if is_new else "Edit event"),
        content=ft.Column(
            tight=True,
            spacing=12,
            width=340,
            controls=[
                field("title", "Title", autofocus=is_new),
                ft.Row(
                    controls=[
                        ft.OutlinedButton(f"{starts:%a %d %b}", icon=ft.Icons.EVENT, disabled=saving, on_click=lambda e: on_pick("date")),
                        ft.OutlinedButton(f"{starts:%H:%M}", icon=ft.Icons.SCHEDULE, disabled=saving, on_click=lambda e: on_pick("time")),
                    ]
                ),
                *([ft.Text(errors["starts_at"], color=ft.Colors.ERROR, size=12)] if errors.get("starts_at") else []),
                field("location", "Where"),
                field("capacity", "Capacity", keyboard_type=ft.KeyboardType.NUMBER),
                *([ft.Text(form_error, color=ft.Colors.ERROR)] if form_error else []),
            ],
        ),
        actions=[
            *([] if is_new else [ft.TextButton("Delete", style=ft.ButtonStyle(color=ft.Colors.ERROR), disabled=saving, on_click=lambda e: on_delete())]),
            ft.TextButton("Cancel", disabled=saving, on_click=lambda e: on_cancel()),
            ft.FilledButton(
                ft.ProgressRing(width=16, height=16, stroke_width=2) if saving else "Save",
                disabled=not can_save,
                on_click=lambda e: on_save(),
            ),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )


@ft.component
def App():
    page = ft.context.page
    events, set_events = ft.use_state([])
    load_error, set_load_error = ft.use_state("")
    mine, set_mine = ft.use_state(frozenset())       # events I said I'm going to
    send_key, set_send_key = ft.use_state(True)
    slow, set_slow = ft.use_state(False)

    editing, set_editing = ft.use_state(None)        # None, "new" or an Event
    draft, set_draft = ft.use_state({})
    errors, set_errors = ft.use_state({})
    form_error, set_form_error = ft.use_state("")
    saving, set_saving = ft.use_state(False)
    picking, set_picking = ft.use_state(None)

    api = CampusClient(BASE_URL, API_KEY if send_key else "")

    def snack(text):
        page.show_dialog(ft.SnackBar(ft.Text(text)))

    async def pause():
        if slow:
            await asyncio.sleep(1.5)

    # ---- load -----------------------------------------------------------------
    async def load():
        try:
            set_events(await retrying(lambda: api.events()))
            set_load_error("")
        except ApiError as error:
            set_load_error(error.message)

    ft.use_effect(load, [])

    # ---- optimistic: I'm going ---------------------------------------------------
    async def toggle_going(event):
        going = event.id in mine
        # 1. Guess: change the screen now.
        set_mine(lambda m: m - {event.id} if going else m | {event.id})
        set_events(lambda cur: [replace(e, going=e.going + (-1 if going else 1)) if e.id == event.id else e for e in cur])
        try:
            await pause()
            fresh = await (api.cancel_rsvp(event.id) if going else api.rsvp(event.id))
            # 2. Check: the server's numbers replace our guess.
            set_events(lambda cur: [fresh if e.id == fresh.id else e for e in cur])
        except ApiError as error:
            # 3. Wrong guess: put it back, and say why.
            set_mine(lambda m: m | {event.id} if going else m - {event.id})
            set_events(lambda cur: [event if e.id == event.id else e for e in cur])
            snack(error.message)

    # ---- pessimistic: the form --------------------------------------------------------
    def open_form(event):
        start = event.starts_at if event != "new" else datetime.combine(datetime.now().date() + timedelta(days=7), time(18, 0))
        set_draft({
            "title": "" if event == "new" else event.title,
            "location": "" if event == "new" else event.location,
            "capacity": "20" if event == "new" else str(event.capacity),
            "day": start.date(),
            "time": start.time(),
        })
        set_errors({})
        set_form_error("")
        set_editing(event)

    def change(name, value):
        set_draft(lambda d: {**d, name: value})
        set_errors(lambda errs: {k: v for k, v in errs.items() if k != name})  # typing clears that field's error

    async def save():
        set_saving(True)
        set_form_error("")
        starts = datetime.combine(draft["day"], draft["time"])
        try:
            capacity = int(draft["capacity"])
        except ValueError:
            capacity = draft["capacity"]  # send it anyway: the server will say what's wrong
        try:
            await pause()
            if editing == "new":
                saved = await api.create_event(draft["title"], starts, draft["location"], capacity)
                set_events(lambda cur: sorted(cur + [saved], key=lambda e: e.starts_at))
                snack(f"Created “{saved.title}”")
            else:
                wanted = {"title": draft["title"], "location": draft["location"], "capacity": capacity, "starts_at": starts}
                changes = {k: v for k, v in wanted.items() if v != getattr(editing, k)}  # PATCH: only what changed
                saved = await api.update_event(editing.id, **changes) if changes else editing
                set_events(lambda cur: sorted([saved if e.id == saved.id else e for e in cur], key=lambda e: e.starts_at))
                snack(f"Saved {len(changes)} change{'s' if len(changes) != 1 else ''}" if changes else "Nothing changed")
            set_editing(None)
        except ApiError as error:
            set_errors(error.fields)          # under the fields...
            set_form_error("" if error.fields else error.message)   # ...or under the form
        set_saving(False)

    async def delete():
        event = editing
        if not await confirm(page, f"Delete “{event.title}”?", "Delete"):
            return
        set_saving(True)
        try:
            await pause()
            await api.delete_event(event.id)
        except ApiError as error:
            if error.status != 404:  # 404: already gone, which is what we wanted
                set_form_error(error.message)
                set_saving(False)
                return
        set_events(lambda cur: [e for e in cur if e.id != event.id])
        set_saving(False)
        set_editing(None)
        snack(f"Deleted “{event.title}”")

    ft.use_dialog(
        event_form(editing == "new", draft, errors, form_error, saving,
                   on_change=change, on_pick=set_picking, on_save=save, on_delete=delete,
                   on_cancel=lambda: set_editing(None))
        if editing
        else None
    )
    ft.use_dialog(
        ft.DatePicker(
            value=draft.get("day"),
            first_date=datetime.now() - timedelta(days=1),
            last_date=datetime.now() + timedelta(days=365),
            on_change=lambda e: (set_picking(None), change("day", e.control.value.astimezone().date())),
            on_dismiss=lambda e: set_picking(None),
        )
        if picking == "date"
        else None
    )
    ft.use_dialog(
        ft.TimePicker(
            value=draft.get("time"),
            on_change=lambda e: (set_picking(None), change("time", e.control.value)),
            on_dismiss=lambda e: set_picking(None),
        )
        if picking == "time"
        else None
    )

    # ---- the page ---------------------------------------------------------------------
    now = datetime.now()

    def row(e):
        going = e.id in mine
        return ft.ListTile(
            title=ft.Text(e.title),
            subtitle=ft.Text(f"{when_text(e.starts_at, now)} · {e.location}\n{e.going}/{e.capacity} going" + (" · full" if e.full else "")),
            is_three_line=True,
            on_click=lambda _: open_form(e),
            trailing=ft.IconButton(
                ft.Icons.FAVORITE if going else ft.Icons.FAVORITE_BORDER,
                icon_color=ft.Colors.ERROR if going else None,
                tooltip="Not going" if going else "I'm going",
                on_click=lambda _: toggle_going(e),
            ),
        )

    if load_error:
        body = ft.Container(padding=24, content=ft.Column(tight=True, controls=[
            ft.Text(load_error, color=ft.Colors.ERROR),
            ft.FilledButton("Retry", icon=ft.Icons.REFRESH, on_click=load),
        ]))
    else:
        body = ft.ListView(expand=True, controls=[row(e) for e in events])

    return ft.View(
        route="/",
        padding=0,
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(title=ft.Text("Manage events"), center_title=False),
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD, tooltip="New event", on_click=lambda: open_form("new")),
        controls=[
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=8),
                content=ft.Row(
                    wrap=True,
                    spacing=0,
                    controls=[
                        ft.Checkbox(label="Send API key", value=send_key, on_change=lambda e: set_send_key(e.control.value)),
                        ft.Checkbox(label="Slow network", value=slow, on_change=lambda e: set_slow(e.control.value)),
                    ],
                ),
            ),
            ft.Divider(height=1),
            body,
        ],
    )


def main(page: ft.Page):
    page.title = "Manage events"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
