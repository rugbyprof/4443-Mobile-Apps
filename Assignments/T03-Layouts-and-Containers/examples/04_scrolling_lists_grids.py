"""
Example 04 - Scrolling, ListView and GridView
=============================================
When content is bigger than the screen, something has to scroll.

    page.scroll = ft.ScrollMode.AUTO     the whole page scrolls (Examples 01-03)
    ft.Row(scroll=...)                   a strip that swipes sideways
    ft.ListView(...)                     a scrolling list; builds items lazily
    ft.GridView(...)                     a scrolling grid of tiles

This example uses the most common app layout of all:

    +----------------------+
    | fixed top            |   <- never scrolls
    +----------------------+
    |                      |
    | scrolling middle     |   <- expand=True: takes ALL leftover height,
    |                      |      and scrolls inside it
    +----------------------+
    | fixed bottom bar     |   <- never scrolls
    +----------------------+

The page itself does NOT scroll here (page.scroll is left off). If it did,
the middle would have unlimited height and expand would mean nothing.

Run it:
    flet run examples/04_scrolling_lists_grids.py
"""

import flet as ft

COLORS = [ft.Colors.INDIGO, ft.Colors.TEAL, ft.Colors.DEEP_ORANGE, ft.Colors.PINK, ft.Colors.GREEN, ft.Colors.BROWN]
NAMES = ["Ada", "Alan", "Grace", "Linus", "Margaret", "Guido", "Barbara", "Dennis", "Katherine", "Ken"]
ITEM_COUNT = 60


def story(name: str, color: str) -> ft.Column:
    """An avatar with a caption, for the sideways-scrolling strip."""
    return ft.Column(
        spacing=4,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.CircleAvatar(content=ft.Text(name[0]), bgcolor=color, color=ft.Colors.WHITE, radius=26),
            ft.Text(name, size=12),
        ],
    )


def list_item(i: int) -> ft.ListTile:
    return ft.ListTile(
        leading=ft.CircleAvatar(content=ft.Text(str(i)), bgcolor=COLORS[i % len(COLORS)], color=ft.Colors.WHITE),
        title=ft.Text(f"Message {i}"),
        subtitle=ft.Text(f"From {NAMES[i % len(NAMES)]}"),
        trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
    )


def grid_item(i: int) -> ft.Container:
    return ft.Container(
        bgcolor=COLORS[i % len(COLORS)],
        border_radius=12,
        alignment=ft.Alignment.CENTER,
        content=ft.Text(str(i), color=ft.Colors.WHITE, size=20, weight=ft.FontWeight.BOLD),
    )


def main(page: ft.Page):
    page.title = "Scrolling"
    page.padding = 0  # the bars run edge to edge; sections add their own padding
    page.spacing = 0
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    # page.scroll is deliberately NOT set - see the docstring.
    if not page.web:
        page.window.width = 420
        page.window.height = 860

    # ---- The two scrolling views (only one is visible at a time) ------------
    list_view = ft.ListView(
        controls=[list_item(i) for i in range(1, ITEM_COUNT + 1)],
        expand=True,  # fill the leftover height
    )
    grid_view = ft.GridView(
        controls=[grid_item(i) for i in range(1, ITEM_COUNT + 1)],
        max_extent=110,  # each tile at most 110 px wide; the grid works out the column count
        child_aspect_ratio=1.0,  # square tiles
        spacing=8,
        run_spacing=8,
        padding=12,
        expand=True,
        visible=False,
    )

    view_picker = ft.SegmentedButton(
        segments=[
            ft.Segment(value="list", label=ft.Text("ListView"), icon=ft.Icon(ft.Icons.VIEW_LIST)),
            ft.Segment(value="grid", label=ft.Text("GridView"), icon=ft.Icon(ft.Icons.GRID_VIEW)),
        ],
        selected=["list"],
    )
    status = ft.Text(f"{ITEM_COUNT} messages", expand=True)

    def switch_view(e):
        showing_list = view_picker.selected[0] == "list"
        list_view.visible = showing_list
        grid_view.visible = not showing_list
        page.update()

    view_picker.on_change = switch_view

    # ---- Fixed top ----------------------------------------------------------
    top = ft.Container(
        padding=ft.Padding.only(left=12, right=12, top=12, bottom=8),
        content=ft.Column(
            spacing=8,
            controls=[
                ft.Text("Stories (swipe sideways)", weight=ft.FontWeight.BOLD),
                ft.Row(
                    scroll=ft.ScrollMode.AUTO,  # one line that scrolls horizontally
                    spacing=12,
                    controls=[story(n, COLORS[i % len(COLORS)]) for i, n in enumerate(NAMES)],
                ),
                view_picker,
            ],
        ),
    )

    # ---- Fixed bottom bar ---------------------------------------------------
    bottom = ft.Container(
        padding=12,
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
        content=ft.Row(
            controls=[status, ft.FilledButton("Compose", icon=ft.Icons.EDIT)],
        ),
    )

    # ---- Assemble: top, middle (expand), bottom ---------------------------
    page.appbar = ft.AppBar(title=ft.Text("Inbox"))
    page.add(
        top,
        ft.Divider(height=1),
        list_view,
        grid_view,
        bottom,
    )


if __name__ == "__main__":
    ft.run(main)
