"""
screens.py - the screens, the route table and App() (STARTER: two screens)
=========================================================================
    /               NotesScreen   search, the list, + a new note
    /notes/:id      NoteScreen    one note: edit, delete

Your capstone needs at least four screens (README, R2). Add a route for
each, nested so the back arrow goes one level up (Module 09).
"""

from __future__ import annotations

import flet as ft

from ..service import BODY_MAX, TITLE_MAX
from ..state import AppState
from .context import ActionsContext, StateContext


def go(route: str):
    ft.context.page.navigate(route)


def snack(text: str):
    if text:
        ft.context.page.show_dialog(ft.SnackBar(ft.Text(text), behavior=ft.SnackBarBehavior.FLOATING))


def note_dialog(title, fields, errors, on_field, on_save, on_cancel) -> ft.AlertDialog:
    def field(name, label, **kw):
        return ft.TextField(label=label, value=fields.get(name, ""), error=errors.get(name) or None,
                            on_change=lambda e: on_field(name, e.control.value), **kw)
    return ft.AlertDialog(
        title=ft.Text(title),
        content=ft.Column(tight=True, width=380, spacing=12, controls=[
            field("title", "Title", autofocus=True, max_length=TITLE_MAX, on_submit=lambda e: on_save()),
            field("body", "Note", multiline=True, min_lines=3, max_lines=8, max_length=BODY_MAX),
            ft.Text(errors.get("form", ""), color=ft.Colors.ERROR, visible=bool(errors.get("form"))),
        ]),
        actions=[ft.TextButton("Cancel", on_click=lambda e: on_cancel()),
                 ft.FilledButton("Save", on_click=lambda e: on_save())],
        on_dismiss=lambda e: on_cancel(),
    )


def use_form():
    """A form kept in use_state: (fields, set_fields, errors, set_errors, on_field)."""
    fields, set_fields = ft.use_state(None)
    errors, set_errors = ft.use_state({})

    def on_field(name, value):
        set_fields(lambda f: {**f, name: value} if f is not None else f)
        set_errors(lambda e: {k: v for k, v in e.items() if k not in (name, "form")})
    return fields, set_fields, errors, set_errors, on_field


@ft.component
def NotesScreen():
    state: AppState = ft.use_context(StateContext)
    extra_actions = ft.use_context(ActionsContext)
    fields, set_fields, errors, set_errors, on_field = use_form()

    def save():
        outcome = state.add(fields)
        if outcome.ok:
            set_fields(None)
            snack(outcome.message)
        else:
            set_errors(outcome.errors)

    ft.use_dialog(note_dialog("New note", fields, errors, on_field, save, lambda: set_fields(None))
                  if fields is not None else None)

    if state.notes:
        body = ft.ListView(expand=True, controls=[
            ft.ListTile(key=f"note-{n.id}", title=ft.Text(n.title), subtitle=ft.Text(
                n.body.replace("\n", " "), max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                on_click=lambda e, i=n.id: go(f"/notes/{i}"))
            for n in state.notes])
    else:
        body = ft.Container(padding=32, content=ft.Text(
            "Nothing matches." if state.query else "No notes yet. Press + to add one.",
            text_align=ft.TextAlign.CENTER, color=ft.Colors.ON_SURFACE_VARIANT))

    return ft.View(
        route=ft.use_view_path(),
        appbar=ft.AppBar(title=ft.Text("Notes"), center_title=False, actions=extra_actions()),
        floating_action_button=ft.FloatingActionButton(
            icon=ft.Icons.ADD, tooltip="New note",
            on_click=lambda e: (set_errors({}), set_fields({"title": "", "body": ""}))),
        controls=[ft.SafeArea(expand=True, content=ft.Column(expand=True, controls=[
            ft.TextField(key="search", hint_text="Search", prefix_icon=ft.Icons.SEARCH, value=state.query,
                         dense=True, on_change=lambda e: state.search(e.control.value)),
            body,
        ]))],
    )


@ft.component
def NoteScreen():
    state: AppState = ft.use_context(StateContext)
    try:
        note_id = int(ft.use_route_params().get("id", ""))
    except ValueError:
        note_id = -1
    fields, set_fields, errors, set_errors, on_field = use_form()
    deleting, set_deleting = ft.use_state(False)
    note = state.note(note_id)

    def save():
        outcome = state.edit(note_id, fields)
        if outcome.ok:
            set_fields(None)
            snack(outcome.message)
        else:
            set_errors(outcome.errors)

    def delete():
        outcome = state.delete(note_id)
        set_deleting(False)
        go("/")
        snack(outcome.message or outcome.errors.get("form", ""))

    ft.use_dialog(note_dialog("Edit note", fields, errors, on_field, save, lambda: set_fields(None))
                  if fields is not None and note else None)
    ft.use_dialog(ft.AlertDialog(
        title=ft.Text(f"Delete {note.title}?"), content=ft.Text("This can't be undone."),
        actions=[ft.TextButton("Cancel", on_click=lambda e: set_deleting(False)),
                 ft.FilledButton("Delete", on_click=lambda e: delete())],
        on_dismiss=lambda e: set_deleting(False)) if deleting and note else None)

    if note is None:
        return ft.View(route=ft.use_view_path(), appbar=ft.AppBar(title=ft.Text("Note")), controls=[
            ft.Text("This note isn't there any more."), ft.TextButton("All notes", on_click=lambda e: go("/"))])

    return ft.View(
        route=ft.use_view_path(), scroll=ft.ScrollMode.AUTO,
        appbar=ft.AppBar(title=ft.Text(note.title), center_title=False, actions=[
            ft.IconButton(ft.Icons.EDIT_OUTLINED, tooltip="Edit",
                          on_click=lambda e: (set_errors({}), set_fields({"title": note.title, "body": note.body}))),
            ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Delete", on_click=lambda e: set_deleting(True)),
        ]),
        controls=[ft.SafeArea(content=ft.Column([
            ft.Text(note.created.strftime("%a %d %b %Y, %H:%M"), color=ft.Colors.ON_SURFACE_VARIANT, size=12),
            ft.Text(note.body or "(no text)", selectable=True),
        ]))],
    )


@ft.component
def NotFound():
    return ft.View(route=ft.use_view_path(), appbar=ft.AppBar(title=ft.Text("Not found")), controls=[
        ft.TextButton("Home", on_click=lambda e: go("/"))])


ROUTES = [
    ft.Route(path="/", component=NotesScreen, children=[
        ft.Route(path="notes/:id", component=NoteScreen),
    ]),
]


@ft.component
def App(state: AppState, actions=lambda: []):
    return StateContext(state, lambda: ActionsContext(
        actions, lambda: ft.Router(ROUTES, not_found=NotFound, manage_views=True)))
