"""
Example 02 - Container and the Box Model
========================================
A Container wraps ONE control (its content) and decorates it. From the
outside in:

    margin   - empty space OUTSIDE the border (pushes neighbours away)
    border   - a line around the box
    padding  - space INSIDE the border, between border and content
    content  - the control being wrapped

Plus: width/height, bgcolor, border_radius, alignment (where the content sits
inside), gradient, shadow, shape, image and on_click.

Drag the sliders and watch each layer change. The grey area is the parent,
so you can see the margin.

Run it:
    flet run examples/02_container_box_model.py
"""

import flet as ft


def labelled_slider(text: str, value: int, maximum: int, on_change) -> tuple[ft.Text, ft.Slider]:
    """A caption and a slider. Returned separately so main() can lay them out."""
    return (
        ft.Text(text, width=110),
        ft.Slider(min=0, max=maximum, divisions=maximum // 2, value=value, label="{value}", expand=True, on_change=on_change),
    )


def gallery_item(caption: str, container: ft.Container) -> ft.Column:
    return ft.Column(
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=4,
        controls=[container, ft.Text(caption, size=12, color=ft.Colors.GREY_700)],
    )


def main(page: ft.Page):
    page.title = "Box Model"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    if not page.web:
        page.window.width = 420
        page.window.height = 900

    # ---- The box being inspected --------------------------------------------
    box = ft.Container(
        bgcolor=ft.Colors.AMBER_100,  # the padding area shows this colour
        content=ft.Container(
            bgcolor=ft.Colors.AMBER_400,  # the content area
            padding=8,
            content=ft.Text("content", color=ft.Colors.BLACK, weight=ft.FontWeight.BOLD),
        ),
    )
    parent = ft.Container(bgcolor=ft.Colors.BLUE_GREY_100, content=box)  # shows the margin
    code = ft.Text(font_family="monospace", size=13, selectable=True)

    def refresh(e=None):
        m, p, b, r = (int(s.value) for s in (margin_s, padding_s, border_s, radius_s))
        box.margin = m
        box.padding = p
        box.border = ft.Border.all(b, ft.Colors.DEEP_ORANGE) if b else None
        box.border_radius = r
        code.value = (
            "ft.Container(\n"
            f"    margin={m},\n"
            f"    border=ft.Border.all({b}, ft.Colors.DEEP_ORANGE),\n"
            f"    padding={p},\n"
            f"    border_radius={r},\n"
            '    content=ft.Text("content"),\n'
            ")"
        )
        page.update()

    margin_label, margin_s = labelled_slider("margin", 16, 40, refresh)
    border_label, border_s = labelled_slider("border width", 4, 12, refresh)
    padding_label, padding_s = labelled_slider("padding", 24, 40, refresh)
    radius_label, radius_s = labelled_slider("border_radius", 8, 40, refresh)

    # ---- Decoration gallery -------------------------------------------------
    clicks = ft.Text("0", color=ft.Colors.WHITE, size=20, weight=ft.FontWeight.BOLD)

    def clicked(e):
        clicks.value = str(int(clicks.value) + 1)
        page.update()

    size = 100
    gallery = ft.Row(
        wrap=True,
        spacing=16,
        run_spacing=16,
        alignment=ft.MainAxisAlignment.CENTER,
        controls=[
            gallery_item(
                "alignment",
                ft.Container(
                    width=size, height=size, bgcolor=ft.Colors.INDIGO_100, border_radius=12,
                    alignment=ft.Alignment.BOTTOM_RIGHT,  # content goes to a corner
                    padding=8,
                    content=ft.Icon(ft.Icons.STAR, color=ft.Colors.INDIGO),
                ),
            ),
            gallery_item(
                "gradient",
                ft.Container(
                    width=size, height=size, border_radius=12,
                    gradient=ft.LinearGradient(
                        begin=ft.Alignment.TOP_LEFT,
                        end=ft.Alignment.BOTTOM_RIGHT,
                        colors=[ft.Colors.PINK_300, ft.Colors.DEEP_PURPLE_400],
                    ),
                ),
            ),
            gallery_item(
                "shadow",
                ft.Container(
                    width=size, height=size, border_radius=12, bgcolor=ft.Colors.WHITE,
                    shadow=ft.BoxShadow(blur_radius=12, spread_radius=1, color=ft.Colors.BLACK_26, offset=ft.Offset(0, 4)),
                ),
            ),
            gallery_item(
                "shape=CIRCLE",
                ft.Container(
                    width=size, height=size, shape=ft.BoxShape.CIRCLE, bgcolor=ft.Colors.TEAL_300,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text("AL", size=28, color=ft.Colors.WHITE),
                ),
            ),
            gallery_item(
                "image",
                ft.Container(
                    width=size, height=size, border_radius=12,
                    image=ft.DecorationImage(src="cover.png", fit=ft.BoxFit.COVER),
                ),
            ),
            gallery_item(
                "on_click + ink",
                ft.Container(
                    width=size, height=size, border_radius=12, bgcolor=ft.Colors.DEEP_ORANGE,
                    ink=True,  # ripple effect when tapped
                    on_click=clicked,
                    alignment=ft.Alignment.CENTER,
                    content=clicks,
                ),
            ),
        ],
    )

    # ---- Assemble -----------------------------------------------------------
    page.appbar = ft.AppBar(title=ft.Text("Container and the Box Model"))
    page.add(
        ft.Text("Grey = parent   Orange line = border   Light amber = padding", size=12, color=ft.Colors.GREY_700),
        parent,
        code,
        ft.Row([margin_label, margin_s]),
        ft.Row([border_label, border_s]),
        ft.Row([padding_label, padding_s]),
        ft.Row([radius_label, radius_s]),
        ft.Divider(),
        ft.Text("Decorations", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        gallery,
    )
    refresh()


if __name__ == "__main__":
    ft.run(main)
