"""
Example 05 - Stack: Layering Controls on Top of Each Other
==========================================================
Row and Column put children NEXT to each other. Stack puts them ON TOP of
each other: the first child is at the back, the last is at the front.

A child of a Stack can be

    * non-positioned - placed by the Stack's alignment (default: top left)
    * positioned     - has left / top / right / bottom set, measured from
                       the Stack's edges

Typical uses: text over an image, a button in a corner, an avatar that
overlaps a cover photo, a row of overlapping avatars.

Run it:
    flet run examples/05_stack.py
"""

import flet as ft

FRIENDS = [("A", ft.Colors.INDIGO), ("G", ft.Colors.TEAL), ("L", ft.Colors.DEEP_ORANGE), ("M", ft.Colors.PINK), ("K", ft.Colors.GREEN)]


def heading(text: str) -> ft.Text:
    return ft.Text(text, theme_style=ft.TextThemeStyle.TITLE_MEDIUM)


def note(text: str) -> ft.Text:
    return ft.Text(text, size=12, color=ft.Colors.GREY_700)


def square(size: int, color: str) -> ft.Container:
    return ft.Container(width=size, height=size, bgcolor=color, border_radius=12)


def hero_card() -> ft.Stack:
    """An image with a dark gradient at the bottom, a title on it, and a button in the corner."""
    return ft.Stack(
        height=200,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        controls=[
            # 1. back: the photo, stretched to all four edges
            ft.Container(
                left=0, top=0, right=0, bottom=0,
                border_radius=16,
                image=ft.DecorationImage(src="cover.png", fit=ft.BoxFit.COVER),
            ),
            # 2. a "scrim": transparent at the top, dark at the bottom, so white text is readable
            ft.Container(
                left=0, right=0, bottom=0, height=110,
                border_radius=ft.BorderRadius.only(bottom_left=16, bottom_right=16),
                gradient=ft.LinearGradient(
                    begin=ft.Alignment.TOP_CENTER,
                    end=ft.Alignment.BOTTOM_CENTER,
                    colors=[ft.Colors.TRANSPARENT, ft.Colors.BLACK_87],
                ),
            ),
            # 3. text pinned to the bottom-left corner
            ft.Column(
                left=16, bottom=12,
                spacing=0,
                controls=[
                    ft.Text("Campus at Dawn", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Text("Photo of the week", color=ft.Colors.WHITE_70),
                ],
            ),
            # 4. front: a button pinned to the top-right corner
            ft.Container(
                top=8, right=8,
                bgcolor=ft.Colors.BLACK_38,
                shape=ft.BoxShape.CIRCLE,
                content=ft.IconButton(ft.Icons.FAVORITE_BORDER, icon_color=ft.Colors.WHITE),
            ),
        ],
    )


def avatar_group() -> ft.Stack:
    """Overlapping avatars: each one is positioned 28 px further right than the last."""
    radius = 22
    step = 28
    return ft.Stack(
        width=step * (len(FRIENDS) - 1) + radius * 2,  # positioned children don't size the Stack,
        height=radius * 2,                             # so give it a size
        controls=[
            ft.Container(
                left=i * step,
                border=ft.Border.all(3, ft.Colors.WHITE),  # a ring that separates neighbours
                shape=ft.BoxShape.CIRCLE,
                content=ft.CircleAvatar(content=ft.Text(letter), bgcolor=color, color=ft.Colors.WHITE, radius=radius - 3),
            )
            for i, (letter, color) in enumerate(FRIENDS)
        ],
    )


def main(page: ft.Page):
    page.title = "Stack"
    page.padding = 16
    page.spacing = 12
    page.scroll = ft.ScrollMode.AUTO
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    if not page.web:
        page.window.width = 420
        page.window.height = 900

    # ---- 1. Non-positioned children follow the Stack's alignment -------------
    layered = ft.Stack(
        width=160,
        height=160,
        alignment=ft.Alignment.CENTER,
        controls=[square(160, ft.Colors.INDIGO_200), square(110, ft.Colors.INDIGO_400), square(60, ft.Colors.INDIGO_700)],
    )
    alignment_picker = ft.Dropdown(
        label="Stack alignment",
        value="CENTER",
        options=[ft.DropdownOption(a) for a in ("TOP_LEFT", "TOP_RIGHT", "CENTER", "BOTTOM_LEFT", "BOTTOM_RIGHT")],
        expand=True,
    )

    def change_alignment(e):
        layered.alignment = getattr(ft.Alignment, alignment_picker.value)
        page.update()

    alignment_picker.on_select = change_alignment

    # ---- 2. A positioned child moved by sliders --------------------------------
    dot = ft.Container(width=40, height=40, left=20, top=20, bgcolor=ft.Colors.DEEP_ORANGE, shape=ft.BoxShape.CIRCLE)
    position = ft.Text(font_family="monospace", size=13)
    playground = ft.Stack(
        height=150,
        controls=[
            ft.Container(left=0, top=0, right=0, bottom=0, bgcolor=ft.Colors.BLUE_GREY_50, border_radius=12),
            dot,
        ],
    )
    left_slider = ft.Slider(min=0, max=300, value=20, expand=True)
    top_slider = ft.Slider(min=0, max=110, value=20, expand=True)

    def move_dot(e):
        dot.left = int(left_slider.value)
        dot.top = int(top_slider.value)
        position.value = f"ft.Container(left={dot.left}, top={dot.top}, ...)"
        page.update()

    left_slider.on_change = move_dot
    top_slider.on_change = move_dot
    move_dot(None)

    # ---- Assemble -------------------------------------------------------------
    page.appbar = ft.AppBar(title=ft.Text("Stack"))
    page.add(
        heading("1. Layers and alignment"),
        note("First child at the back, last at the front. Children without a position follow the Stack's alignment."),
        ft.Row([layered, alignment_picker], vertical_alignment=ft.CrossAxisAlignment.START),
        ft.Divider(),
        heading("2. Positioned children"),
        note("left and top are distances from the Stack's left and top edges."),
        playground,
        position,
        ft.Row([ft.Text("left", width=40), left_slider]),
        ft.Row([ft.Text("top", width=40), top_slider]),
        ft.Divider(),
        heading("3. Text and a button over an image"),
        note("Photo (left/top/right/bottom = 0), dark gradient, text at bottom-left, button at top-right."),
        hero_card(),
        ft.Divider(),
        heading("4. Overlapping avatars"),
        ft.Row([avatar_group(), ft.Text("Ada and 4 friends are going")]),
    )


if __name__ == "__main__":
    ft.run(main)
