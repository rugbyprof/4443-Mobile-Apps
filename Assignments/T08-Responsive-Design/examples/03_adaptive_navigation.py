"""
Example 03 - Navigation That Fits the Screen
============================================
Same app, same three destinations, three arrangements:

    compact  (< 600)   NavigationBar at the bottom: easy to reach with a thumb
    medium   (600+)    NavigationRail down the side: a bottom bar would waste
                       a wide, short screen
    expanded (840+)    the rail EXTENDED, with labels beside the icons

Resize across 600 and 840. The selected destination stays selected,
because `tab` is state in App, above the part that changes.

RESPONSIVE vs ADAPTIVE: Example 02 was responsive (the same things,
resized and re-flowed). This is ADAPTIVE: different controls for
different sizes.

THE TRAP: open Notes and type in BOTH boxes, then resize across 600.

    "Kept"  - its text is state in App, passed down. It survives.
    "Lost"  - its text is state INSIDE NotesScreen. It's gone.

Why? Flet matches components by their POSITION in the tree (Module 05).
On a phone NotesScreen sits directly in the View; with a rail it sits
inside a Row, beside the rail. A new position looks like a new
component, so it starts with fresh state. `key=` doesn't help: keys only
tell apart children of the SAME parent.

Two fixes:
  1. Lift anything worth keeping above the layout switch (this file).
  2. Keep the tree the same shape: always build the Row, and hide the
     rail on phones with `visible=False` (verified to keep state too).

Run it:
    flet run examples/03_adaptive_navigation.py
"""

import flet as ft
from screen import Screen, watch_screen

DESTINATIONS = [
    ("Inbox", ft.Icons.INBOX_OUTLINED, ft.Icons.INBOX),
    ("Calendar", ft.Icons.CALENDAR_MONTH_OUTLINED, ft.Icons.CALENDAR_MONTH),
    ("Notes", ft.Icons.STICKY_NOTE_2_OUTLINED, ft.Icons.STICKY_NOTE_2),
]
MESSAGES = [
    ("Grace", "Lab moved to room 204"),
    ("Alan", "Can you review my pull request?"),
    ("Ada", "Notes from Tuesday's lecture"),
    ("Linus", "Pizza on Friday?"),
]
EVENTS = [("Mon 09:00", "Data structures"), ("Tue 13:00", "Study group"), ("Thu 10:00", "Office hours")]


def heading(text: str) -> ft.Control:
    return ft.Text(text, theme_style=ft.TextThemeStyle.HEADLINE_SMALL)


@ft.component
def InboxScreen():
    return ft.Column(
        [heading("Inbox")]
        + [
            ft.ListTile(
                leading=ft.CircleAvatar(content=ft.Text(name[0]), bgcolor=ft.Colors.PRIMARY_CONTAINER, color=ft.Colors.ON_PRIMARY_CONTAINER),
                title=ft.Text(name),
                subtitle=ft.Text(subject),
            )
            for name, subject in MESSAGES
        ]
    )


@ft.component
def CalendarScreen():
    return ft.Column(
        [heading("Calendar")]
        + [ft.ListTile(leading=ft.Icon(ft.Icons.EVENT), title=ft.Text(what), subtitle=ft.Text(when)) for when, what in EVENTS]
    )


@ft.component
def NotesScreen(kept: str, on_kept):
    lost, set_lost = ft.use_state("")  # state INSIDE the component that moves
    return ft.Column(
        spacing=12,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            heading("Notes"),
            ft.Text("Type in both, then resize across 600.", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.TextField(
                label="Kept: state lifted up to App",
                value=kept,
                multiline=True,
                min_lines=2,
                on_change=lambda e: on_kept(e.control.value),
            ),
            ft.TextField(
                label="Lost: state inside NotesScreen",
                value=lost,
                multiline=True,
                min_lines=2,
                on_change=lambda e: set_lost(e.control.value),
            ),
        ],
    )


@ft.component
def App(screen: Screen):
    tab, set_tab = ft.use_state(0)
    kept, set_kept = ft.use_state("")  # lifted: survives any layout change

    size = screen.size_class
    if tab == 0:
        body = InboxScreen()
    elif tab == 1:
        body = CalendarScreen()
    else:
        body = NotesScreen(kept, set_kept)

    def changed(e):
        set_tab(e.control.selected_index)

    if size == "compact":
        # Phone: the screen goes straight into the View; the bar sits at the bottom.
        content = [body]
        bar = ft.NavigationBar(
            selected_index=tab,
            on_change=changed,
            destinations=[ft.NavigationBarDestination(icon=i, selected_icon=s, label=l) for l, i, s in DESTINATIONS],
        )
    else:
        # Wider: a rail beside the screen, extended (labels beside icons) from 840.
        extended = size in ("expanded", "large")
        rail = ft.NavigationRail(
            selected_index=tab,
            on_change=changed,
            extended=extended,
            label_type=None if extended else ft.NavigationRailLabelType.ALL,
            min_extended_width=200,
            leading=ft.FloatingActionButton(icon=ft.Icons.EDIT, content="Compose" if extended else None),
            destinations=[ft.NavigationRailDestination(icon=i, selected_icon=s, label=l) for l, i, s in DESTINATIONS],
        )
        content = [
            ft.Row(
                expand=True,
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[rail, ft.VerticalDivider(width=1), ft.Container(expand=True, padding=16, content=body)],
            )
        ]
        bar = None

    nav_name = {"compact": "NavigationBar", "medium": "NavigationRail"}.get(size, "NavigationRail, extended")
    return ft.View(
        route="/",
        padding=0 if bar is None else 16,
        appbar=ft.AppBar(
            title=ft.Text("Campus Mail"),
            center_title=False,
            actions=[ft.Container(padding=ft.Padding.only(right=16), content=ft.Text(f"{screen.width:.0f} · {nav_name}", size=12))],
        ),
        navigation_bar=bar,
        controls=content,
    )


def main(page: ft.Page):
    page.title = "Adaptive navigation"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_PURPLE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App, watch_screen(page))


if __name__ == "__main__":
    ft.run(main)
