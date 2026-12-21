"""
Example 08 - Interactive Control Gallery: Badge Designer
========================================================
The module's practical application. Every family of controls from this
module appears below, and each one edits a live preview of a badge.

The pattern (worth stealing for the exercise):

    controls  --read_values()-->  dict of plain values  --badge()-->  preview

  * read_values() collects the .value of every input into ONE dict.
  * badge(values) is a building-block function (Module 01) that turns that
    dict into controls. It knows nothing about the input controls.
  * refresh() glues them together and runs whenever any input changes.

Run it:
    flet run examples/08_control_gallery.py
"""

import flet as ft

# ---- Constants and data --------------------------------------------------------
ROLES = ["Student", "Teaching Assistant", "Instructor", "Alumni"]
ACCENTS = {
    "Indigo": ft.Colors.INDIGO,
    "Teal": ft.Colors.TEAL,
    "Orange": ft.Colors.DEEP_ORANGE,
    "Pink": ft.Colors.PINK,
}
INTERESTS = ["Python", "Mobile", "AI", "Games", "Security", "Web"]

DEFAULTS = {
    "name": "Ada Lovelace",
    "email": "ada@example.edu",
    "role": "Student",
    "accent": "Indigo",
    "avatar": "initials",
    "name_size": 24,
    "dark": False,
    "show_email": True,
    "verified": False,
    "interests": ["Python"],
}


# ---- Building blocks --------------------------------------------------------------
def initials(name: str) -> str:
    parts = name.split()
    return "".join(p[0] for p in parts[:2]).upper() or "?"


def avatar(values: dict, accent: str) -> ft.CircleAvatar:
    if values["avatar"] == "photo":
        return ft.CircleAvatar(foreground_image_src="landscape.png", radius=36)
    if values["avatar"] == "icon":
        return ft.CircleAvatar(content=ft.Icon(ft.Icons.PERSON, size=36), bgcolor=accent, color=ft.Colors.WHITE, radius=36)
    return ft.CircleAvatar(content=ft.Text(initials(values["name"]), size=24), bgcolor=accent, color=ft.Colors.WHITE, radius=36)


def badge(values: dict) -> ft.Container:
    """Turn a dict of plain values into the badge preview."""
    accent = ACCENTS[values["accent"]]
    text_color = ft.Colors.WHITE if values["dark"] else ft.Colors.BLACK

    name_row = ft.Row(
        spacing=6,
        wrap=True,  # long names push the tick onto the next line instead of off-screen
        controls=[ft.Text(values["name"] or "(your name)", size=values["name_size"], weight=ft.FontWeight.BOLD, color=text_color)],
    )
    if values["verified"]:
        name_row.controls.append(ft.Icon(ft.Icons.VERIFIED, color=accent, tooltip="Verified"))

    details = [
        name_row,
        ft.Text(values["role"] or "(no role)", color=accent, weight=ft.FontWeight.W_500),
    ]
    if values["show_email"] and values["email"]:
        details.append(ft.Text(values["email"], color=text_color, size=12))
    if values["interests"]:
        details.append(
            ft.Row(
                wrap=True,
                spacing=4,
                controls=[
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                        border_radius=12,
                        bgcolor=accent,
                        content=ft.Text(i, size=11, color=ft.Colors.WHITE),
                    )
                    for i in values["interests"]
                ],
            )
        )

    return ft.Container(
        padding=16,
        border_radius=16,
        bgcolor=ft.Colors.GREY_900 if values["dark"] else ft.Colors.WHITE,
        border=ft.Border.all(3, accent),
        content=ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[avatar(values, accent), ft.Column(spacing=4, expand=True, controls=details)],
        ),
    )


def section(title: str, icon: ft.IconData, *controls: ft.Control) -> ft.Card:
    return ft.Card(
        content=ft.Container(
            padding=12,
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,  # inputs fill the card
                controls=[
                    ft.Row([ft.Icon(icon), ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_MEDIUM)]),
                    *controls,
                ]
            ),
        )
    )


# ---- main -------------------------------------------------------------------------
def main(page: ft.Page):
    page.title = "Badge Designer"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 420
        page.window.height = 900

    # -- Inputs (one per control family) --
    name = ft.TextField(label="Name", capitalization=ft.TextCapitalization.WORDS)
    email = ft.TextField(label="Email", keyboard_type=ft.KeyboardType.EMAIL)
    role = ft.Dropdown(label="Role", options=[ft.DropdownOption(r) for r in ROLES], expand=True)
    accent = ft.RadioGroup(content=ft.Row(spacing=0, controls=[ft.Radio(value=a, label=a) for a in ACCENTS]))
    avatar_style = ft.SegmentedButton(
        segments=[
            ft.Segment(value="initials", label=ft.Text("Initials")),
            ft.Segment(value="icon", label=ft.Text("Icon")),
            ft.Segment(value="photo", label=ft.Text("Photo")),
        ],
        selected=["initials"],
    )
    name_size = ft.Slider(min=16, max=36, divisions=10, label="{value}")
    dark = ft.Switch(label="Dark card")
    show_email = ft.Switch(label="Show email")
    verified = ft.Checkbox(label="Verified")
    interest_chips = [ft.Chip(label=i) for i in INTERESTS]

    preview = ft.Container()
    status = ft.Text(theme_style=ft.TextThemeStyle.BODY_SMALL, color=ft.Colors.GREY_700, text_align=ft.TextAlign.END)

    # -- Read every input into plain data --
    def read_values() -> dict:
        return {
            "name": name.value.strip(),
            "email": email.value.strip(),
            "role": role.value,
            "accent": accent.value,
            "avatar": avatar_style.selected[0],
            "name_size": int(name_size.value),
            "dark": dark.value,
            "show_email": show_email.value,
            "verified": verified.value,
            "interests": [c.label for c in interest_chips if c.selected],
        }

    # -- Write plain data back into every input --
    def write_values(values: dict):
        name.value = values["name"]
        email.value = values["email"]
        role.value = values["role"]
        accent.value = values["accent"]
        avatar_style.selected = [values["avatar"]]
        name_size.value = values["name_size"]
        dark.value = values["dark"]
        show_email.value = values["show_email"]
        verified.value = values["verified"]
        for chip in interest_chips:
            chip.selected = chip.label in values["interests"]

    # -- Handlers --
    def refresh(e=None):
        preview.content = badge(read_values())
        status.value = ""
        page.update()

    def reset(e):
        write_values(DEFAULTS)
        refresh()

    def save(e):
        values = read_values()
        print("Saved badge:", values)  # a real app would store this (Module 14)
        status.value = f"Saved! {len(values)} settings printed to the terminal."
        page.update()

    # Every input calls refresh when it changes.
    for control in (name, email, accent, avatar_style, name_size, dark, show_email, verified):
        control.on_change = refresh
    role.on_select = refresh
    for chip in interest_chips:
        chip.on_select = refresh

    # -- Assemble --
    page.appbar = ft.AppBar(title=ft.Text("Badge Designer"), bgcolor=ft.Colors.INDIGO, color=ft.Colors.WHITE)
    page.add(
        preview,
        ft.Row(
            alignment=ft.MainAxisAlignment.END,
            controls=[
                ft.OutlinedButton("Reset", icon=ft.Icons.RESTART_ALT, on_click=reset),
                ft.FilledButton("Save", icon=ft.Icons.SAVE, on_click=save),
            ],
        ),
        status,
        section("Text input", ft.Icons.KEYBOARD, name, email),
        section("Choices", ft.Icons.CHECKLIST, ft.Row([role]), ft.Text("Accent colour"), accent, ft.Text("Avatar"), avatar_style),
        section("Slider", ft.Icons.TUNE, ft.Text("Name size"), name_size),
        section("Toggles", ft.Icons.TOGGLE_ON, dark, show_email, verified),
        section("Interests (chips)", ft.Icons.LABEL, ft.Row(wrap=True, controls=interest_chips)),
    )

    write_values(DEFAULTS)
    refresh()


if __name__ == "__main__":
    ft.run(main)
