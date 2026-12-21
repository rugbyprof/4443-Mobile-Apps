"""
Example 03 - Notes in SQLite: Create, Read, Update, Delete
==========================================================
A notes app whose notes live in a SQLite file, notes.db. Close it,
open it again: the notes are still there. Every button runs one small
SQL statement, and the "SQL log" panel shows exactly what ran.

The pattern, used by every database app in this module:

    1. The DATABASE holds the truth. The `notes` state is only a copy.
    2. After every write (add, edit, pin, delete, undo), call reload(),
       which runs the SELECT again and replaces the copy.

Re-reading after a write is cheap at this size (a few hundred rows takes
well under a millisecond), and it means the screen can never drift away
from what's actually saved.

Also shown:
  * ? placeholders everywhere, including the LIKE search
  * "with DB:" around each write: commit on success, roll back on error
  * Undo after delete: restore() inserts the old row with its OLD id
  * ORDER BY pinned DESC, updated_at DESC  (pinned notes first)
  * conn.set_trace_callback(...) feeds the SQL log. It prints the values
    filled in so you can read it, but they were sent separately from the
    SQL; nothing was pasted into the statement.

Run it:
    flet run examples/03_sqlite_crud.py
"""

import sqlite3
from collections import deque
from datetime import datetime

import flet as ft
from app_files import data_dir

DB_PATH = data_dir() / "notes.db"
SQL_LOG = deque(maxlen=10)          # the last 10 statements, for the panel


def open_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id         INTEGER PRIMARY KEY,
                title      TEXT NOT NULL CHECK (length(trim(title)) > 0),
                body       TEXT NOT NULL DEFAULT '',
                pinned     INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            )
        """)
        if conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO notes (title, body, pinned, updated_at) VALUES (?, ?, ?, ?)",
                [
                    ("Welcome", "Tap a note to edit it. The pin keeps it on top, the bin deletes it.", 1, now()),
                    ("Groceries", "Oat milk, rice, apples", 0, now()),
                    ("CS 2143", "Lab 6 due Friday. Ask about the linked list question.", 0, now()),
                ],
            )
    conn.set_trace_callback(lambda sql: SQL_LOG.append(" ".join(sql.split())))
    return conn


def now() -> str:
    return datetime.now().isoformat(sep=" ", timespec="seconds")


DB = open_db()     # one connection for the whole app


# ----------------------------------------------------------------------
# The SQL. Each function is one statement, so each is easy to test.
# ----------------------------------------------------------------------
def list_notes(query: str) -> list[sqlite3.Row]:
    return DB.execute(
        "SELECT * FROM notes WHERE title LIKE ? OR body LIKE ? ORDER BY pinned DESC, updated_at DESC, id DESC",
        (f"%{query}%", f"%{query}%"),
    ).fetchall()


def add_note(title: str, body: str):
    with DB:
        DB.execute("INSERT INTO notes (title, body, updated_at) VALUES (?, ?, ?)", (title, body, now()))


def update_note(note_id: int, title: str, body: str):
    with DB:
        DB.execute("UPDATE notes SET title = ?, body = ?, updated_at = ? WHERE id = ?", (title, body, now(), note_id))


def set_pinned(note_id: int, pinned: bool):
    with DB:
        DB.execute("UPDATE notes SET pinned = ? WHERE id = ?", (int(pinned), note_id))


def delete_note(note_id: int) -> dict:
    with DB:
        old = dict(DB.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone())
        DB.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    return old


def restore_note(old: dict):
    with DB:
        DB.execute(
            "INSERT INTO notes (id, title, body, pinned, updated_at) VALUES (:id, :title, :body, :pinned, :updated_at)",
            old,   # named placeholders take a dict
        )


# ----------------------------------------------------------------------
# The UI
# ----------------------------------------------------------------------
@ft.component
def App():
    query, set_query = ft.use_state("")
    notes, set_notes = ft.use_state(lambda: list_notes(""))
    editing, set_editing = ft.use_state(None)     # None, or {"id": ..., "title": ..., "body": ...}
    error, set_error = ft.use_state("")
    show_log, set_show_log = ft.use_state(True)

    def reload(q=None):
        set_notes(list_notes(query if q is None else q))

    def search(text):
        set_query(text)
        reload(text)

    def open_editor(row=None):
        set_error("")
        set_editing({"id": row["id"], "title": row["title"], "body": row["body"]} if row
                    else {"id": None, "title": "", "body": ""})

    def save():
        title = editing["title"].strip()
        if not title:
            set_error("A note needs a title")
            return
        if editing["id"] is None:
            add_note(title, editing["body"].strip())
        else:
            update_note(editing["id"], title, editing["body"].strip())
        set_editing(None)
        reload()

    def remove(note_id):
        old = delete_note(note_id)
        reload()

        def undo(e):
            restore_note(old)
            reload()

        ft.context.page.show_dialog(ft.SnackBar(
            ft.Text(f"Deleted “{old['title']}”"), action="Undo", on_action=undo,
            behavior=ft.SnackBarBehavior.FLOATING, duration=5000,
        ))

    def toggle_pin(row):
        set_pinned(row["id"], not row["pinned"])
        reload()

    ft.use_dialog(
        ft.AlertDialog(
            title=ft.Text("New note" if editing["id"] is None else "Edit note"),
            content=ft.Column(tight=True, width=320, controls=[
                ft.TextField(label="Title", value=editing["title"], autofocus=True, error=error or None,
                             on_change=lambda e: (set_error(""), set_editing({**editing, "title": e.control.value}))),
                ft.TextField(label="Note", value=editing["body"], multiline=True, min_lines=3, max_lines=6,
                             on_change=lambda e: set_editing({**editing, "body": e.control.value})),
            ]),
            actions=[ft.TextButton("Cancel", on_click=lambda e: set_editing(None)),
                     ft.FilledButton("Save", on_click=lambda e: save())],
            on_dismiss=lambda e: set_editing(None),
        ) if editing else None
    )

    tiles = [
        ft.ListTile(
            key=row["id"],
            leading=ft.IconButton(ft.Icons.PUSH_PIN if row["pinned"] else ft.Icons.PUSH_PIN_OUTLINED,
                                  icon_color=ft.Colors.PRIMARY if row["pinned"] else ft.Colors.ON_SURFACE_VARIANT,
                                  tooltip="Unpin" if row["pinned"] else "Pin",
                                  on_click=lambda e, r=row: toggle_pin(r)),
            title=ft.Text(row["title"], weight=ft.FontWeight.W_500),
            subtitle=ft.Column(spacing=0, controls=[
                ft.Text(row["body"].splitlines()[0] if row["body"] else "No text",
                        max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                ft.Text(f"#{row['id']} · edited {row['updated_at'][5:16]}", size=11,
                        color=ft.Colors.ON_SURFACE_VARIANT),
            ]),
            trailing=ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Delete",
                                   on_click=lambda e, i=row["id"]: remove(i)),
            on_click=lambda e, r=row: open_editor(r),
        )
        for row in notes
    ]

    size_kb = DB_PATH.stat().st_size / 1024 if DB_PATH.exists() else 0

    return ft.View(
        route="/",
        padding=0,
        appbar=ft.AppBar(
            title=ft.Text("Notes"), center_title=False,
            actions=[
                ft.IconButton(ft.Icons.TERMINAL, tooltip="SQL log", selected=show_log,
                              on_click=lambda e: set_show_log(not show_log)),
                ft.IconButton(ft.Icons.ADD, tooltip="New note", on_click=lambda e: open_editor()),
            ],
        ),
        controls=[ft.Column(expand=True, spacing=0, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            ft.Container(padding=ft.Padding.only(left=12, right=12, top=8), content=ft.TextField(
                hint_text="Search title and text", prefix_icon=ft.Icons.SEARCH, dense=True, value=query,
                border=ft.OutlineInputBorder(border_radius=24), on_change=lambda e: search(e.control.value),
            )),
            ft.Container(padding=ft.Padding.symmetric(horizontal=16, vertical=6), content=ft.Text(
                f"{len(notes)} note{'s' if len(notes) != 1 else ''}{' found' if query else ''} · {DB_PATH.name} is {size_kb:.0f} KB",
                size=12, color=ft.Colors.ON_SURFACE_VARIANT)),
            ft.ListView(expand=True, controls=tiles or [
                ft.Container(padding=24, content=ft.Text("No notes match." if query else "No notes yet. Press +.",
                                                         color=ft.Colors.ON_SURFACE_VARIANT))]),
            ft.Container(
                visible=show_log, height=170, padding=10, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                content=ft.Column(spacing=2, scroll=ft.ScrollMode.AUTO, controls=[
                    ft.Text("SQL log (newest first)", size=12, weight=ft.FontWeight.BOLD),
                    *[ft.Text(sql, size=11, color=ft.Colors.ON_SURFACE_VARIANT, selectable=True) for sql in reversed(SQL_LOG)],
                ]),
            ),
        ])],
    )


def main(page: ft.Page):
    page.title = "Notes"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.CYAN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
