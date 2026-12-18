"""
Example 07 - Layout X-ray: Seeing the Boxes
===========================================
Every screen is rectangles inside rectangles. When a layout misbehaves
("why won't this fill the width?"), the fastest fix is to SEE the boxes.

Turn on the X-ray switch. xray() walks the control tree and outlines

    Row in red,  Column in blue,  Container in green,  Stack in purple

so you can see exactly how much space each one takes.

xray() is a plain function: copy it into your own app while you debug,
then remove it.

Run it:
    flet run examples/07_layout_xray.py
"""

import flet as ft

XRAY_COLORS = {
    ft.Row: ft.Colors.RED,
    ft.Column: ft.Colors.BLUE,
    ft.Container: ft.Colors.GREEN,
    ft.Stack: ft.Colors.PURPLE,
}


# ---- The debugging tool ---------------------------------------------------
def xray(control: ft.Control) -> ft.Control:
    """Return the same tree with every layout box outlined in colour.

    Containers get a border directly. Rows, Columns and Stacks have no border
    property, so they are wrapped in a bordered Container that takes over their
    expand and position settings (otherwise the wrapper would change the layout).
    """
    # 1. X-ray the children first.
    if isinstance(control, (ft.Row, ft.Column, ft.Stack)):
        control.controls = [xray(child) for child in control.controls]
    elif isinstance(getattr(control, "content", None), ft.Control):
        control.content = xray(control.content)

    # 2. Then outline this control.
    color = XRAY_COLORS.get(type(control))
    if color is None:
        return control  # Text, Icon, Button, ... are left alone
    if isinstance(control, ft.Container):
        control.border = ft.Border.all(2, color)
        return control
    wrapper = ft.Container(
        content=control,
        border=ft.Border.all(2, color),
        expand=control.expand,
        left=control.left,
        top=control.top,
        right=control.right,
        bottom=control.bottom,
    )
    # The wrapper now holds the position; the control inside it must not
    # (left/top/... are only allowed on a direct child of a Stack).
    control.left = control.top = control.right = control.bottom = None
    return wrapper


# ---- Something to look at ---------------------------------------------------
def event_card() -> ft.Container:
    return ft.Container(
        padding=12,
        border_radius=12,
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.CircleAvatar(content=ft.Text("CS"), bgcolor=ft.Colors.DEEP_PURPLE, color=ft.Colors.WHITE),
                        ft.Column(
                            expand=True,  # takes the width between avatar and button
                            spacing=0,
                            controls=[
                                ft.Text("Hack Night", weight=ft.FontWeight.BOLD, size=16),
                                ft.Text("Fri 6 PM · Bolin 209", color=ft.Colors.GREY_700),
                            ],
                        ),
                        ft.IconButton(ft.Icons.MORE_VERT),
                    ]
                ),
                ft.Text("Bring a laptop and an idea. Pizza at 7. Beginners very welcome."),
                ft.Row(
                    controls=[
                        ft.OutlinedButton("Details", expand=True),
                        ft.FilledButton("Join", expand=True),
                    ]
                ),
            ]
        ),
    )


def photo_banner() -> ft.Stack:
    return ft.Stack(
        height=120,
        controls=[
            ft.Container(
                left=0, top=0, right=0, bottom=0, border_radius=12,
                image=ft.DecorationImage(src="cover.png", fit=ft.BoxFit.COVER),
            ),
            ft.Container(
                left=12, bottom=12,
                padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                border_radius=12,
                bgcolor=ft.Colors.BLACK_54,
                content=ft.Text("Campus", color=ft.Colors.WHITE),
            ),
        ],
    )


def stats_row() -> ft.Row:
    def stat(value, label):
        return ft.Column(
            expand=True,
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[ft.Text(value, weight=ft.FontWeight.BOLD, size=18), ft.Text(label, size=12)],
        )

    return ft.Row([stat("12", "Events"), stat("340", "Members"), stat("4", "Rooms")])


def sample_screen() -> ft.Column:
    """Built fresh each time, because xray() changes the tree it is given."""
    return ft.Column(
        spacing=16,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[photo_banner(), stats_row(), event_card()],
    )


# ---- main -----------------------------------------------------------------
def main(page: ft.Page):
    page.title = "Layout X-ray"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    if not page.web:
        page.window.width = 420
        page.window.height = 860

    holder = ft.Container(content=sample_screen())
    xray_switch = ft.Switch(label="X-ray")

    def toggle(e):
        holder.content = xray(sample_screen()) if xray_switch.value else sample_screen()
        page.update()

    xray_switch.on_change = toggle

    legend = ft.Row(
        spacing=12,
        controls=[
            ft.Row(spacing=4, controls=[ft.Container(width=14, height=14, border=ft.Border.all(2, color)), ft.Text(kind.__name__, size=12)])
            for kind, color in XRAY_COLORS.items()
        ],
    )

    page.appbar = ft.AppBar(title=ft.Text("Layout X-ray"))
    page.add(
        xray_switch,
        legend,
        holder,
        ft.Text(
            "With X-ray on, find: the Column that expands between the avatar and the ⋮ button, "
            "the two Containers inside the Stack, and the three Columns sharing the stats Row.",
            size=12,
            color=ft.Colors.GREY_700,
        ),
    )


if __name__ == "__main__":
    ft.run(main)
