"""
Example 04 - The CS Club App, Declarative Style
===============================================
Module 01, Example 07 (CS Club) rebuilt with components. Same screen, same behaviour.
Compare the two files side by side:

    Module 01: build once, keep references (interested_text, about_box),
        change their properties in handlers, call page.update().
    This file: describe the screen from STATE (interested, show_about);
        handlers only call setters; Flet works out what changed.

To declare the app bar, FAB and bottom bar as part of the component too,
the root component returns an ft.View (a full screen with slots) and we
start it with page.render_views().

Run it:
    flet run examples/04_club_app_components.py
"""

import flet as ft

# ---- Constants and data (unchanged from Module 01, example 07) --------------------------
APP_TITLE = "CS Club"
ACCENT = ft.Colors.DEEP_PURPLE

ABOUT = (
    "We meet weekly to build projects, practise for coding interviews and "
    "eat an unreasonable amount of pizza. Everyone is welcome."
)

MEETINGS = [
    {"title": "Intro to Git", "when": "Mon 5:00 PM", "room": "Bolin 101", "icon": ft.Icons.CALL_SPLIT},
    {"title": "Build a Flet App", "when": "Wed 6:00 PM", "room": "Bolin 209", "icon": ft.Icons.PHONE_ANDROID},
    {"title": "Interview Practice", "when": "Fri 4:00 PM", "room": "Library 2F", "icon": ft.Icons.RECORD_VOICE_OVER},
]


# ---- Components ----------------------------------------------------------------
@ft.component
def Header(meeting_count: int):
    return ft.Container(
        padding=20,
        border_radius=16,
        bgcolor=ACCENT,
        content=ft.Column(
            spacing=4,
            controls=[
                ft.Icon(ft.Icons.TERMINAL, color=ft.Colors.WHITE, size=40),
                ft.Text("Welcome to CS Club", size=26, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ft.Text(f"{meeting_count} meetings this week", color=ft.Colors.WHITE_70),
            ],
        ),
    )


@ft.component
def MeetingCard(meeting: dict):
    return ft.Card(
        content=ft.Container(
            padding=12,
            content=ft.Row(
                controls=[
                    ft.Icon(meeting["icon"], color=ACCENT, size=32),
                    ft.Column(
                        spacing=2,
                        expand=True,
                        controls=[
                            ft.Text(meeting["title"], size=16, weight=ft.FontWeight.BOLD),
                            ft.Text(f'{meeting["when"]} · {meeting["room"]}', color=ft.Colors.GREY_700),
                        ],
                    ),
                ]
            ),
        )
    )


@ft.component
def App():
    # State replaces the "controls that change later" from Module 01's version.
    interested, set_interested = ft.use_state(0)
    show_about, set_show_about = ft.use_state(False)

    word = "person" if interested == 1 else "people"

    return ft.View(
        route="/",
        padding=16,
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(
            title=ft.Text(APP_TITLE),
            bgcolor=ACCENT,
            color=ft.Colors.WHITE,
            actions=[
                ft.IconButton(
                    ft.Icons.INFO_OUTLINE,
                    tooltip="About",
                    on_click=lambda: set_show_about(not show_about),
                )
            ],
        ),
        floating_action_button=ft.FloatingActionButton(
            icon=ft.Icons.THUMB_UP,
            tooltip="I'm interested",
            on_click=lambda: set_interested(interested + 1),
        ),
        bottom_appbar=ft.BottomAppBar(
            bgcolor=ACCENT,
            content=ft.Text(f"{interested} {word} interested", color=ft.Colors.WHITE),
        ),
        controls=[
            Header(len(MEETINGS)),
            ft.Container(
                visible=show_about,  # described from state, not toggled by hand
                padding=12,
                border_radius=12,
                bgcolor=ft.Colors.DEEP_PURPLE_50,
                content=ft.Text(ABOUT),
            ),
            ft.Text("This week", size=18, weight=ft.FontWeight.BOLD),
            *[MeetingCard(m) for m in MEETINGS],
        ],
    )


def main(page: ft.Page):
    page.title = APP_TITLE
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
