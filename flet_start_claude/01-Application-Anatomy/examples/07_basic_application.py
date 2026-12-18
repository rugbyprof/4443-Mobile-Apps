"""
Example 07 - A Basic Application (putting it all together)
==========================================================
The module's practical application: a home screen for a computer-science
club. It uses every idea from this module and follows the file layout we
will use for the rest of the course:

    1. imports
    2. constants and data      (plain Python)
    3. building-block functions (return controls)
    4. main(page)
         a. page setup
         b. controls that will change later (named variables)
         c. event handlers
         d. assemble the screen (slots + body)
    5. ft.run(main)

Run it:
    flet run examples/07_basic_application.py
    flet run --android examples/07_basic_application.py   # or --ios
"""

# 1. ---- Imports -------------------------------------------------------------
import flet as ft

# 2. ---- Constants and data --------------------------------------------------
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


# 3. ---- Building blocks -----------------------------------------------------
def header() -> ft.Container:
    return ft.Container(
        padding=20,
        border_radius=16,
        bgcolor=ACCENT,
        content=ft.Column(
            spacing=4,
            controls=[
                ft.Icon(ft.Icons.TERMINAL, color=ft.Colors.WHITE, size=40),
                ft.Text("Welcome to CS Club", size=26, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ft.Text(f"{len(MEETINGS)} meetings this week", color=ft.Colors.WHITE_70),
            ],
        ),
    )


def section_title(text: str) -> ft.Text:
    return ft.Text(text, size=18, weight=ft.FontWeight.BOLD)


def meeting_card(meeting: dict) -> ft.Card:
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


def phone_preview(page: ft.Page):
    """Make the desktop window phone-sized. Ignored on phones and browsers."""
    if not page.web:
        page.window.width = 393
        page.window.height = 852


# 4. ---- main ----------------------------------------------------------------
def main(page: ft.Page):
    # a. Page setup
    page.title = APP_TITLE
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    page.theme_mode = ft.ThemeMode.LIGHT  # themes are Module 07
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH  # full-width body
    phone_preview(page)

    # b. Controls that will change later get names
    interested_count = 0
    interested_text = ft.Text("0 people interested", color=ft.Colors.WHITE)
    about_box = ft.Container(
        visible=False,  # hidden until the info button is pressed
        padding=12,
        border_radius=12,
        bgcolor=ft.Colors.DEEP_PURPLE_50,
        content=ft.Text(ABOUT),
    )

    # c. Event handlers
    def toggle_about(e):
        about_box.visible = not about_box.visible
        page.update()

    def im_interested(e):
        nonlocal interested_count
        interested_count += 1
        word = "person" if interested_count == 1 else "people"
        interested_text.value = f"{interested_count} {word} interested"
        page.update()

    # d. Assemble: slots ...
    page.appbar = ft.AppBar(
        title=ft.Text(APP_TITLE),
        bgcolor=ACCENT,
        color=ft.Colors.WHITE,
        actions=[ft.IconButton(ft.Icons.INFO_OUTLINE, tooltip="About", on_click=toggle_about)],
    )
    page.floating_action_button = ft.FloatingActionButton(
        icon=ft.Icons.THUMB_UP, tooltip="I'm interested", on_click=im_interested
    )
    page.bottom_appbar = ft.BottomAppBar(bgcolor=ACCENT, content=interested_text)

    # ... and body
    page.add(
        header(),
        about_box,
        section_title("This week"),
        *[meeting_card(m) for m in MEETINGS],
    )


# 5. ---- Run -----------------------------------------------------------------
if __name__ == "__main__":
    ft.run(main)
