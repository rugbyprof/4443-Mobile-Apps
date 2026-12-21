"""
Example 02 - Keep It: What Survives a Restart?
==============================================
Type a note and tap Save. It's kept three ways at once:

    1. in memory        use_state: gone when the app closes
    2. in a file        data folder (FLET_APP_STORAGE_DATA)/note.txt
    3. in preferences   ft.SharedPreferences (Module 07): a small store the
                        platform keeps for the app (browser: localStorage)

Then close the app (or reload the tab) and open it again. Which notes
came back? Try it in every place:

    cd examples/02_keep_it
    flet run src/main.py                     desktop
    flet run --web src/main.py               browser, Python on your computer
    flet publish src/main.py && flet serve dist     Python IN the browser
    flet build apk                           phone (adb install, Example 01)

Surprise to look for: in the published website (Pyodide), the FILE is
lost when you reload, but the preference is kept. The browser gives
Pyodide a pretend disk that lives in memory. Choose where you keep data
for the platforms you ship to, and test it there.
"""

import os
from pathlib import Path

import flet as ft

PREF_KEY = "keep_it.note"


def data_dir() -> Path:
    folder = os.environ.get("FLET_APP_STORAGE_DATA")
    path = Path(folder) if folder else Path(__file__).resolve().parent / ".flet" / "storage" / "data"
    path.mkdir(parents=True, exist_ok=True)
    return path


NOTE_FILE = data_dir() / "note.txt"


def read_file_note() -> str:
    try:
        return NOTE_FILE.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def place(title: str, where: str, value: str, icon: ft.IconData) -> ft.Control:
    kept = bool(value)
    return ft.Card(content=ft.Container(padding=14, content=ft.Row(spacing=14, controls=[
        ft.Icon(icon, color=ft.Colors.PRIMARY if kept else ft.Colors.OUTLINE, size=30),
        ft.Column(expand=True, spacing=2, controls=[
            ft.Text(title, weight=ft.FontWeight.BOLD),
            ft.Text(where, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(f"“{value}”" if kept else "(nothing)", italic=not kept,
                    color=None if kept else ft.Colors.ON_SURFACE_VARIANT),
        ]),
    ])))


@ft.component
def KeepIt(prefs: ft.SharedPreferences, file_note: str, pref_note: str):
    draft, set_draft = ft.use_state("")
    in_memory, set_in_memory = ft.use_state("")
    from_file, set_from_file = ft.use_state(file_note)
    from_prefs, set_from_prefs = ft.use_state(pref_note)
    error, set_error = ft.use_state("")

    async def save():
        note = draft.strip()
        if not note:
            return
        set_in_memory(note)
        try:
            NOTE_FILE.write_text(note, encoding="utf-8")
            set_from_file(read_file_note())
            await prefs.set(PREF_KEY, note)
            set_from_prefs(await prefs.get(PREF_KEY) or "")
            set_error("")
        except Exception as ex:                       # show it: this app is for finding out
            set_error(f"{type(ex).__name__}: {ex}")
        set_draft("")

    return ft.SafeArea(expand=True, content=ft.Column(spacing=14, controls=[
        ft.Text("Keep it", size=26, weight=ft.FontWeight.BOLD),
        ft.Text("Save a note, close the app, open it again.", color=ft.Colors.ON_SURFACE_VARIANT),
        ft.Row(controls=[
            ft.TextField(label="Note", value=draft, expand=True, on_change=lambda e: set_draft(e.control.value),
                         on_submit=lambda e: save()),
            ft.FilledButton("Save", on_click=lambda e: save()),
        ]),
        ft.Text(error, color=ft.Colors.ERROR) if error else ft.Container(),
        place("In memory", "use_state", in_memory, ft.Icons.MEMORY),
        place("In a file", str(NOTE_FILE), from_file, ft.Icons.DESCRIPTION_OUTLINED),
        place("In preferences", f"SharedPreferences: {PREF_KEY}", from_prefs, ft.Icons.TUNE),
    ]))


async def main(page: ft.Page):
    page.title = "Keep it"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 16
    prefs = ft.SharedPreferences()
    pref_note = await prefs.get(PREF_KEY) or ""          # read BEFORE the first render
    page.render(KeepIt, prefs, read_file_note(), pref_note)


if __name__ == "__main__":
    ft.run(main)
