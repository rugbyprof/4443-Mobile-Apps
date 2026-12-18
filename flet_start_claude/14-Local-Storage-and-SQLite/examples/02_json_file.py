"""
Example 02 - Saving to a JSON File, Safely
==========================================
The simplest way to remember a list between runs: write it to a JSON
file whenever it changes, and read it back when the app starts.

    path = data_dir() / "packing.json"
    items = read_json(path, default={"version": 1, "items": []})["items"]   # at start
    write_json_safely(path, {"version": 1, "items": items})                 # after each change

Fine for small things that are always loaded whole: a packing list,
the last few searches, a draft. Module 07's SharedPreferences is the
same idea for single values (settings). For lots of records, searching,
or totals, use SQLite (Examples 03-07).

TWO WAYS A FILE GOES WRONG, and what this app does about them:

  1. HALF A FILE. The battery dies while the app is writing. Plain
     open(path, "w") has already emptied the file, so the next start
     finds half a JSON document. Press "Crash while saving: plain" to see
     it. write_json_safely() writes a temporary file and swaps it in
     with os.replace(), so a crash only damages the temporary file. Press
     "Crash while saving: safe" and nothing is lost.

  2. A DAMAGED FILE ANYWAY (a bug, a full disk). Don't crash, and don't
     silently overwrite it: move it aside (packing.json.broken), tell the
     user, and start empty. Someone may be able to rescue it.

"Restart" throws away everything in memory and reads the file again,
like closing and reopening the app.

Run it:
    flet run examples/02_json_file.py
"""

import json
import os
from datetime import datetime

import flet as ft
from app_files import data_dir, read_json, write_json_safely

PATH = data_dir() / "packing.json"
EMPTY = {"version": 1, "items": []}


def load():
    """(items, warning). A damaged file is moved aside, not lost."""
    try:
        data = read_json(PATH, EMPTY)
        return list(data["items"]), ""
    except (ValueError, KeyError, TypeError):
        broken = PATH.with_name(PATH.name + ".broken")
        os.replace(PATH, broken)
        return [], f"The saved list was damaged. It was moved to {broken.name}, and you're starting fresh."


@ft.component
def App():
    items, set_items = ft.use_state(None)          # None until loaded
    warning, set_warning = ft.use_state("")
    text, set_text = ft.use_state("")
    saved_at, set_saved_at = ft.use_state(None)
    restarts, set_restarts = ft.use_state(0)
    note, set_note = ft.use_state("")

    def start():
        loaded, problem = load()
        set_items(loaded)
        set_warning(problem)

    ft.use_effect(start, [restarts])               # "Restart" runs this again

    def change(new_items):
        set_note("")
        set_items(new_items)
        write_json_safely(PATH, {"version": 1, "items": new_items})
        set_saved_at(datetime.now())

    def add():
        if text.strip():
            change([*items, {"text": text.strip(), "packed": False}])
            set_text("")

    def crash(safe: bool):
        """Pretend the app died halfway through writing the file."""
        document = json.dumps({"version": 1, "items": [*items, {"text": "Sunglasses", "packed": False}]}, indent=2)
        target = PATH.with_name(PATH.name + ".tmp") if safe else PATH
        with open(target, "w", encoding="utf-8") as f:
            f.write(document[: len(document) // 2])  # ...and then the battery died
        set_note(f"Crashed halfway through writing {target.name}, then restarted. "
                 + ("packing.json was never opened, so nothing was lost." if safe else ""))
        set_items(None)
        set_restarts(lambda n: n + 1)                 # the app starts again

    if items is None:
        return ft.View(route="/", controls=[ft.ProgressRing()])

    on_disk = PATH.read_text(encoding="utf-8") if PATH.exists() else "(no file yet)"
    rows = [
        ft.ListTile(
            leading=ft.Checkbox(value=item["packed"], on_change=lambda e, i=i: change(
                [{**it, "packed": e.control.value} if j == i else it for j, it in enumerate(items)])),
            title=ft.Text(item["text"], color=ft.Colors.ON_SURFACE_VARIANT if item["packed"] else None),
            trailing=ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Remove",
                                   on_click=lambda e, i=i: change([it for j, it in enumerate(items) if j != i])),
            content_padding=0,
        )
        for i, item in enumerate(items)
    ]

    return ft.View(
        route="/",
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(
            title=ft.Text("Packing list"),
            center_title=False,
            actions=[ft.TextButton("Restart", icon=ft.Icons.RESTART_ALT, on_click=lambda e: (set_note(""), set_restarts(restarts + 1)))],
        ),
        controls=[
            ft.Container(
                visible=bool(warning), padding=12, border_radius=8, bgcolor=ft.Colors.ERROR_CONTAINER,
                content=ft.Text(warning, color=ft.Colors.ON_ERROR_CONTAINER),
            ),
            ft.Container(
                visible=bool(note) and not warning, padding=12, border_radius=8, bgcolor=ft.Colors.SECONDARY_CONTAINER,
                content=ft.Text(note, color=ft.Colors.ON_SECONDARY_CONTAINER),
            ),
            ft.Row(controls=[
                ft.TextField(hint_text="Add something to pack", value=text, expand=True, dense=True,
                             on_change=lambda e: set_text(e.control.value), on_submit=lambda e: add()),
                ft.FilledButton("Add", on_click=lambda e: add()),
            ]),
            *rows,
            ft.Text("Nothing on the list yet." if not items else
                    f"{sum(1 for it in items if it['packed'])} of {len(items)} packed",
                    color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Card(content=ft.Container(padding=12, content=ft.Column(spacing=6, controls=[
                ft.Text("On disk", theme_style=ft.TextThemeStyle.TITLE_SMALL),
                ft.Text(str(PATH), size=11, selectable=True, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Text(f"Saved at {saved_at:%H:%M:%S}" if saved_at else "Not saved since the app started",
                        size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Container(
                    padding=8, border_radius=6, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    content=ft.Text(on_disk[:600] + ("…" if len(on_disk) > 600 else ""), size=11, font_family="monospace"),
                ),
                ft.Row(wrap=True, controls=[
                    ft.OutlinedButton("Crash while saving: plain", icon=ft.Icons.BOLT, on_click=lambda e: crash(False)),
                    ft.OutlinedButton("Crash while saving: safe", icon=ft.Icons.SHIELD_OUTLINED, on_click=lambda e: crash(True)),
                ]),
            ]))),
        ],
    )


def main(page: ft.Page):
    page.title = "Packing list"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.CYAN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
