"""
Example 08 - Profile Screen (the module's practical application)
================================================================
A complete profile screen built from this module's layout tools:

    SafeArea                     keeps content out of the notch / status bar
    Column (scrolls)
      header()       Stack       cover photo, buttons and an avatar that overlaps it
      identity()     Column      name, handle, bio, details that wrap
      stats_card()   Card + Row  three expanding Columns split by VerticalDividers
      actions        Row         two buttons that share the width (expand)
      skills         Row(wrap)   tags flowing onto extra lines
      projects       GridView    a 3-column grid of tiles
      contact_card() Card        ListTiles

The layout is plain functions that take data and return controls, so you
can swap PROFILE for someone else and get their profile.

Run it:
    flet run examples/08_profile_screen.py
    flet run --android examples/08_profile_screen.py   # or --ios
"""

# 1. ---- Imports -------------------------------------------------------------
import flet as ft

# 2. ---- Constants and data --------------------------------------------------
ACCENT = ft.Colors.DEEP_PURPLE
COVER_HEIGHT = 150
AVATAR_RADIUS = 46

PROFILE = {
    "name": "Ada Lovelace",
    "handle": "@ada",
    "role": "Computer Science · Class of 2027",
    "bio": "Writes programs for machines that don't exist yet. Into mobile apps, maths and long walks with a notebook.",
    "location": "Campus Town",
    "website": "ada.example.edu",
    "joined": "Joined Aug 2024",
    "posts": 42,
    "followers": 1280,
    "following": 180,
    "skills": ["Python", "Flet", "Git", "SQL", "Linux", "Algorithms", "UI design"],
    "projects": [
        {"name": "Study Timer", "icon": ft.Icons.TIMER, "colors": [ft.Colors.INDIGO_300, ft.Colors.INDIGO_700]},
        {"name": "Bus Tracker", "icon": ft.Icons.DIRECTIONS_BUS, "colors": [ft.Colors.TEAL_300, ft.Colors.TEAL_700]},
        {"name": "Recipe Box", "icon": ft.Icons.RESTAURANT, "colors": [ft.Colors.ORANGE_300, ft.Colors.DEEP_ORANGE_700]},
        {"name": "Chess Bot", "icon": ft.Icons.EXTENSION, "colors": [ft.Colors.BLUE_GREY_300, ft.Colors.BLUE_GREY_700]},
        {"name": "Weather", "icon": ft.Icons.CLOUD, "colors": [ft.Colors.LIGHT_BLUE_300, ft.Colors.BLUE_700]},
        {"name": "Club Site", "icon": ft.Icons.GROUPS, "colors": [ft.Colors.PINK_300, ft.Colors.PINK_700]},
    ],
    "email": "ada@example.edu",
    "phone": "(555) 010-1815",
}


# 3. ---- Building blocks -----------------------------------------------------
def initials(name: str) -> str:
    return "".join(part[0] for part in name.split()[:2]).upper()


def round_icon_button(icon: ft.IconData, tooltip: str, **position) -> ft.Container:
    """An icon on a dark see-through circle, readable on any photo."""
    return ft.Container(
        bgcolor=ft.Colors.BLACK_38,
        shape=ft.BoxShape.CIRCLE,
        content=ft.IconButton(icon, icon_color=ft.Colors.WHITE, tooltip=tooltip),
        **position,
    )


def header(profile: dict) -> ft.Stack:
    """Cover photo with an avatar hanging off its bottom edge.

    The Stack is taller than the cover by AVATAR_RADIUS (+4 for the ring),
    so the bottom half of the avatar has room below the photo.
    """
    return ft.Stack(
        height=COVER_HEIGHT + AVATAR_RADIUS + 4,
        controls=[
            ft.Container(
                left=0, top=0, right=0, height=COVER_HEIGHT,
                image=ft.DecorationImage(src="cover.png", fit=ft.BoxFit.COVER),
            ),
            round_icon_button(ft.Icons.ARROW_BACK, "Back", left=8, top=8),
            round_icon_button(ft.Icons.SETTINGS, "Settings", right=8, top=8),
            ft.Container(
                left=16,
                top=COVER_HEIGHT - AVATAR_RADIUS - 4,  # centred on the cover's bottom edge
                shape=ft.BoxShape.CIRCLE,
                border=ft.Border.all(4, ft.Colors.SURFACE),  # a ring the colour of the page
                content=ft.CircleAvatar(
                    content=ft.Text(initials(profile["name"]), size=30),
                    bgcolor=ACCENT,
                    color=ft.Colors.WHITE,
                    radius=AVATAR_RADIUS,
                ),
            ),
            ft.OutlinedButton("Edit profile", icon=ft.Icons.EDIT, right=16, bottom=0),
        ],
    )


def detail(icon: ft.IconData, text: str) -> ft.Row:
    return ft.Row(
        spacing=4,
        tight=True,  # only as wide as icon + text, so several fit on a line
        controls=[ft.Icon(icon, size=16, color=ft.Colors.GREY_700), ft.Text(text, color=ft.Colors.GREY_700)],
    )


def identity(profile: dict) -> ft.Column:
    return ft.Column(
        spacing=6,
        controls=[
            ft.Row(
                spacing=6,
                controls=[
                    ft.Text(profile["name"], theme_style=ft.TextThemeStyle.HEADLINE_SMALL, weight=ft.FontWeight.BOLD),
                    ft.Icon(ft.Icons.VERIFIED, color=ACCENT, size=20),
                ],
            ),
            ft.Text(f'{profile["handle"]} · {profile["role"]}', color=ft.Colors.GREY_700),
            ft.Text(profile["bio"]),
            ft.Row(
                wrap=True,  # details flow onto a second line on narrow phones
                spacing=16,
                run_spacing=4,
                controls=[
                    detail(ft.Icons.PLACE, profile["location"]),
                    detail(ft.Icons.LINK, profile["website"]),
                    detail(ft.Icons.CALENDAR_MONTH, profile["joined"]),
                ],
            ),
        ],
    )


def stat(value_text: ft.Text, label: str) -> ft.Column:
    return ft.Column(
        expand=True,  # three of these share the Row equally
        spacing=0,
        alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[value_text, ft.Text(label, size=12, color=ft.Colors.GREY_700)],
    )


def stats_card(posts: ft.Text, followers: ft.Text, following: ft.Text) -> ft.Card:
    divider = lambda: ft.VerticalDivider(leading_indent=14, trailing_indent=14)
    return ft.Card(
        margin=0,  # line up with the text above and below
        content=ft.Container(
            height=70,  # VerticalDividers need a Row with a height
            content=ft.Row(
                spacing=0,
                controls=[stat(posts, "Posts"), divider(), stat(followers, "Followers"), divider(), stat(following, "Following")],
            ),
        ),
    )


def section_title(text: str) -> ft.Text:
    return ft.Text(text, theme_style=ft.TextThemeStyle.TITLE_MEDIUM, weight=ft.FontWeight.BOLD)


def skill_tag(text: str) -> ft.Container:
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=12, vertical=6),
        border_radius=16,
        bgcolor=ft.Colors.DEEP_PURPLE_50,
        content=ft.Text(text, color=ft.Colors.DEEP_PURPLE_900),
    )


def project_tile(project: dict) -> ft.Container:
    return ft.Container(
        border_radius=12,
        padding=8,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT, colors=project["colors"]
        ),
        content=ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=4,
            controls=[
                ft.Icon(project["icon"], color=ft.Colors.WHITE, size=30),
                ft.Text(project["name"], color=ft.Colors.WHITE, size=12, weight=ft.FontWeight.W_500,
                        text_align=ft.TextAlign.CENTER),
            ],
        ),
    )


def projects_grid(projects: list[dict]) -> ft.GridView:
    return ft.GridView(
        runs_count=3,  # always 3 columns; tile size follows the screen width
        child_aspect_ratio=1.0,
        spacing=8,
        run_spacing=8,
        controls=[project_tile(p) for p in projects],
    )


def contact_card(profile: dict) -> ft.Card:
    return ft.Card(
        variant=ft.CardVariant.OUTLINED,
        margin=0,
        content=ft.Column(
            spacing=0,
            controls=[
                ft.ListTile(leading=ft.Icon(ft.Icons.EMAIL), title=ft.Text(profile["email"]), subtitle=ft.Text("Email")),
                ft.Divider(height=1),
                ft.ListTile(leading=ft.Icon(ft.Icons.PHONE), title=ft.Text(profile["phone"]), subtitle=ft.Text("Phone")),
                ft.Divider(height=1),
                ft.ListTile(
                    leading=ft.Icon(ft.Icons.LANGUAGE),
                    title=ft.Text(profile["website"]),
                    subtitle=ft.Text("Website"),
                    trailing=ft.Icon(ft.Icons.OPEN_IN_NEW, size=18),
                ),
            ],
        ),
    )


def phone_preview(page: ft.Page):
    """Make the desktop window phone-sized. Ignored on phones and browsers."""
    if not page.web:
        page.window.width = 393
        page.window.height = 852


# 4. ---- main ----------------------------------------------------------------
def main(page: ft.Page):
    # a. Page setup
    page.title = "Profile"
    page.padding = 0  # the cover photo runs edge to edge
    page.scroll = ft.ScrollMode.AUTO
    page.theme_mode = ft.ThemeMode.LIGHT
    phone_preview(page)

    profile = PROFILE

    # b. Controls that change later
    following = False
    follower_count = ft.Text(f'{profile["followers"]:,}', size=20, weight=ft.FontWeight.BOLD)
    follow_button = ft.FilledButton("Follow", icon=ft.Icons.PERSON_ADD, expand=True)

    # c. Event handlers
    def toggle_follow(e):
        nonlocal following
        following = not following
        follower_count.value = f'{profile["followers"] + (1 if following else 0):,}'
        follow_button.content = "Following" if following else "Follow"
        follow_button.icon = ft.Icons.CHECK if following else ft.Icons.PERSON_ADD
        page.update()

    follow_button.on_click = toggle_follow

    # d. Assemble
    body = ft.Container(
        padding=ft.Padding.only(left=16, right=16, top=8, bottom=24),
        content=ft.Column(
            spacing=16,
            controls=[
                identity(profile),
                stats_card(
                    ft.Text(str(profile["posts"]), size=20, weight=ft.FontWeight.BOLD),
                    follower_count,
                    ft.Text(str(profile["following"]), size=20, weight=ft.FontWeight.BOLD),
                ),
                ft.Row(
                    controls=[
                        follow_button,
                        ft.OutlinedButton("Message", icon=ft.Icons.CHAT_BUBBLE_OUTLINE, expand=True),
                        ft.IconButton(ft.Icons.SHARE, tooltip="Share"),
                    ]
                ),
                section_title("Skills"),
                ft.Row(wrap=True, spacing=8, run_spacing=8, controls=[skill_tag(s) for s in profile["skills"]]),
                section_title("Projects"),
                projects_grid(profile["projects"]),
                section_title("Contact"),
                contact_card(profile),
            ],
        ),
    )

    page.add(
        ft.SafeArea(
            content=ft.Column(spacing=0, controls=[header(profile), body]),
        )
    )


# 5. ---- Run -----------------------------------------------------------------
if __name__ == "__main__":
    ft.run(main)
