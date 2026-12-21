"""
Example 05 - Building Blocks (Functions That Return Controls)
=============================================================
Writing one giant nested expression in main() gets unreadable fast. Instead,
write small functions that BUILD and RETURN a piece of the tree. Each call
makes a fresh set of controls, so the same function can be used many times.

Also: keep your DATA (plain lists/dicts) separate from your UI. A loop turns
data into controls.

Run it:
    flet run examples/05_building_blocks.py
"""

import flet as ft

# ---- Data: plain Python, no Flet in sight ----------------------------------
PEOPLE = [
    {"name": "Ada Lovelace", "role": "First programmer", "year": 1843},
    {"name": "Grace Hopper", "role": "Compiler pioneer", "year": 1952},
    {"name": "Alan Turing", "role": "Theory of computation", "year": 1936},
    {"name": "Katherine Johnson", "role": "Orbital mechanics", "year": 1962},
]


# ---- Building blocks: functions that return controls -----------------------
def section_title(text: str) -> ft.Text:
    return ft.Text(text, size=20, weight=ft.FontWeight.BOLD)


def stat_tile(icon: ft.IconData, label: str, value: str) -> ft.Container:
    return ft.Container(
        expand=True,  # share the Row's width equally with the other tiles
        padding=12,
        border_radius=12,
        bgcolor=ft.Colors.INDIGO_50,
        content=ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(icon, color=ft.Colors.INDIGO),
                ft.Text(value, size=22, weight=ft.FontWeight.BOLD),
                ft.Text(label, size=12, color=ft.Colors.GREY_700),
            ],
        ),
    )


def person_card(person: dict) -> ft.Card:
    """Turn ONE dict of data into ONE card of controls."""
    return ft.Card(
        content=ft.Container(
            padding=16,
            content=ft.Row(
                controls=[
                    ft.CircleAvatar(content=ft.Text(person["name"][0])),
                    ft.Column(
                        spacing=2,
                        controls=[
                            ft.Text(person["name"], size=18, weight=ft.FontWeight.BOLD),
                            ft.Text(f'{person["role"]} · {person["year"]}'),
                        ],
                    ),
                ]
            ),
        )
    )


# ---- main: short, because the blocks do the work ---------------------------
def main(page: ft.Page):
    page.title = "Building Blocks"
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO
    page.appbar = ft.AppBar(title=ft.Text("Computing Pioneers"))

    earliest = min(p["year"] for p in PEOPLE)

    page.add(
        ft.Row(
            controls=[
                stat_tile(ft.Icons.PEOPLE, "People", str(len(PEOPLE))),
                stat_tile(ft.Icons.HISTORY, "Earliest", str(earliest)),
            ]
        ),
        section_title("Pioneers"),
        # A list comprehension: one card per dict. Add a person to PEOPLE
        # and a new card appears - no UI code changes needed.
        *[person_card(p) for p in PEOPLE],
    )


if __name__ == "__main__":
    ft.run(main)
