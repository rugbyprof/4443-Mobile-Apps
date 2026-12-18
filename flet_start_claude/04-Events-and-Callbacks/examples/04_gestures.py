"""
Example 04 - Gestures: Tap, Double Tap, Long Press, Drag, Hover
===============================================================
Buttons give you on_click (and on_long_press). For anything else, wrap a
control in a GestureDetector and pick the gestures you want:

    ft.GestureDetector(
        content=some_control,
        on_tap=..., on_double_tap=..., on_long_press_start=...,
        on_secondary_tap=...,          # right-click / two-finger tap
        on_pan_update=...,             # dragging in any direction
        on_hover=..., on_enter=..., on_exit=...,   # mouse only
    )

Gesture events carry positions:
    e.local_position   where, measured from the control's top-left corner
    e.local_delta      (drag) how far it moved since the last event

Run it (try on your phone too: hover does nothing there, everything else works):
    flet run examples/04_gestures.py
"""

import flet as ft

AREA_HEIGHT = 200
BALL = 56


def main(page: ft.Page):
    page.title = "Gestures"
    page.padding = 16
    page.spacing = 12
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    page.scroll = ft.ScrollMode.AUTO
    if not page.web:
        page.window.width = 420
        page.window.height = 900

    status = ft.Text("Try the pad, the ball and the buttons.", weight=ft.FontWeight.W_500)

    def say(text: str):
        status.value = text
        page.update()

    def where(e) -> str:
        p = e.local_position
        return f"at ({p.x:.0f}, {p.y:.0f})"

    # ---- 1. A tap pad ----------------------------------------------------------
    pad_label = ft.Text("Tap, double tap, long press\nor right-click me", text_align=ft.TextAlign.CENTER, color=ft.Colors.WHITE)
    pad_box = ft.Container(
        height=110,
        border_radius=16,
        bgcolor=ft.Colors.INDIGO,
        alignment=ft.Alignment.CENTER,
        content=pad_label,
    )

    def flash(color: str, text: str):
        pad_box.bgcolor = color
        say(text)

    pad = ft.GestureDetector(
        content=pad_box,
        on_tap=lambda e: flash(ft.Colors.INDIGO, f"tap {where(e)}"),
        on_double_tap=lambda e: flash(ft.Colors.TEAL, "double tap"),
        on_long_press_start=lambda e: flash(ft.Colors.DEEP_ORANGE, f"long press {where(e)}"),
        on_secondary_tap=lambda e: flash(ft.Colors.PINK, "secondary tap (right-click)"),
    )

    # ---- 2. Drag the ball --------------------------------------------------------
    ball = ft.GestureDetector(
        left=20,
        top=20,
        mouse_cursor=ft.MouseCursor.MOVE,
        content=ft.Container(width=BALL, height=BALL, shape=ft.BoxShape.CIRCLE, bgcolor=ft.Colors.DEEP_ORANGE),
    )
    area = ft.Stack(
        height=AREA_HEIGHT,
        controls=[
            ft.Container(left=0, top=0, right=0, bottom=0, border_radius=16, bgcolor=ft.Colors.BLUE_GREY_50),
            ft.Text("drag the ball", left=12, bottom=8, color=ft.Colors.GREY_600, size=12),
            ball,
        ],
    )
    area_width = 360  # updated from the real width below

    def on_area_resize(e: ft.LayoutSizeChangeEvent):
        nonlocal area_width
        area_width = e.width

    area.on_size_change = on_area_resize

    def drag(e: ft.DragUpdateEvent):
        # Move by how far the finger moved, but keep the ball inside the area.
        ball.left = min(max(ball.left + e.local_delta.x, 0), area_width - BALL)
        ball.top = min(max(ball.top + e.local_delta.y, 0), AREA_HEIGHT - BALL)
        status.value = f"dragging: left={ball.left:.0f} top={ball.top:.0f}"
        page.update()

    ball.on_pan_update = drag
    ball.on_pan_end = lambda e: say("dropped")

    # ---- 3. Hover (mouse only) ----------------------------------------------------
    def hovered(e):
        # Container.on_hover: e.data is True when the mouse enters, False when it leaves
        e.control.bgcolor = ft.Colors.AMBER_300 if e.data else ft.Colors.AMBER_100
        e.control.content.value = "Hello, mouse!" if e.data else "Hover over me (mouse only)"
        page.update()

    hover_box = ft.Container(
        height=56,
        border_radius=12,
        bgcolor=ft.Colors.AMBER_100,
        alignment=ft.Alignment.CENTER,
        content=ft.Text("Hover over me (mouse only)", color=ft.Colors.BLACK),
        on_hover=hovered,
    )

    # ---- 4. Long press on a button: "hold to confirm" --------------------------------
    items_left = 3
    items_text = ft.Text(f"{items_left} items")

    def delete_tapped(e):
        say("Hold the button to delete (a tap is too easy to do by accident).")

    def delete_held(e):
        nonlocal items_left
        items_left = max(items_left - 1, 0)
        items_text.value = f"{items_left} items"
        say("Deleted one item.")

    delete_button = ft.OutlinedButton(
        "Hold to delete",
        icon=ft.Icons.DELETE_OUTLINE,
        on_click=delete_tapped,
        on_long_press=delete_held,
    )

    page.appbar = ft.AppBar(title=ft.Text("Gestures"))
    page.add(
        ft.Container(
            padding=12,
            border_radius=12,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            content=status,
        ),
        ft.Text("1. Tap pad", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        pad,
        ft.Text("2. Drag", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        area,
        ft.Text("3. Hover", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        hover_box,
        ft.Text("4. Long press a button", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.Row([delete_button, items_text]),
    )


if __name__ == "__main__":
    ft.run(main)
