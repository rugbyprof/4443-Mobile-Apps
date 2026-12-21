"""
Example 06 - Grids and Loading More
===================================
A campus directory of 400 people. Nobody wants all 400 at once, and a
real server wouldn't send them anyway: it sends a PAGE at a time. The
list asks for the next page when you scroll near the bottom ("infinite
scroll").

    fetch_page(offset, size)     pretend server: waits, then returns a slice

    on_scroll  ->  near the bottom?  ->  load_more()
                                          fetch the next page
                                          append it:  items + page

Three things make or break it:

1. A guard. Scroll events arrive many times a second, and they keep
   coming while a page is loading. Without a guard you fetch page 2
   four times. Use a ref (use_ref) as the guard, not state: a handler
   reads a ref's CURRENT value, but a state variable in a handler is
   the value from the render that made it, and a burst of scroll
   events all arrive before the next render.

2. Count what you've loaded in a ref too, and append with an updater
   (set_items(lambda current: current + page)), so a late event from an
   old render can't ask for the same page twice.

3. Say what's happening at the bottom: a spinner while loading, and
   "That's everyone" at the end, so people know to stop scrolling.

If the first page doesn't fill the screen, there is nothing to scroll
and on_scroll never fires: load enough to fill it (or add a button).

Grid or list
    ft.GridView(max_extent=120) fits as many 120-wide columns as the
    screen allows: 3 on a phone, more when the window is wider (Module 08).
    child_aspect_ratio is width / height of each tile. GridView builds
    lazily, like ListView, and has the same on_scroll.

Run it:
    flet run examples/06_grid_and_paging.py
"""

import asyncio

import flet as ft
from contacts import FIRST, GROUPS, LAST, Contact, avatar

# 400 people, each first name with each last name, mixed so the grid
# doesn't start with twenty Adas.
DIRECTORY = tuple(
    Contact(
        id=i + 1,
        first=FIRST[i % 20],
        last=LAST[(i // 20 + i * 3) % 20],
        phone=f"+1 940 555 01{i % 100:02d}",
        email="",
        group=GROUPS[i % 4],
    )
    for i in range(400)
)
PAGE_SIZE = 30


async def fetch_page(offset, size):
    """Pretend to ask a server. Module 12 does this for real."""
    await asyncio.sleep(0.8)
    return DIRECTORY[offset : offset + size]


def person_card(c):
    return ft.Container(
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border_radius=12,
        padding=8,
        content=ft.Column(
            spacing=2,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                avatar(c, 24),
                ft.Text(c.first, weight=ft.FontWeight.BOLD, max_lines=1),
                ft.Text(c.last, size=12, color=ft.Colors.ON_SURFACE_VARIANT, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            ],
        ),
    )


def person_row(c):
    return ft.ListTile(leading=avatar(c), title=ft.Text(c.name), subtitle=ft.Text(f"{c.group} · {c.phone}"))


@ft.component
def App():
    items, set_items = ft.use_state(())
    loading, set_loading = ft.use_state(False)
    layout, set_layout = ft.use_state("grid")
    busy = ft.use_ref(False)   # the guard
    loaded = ft.use_ref(0)     # how many we have asked for and got

    async def load_more():
        if busy.current or loaded.current >= len(DIRECTORY):
            return
        busy.current = True
        set_loading(True)
        page_ = await fetch_page(loaded.current, PAGE_SIZE)
        loaded.current += len(page_)
        set_items(lambda current: current + page_)
        set_loading(False)
        busy.current = False

    ft.use_effect(load_more, [])  # the first page, once

    async def scrolled(e: ft.OnScrollEvent):
        if e.pixels >= e.max_scroll_extent - 300:  # within 300 px of the end
            await load_more()

    if layout == "grid":
        body = ft.GridView(
            expand=True,
            max_extent=120,
            child_aspect_ratio=0.9,
            spacing=8,
            run_spacing=8,
            padding=12,
            scroll_interval=50,
            on_scroll=scrolled,
            controls=[person_card(c) for c in items],
        )
    else:
        body = ft.ListView(
            expand=True,
            scroll_interval=50,
            on_scroll=scrolled,
            controls=[person_row(c) for c in items],
        )

    done = len(items) >= len(DIRECTORY)
    if loading:
        status = [ft.ProgressRing(width=16, height=16, stroke_width=2), ft.Text("Loading more…" if items else "Loading…")]
    elif done:
        status = [ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, size=18, color=ft.Colors.PRIMARY), ft.Text(f"That's everyone: {len(items)} people")]
    else:
        status = [ft.Text(f"Showing {len(items)} of {len(DIRECTORY)}. Scroll for more.")]

    return ft.View(
        route="/",
        padding=0,
        spacing=0,
        appbar=ft.AppBar(
            title=ft.Text("Directory"),
            center_title=False,
            actions=[
                ft.SegmentedButton(
                    selected=[layout],
                    show_selected_icon=False,
                    segments=[
                        ft.Segment(value="grid", icon=ft.Icon(ft.Icons.GRID_VIEW), tooltip="Grid"),
                        ft.Segment(value="list", icon=ft.Icon(ft.Icons.VIEW_LIST), tooltip="List"),
                    ],
                    on_change=lambda e: set_layout(e.control.selected[0]),
                ),
                ft.Container(width=12),
            ],
        ),
        controls=[
            body,
            ft.Container(
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                padding=ft.Padding.symmetric(horizontal=16, vertical=10),
                content=ft.Row(status, spacing=10, alignment=ft.MainAxisAlignment.CENTER),
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "Grid and paging"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.GREEN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
