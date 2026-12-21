"""
Example 01 - How Big Is the Screen?
===================================
Run it, then RESIZE THE WINDOW (drag its edge; in a browser, open the
developer tools' device toolbar). Everything on screen updates.

    LOGICAL pixels   what Flet lays out in. A phone is about 360-430 wide.
    PHYSICAL pixels  the dots on the glass: logical x pixel ratio.
                     A "1179-pixel" phone with ratio 3 is 393 logical wide.

Always design in logical pixels. Two phones with very different physical
resolutions are about the same size in your hand, and Flet gives them
about the same logical width.

The numbers come from `watch_screen(page)` in screen.py: an observable
Screen that main() keeps up to date from page.on_resize and
page.on_media_change. The App component reads it, so it re-renders on
every resize.

Also shown:
  * ORIENTATION: portrait (taller than wide) or landscape.
  * SAFE AREA: space a notch or gesture bar takes (0 on a desktop).
  * SIZE CLASS: which named width range you're in. Later examples change
    the layout by size class, never by device name: a tablet in split
    screen is "compact" too.

Run it:
    flet run examples/01_screen_size.py
"""

import flet as ft
from screen import SIZE_CLASSES, Screen, size_class, watch_screen

# Sizes worth trying (logical pixels). Resize to each and watch the class.
COMMON = [
    ("Small phone", 360, 640),
    ("Phone", 393, 852),
    ("Phone, sideways", 852, 393),
    ("Tablet", 820, 1180),
    ("Tablet, sideways", 1180, 820),
    ("Laptop window", 1280, 800),
]


@ft.component
def Ruler(width: float):
    """The size classes as a bar, with the current one highlighted."""
    current = size_class(width)
    bounds = [lowest for lowest, _ in SIZE_CLASSES] + [1600]
    segments = []
    for (lowest, name), upper in zip(SIZE_CLASSES, bounds[1:]):
        on = name == current
        segments.append(
            ft.Container(
                expand=upper - lowest,  # proportional to the range's width
                height=44,
                bgcolor=ft.Colors.PRIMARY if on else ft.Colors.SURFACE_CONTAINER_HIGHEST,
                alignment=ft.Alignment.CENTER,
                content=ft.Text(
                    name,
                    size=12,
                    weight=ft.FontWeight.BOLD if on else None,
                    color=ft.Colors.ON_PRIMARY if on else ft.Colors.ON_SURFACE_VARIANT,
                ),
            )
        )
    return ft.Column(
        spacing=2,
        controls=[
            ft.Container(border_radius=8, clip_behavior=ft.ClipBehavior.ANTI_ALIAS, content=ft.Row(segments, spacing=2)),
            ft.Row(
                spacing=0,
                controls=[ft.Text(str(lowest), size=11, color=ft.Colors.ON_SURFACE_VARIANT, expand=upper - lowest) for lowest, upper in zip(bounds, bounds[1:])],
            ),
        ],
    )


def fact(label: str, value: str) -> ft.Control:
    return ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[ft.Text(label, color=ft.Colors.ON_SURFACE_VARIANT), ft.Text(value, weight=ft.FontWeight.BOLD)],
    )


@ft.component
def App(screen: Screen):
    w, h = screen.width, screen.height
    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=12,
        controls=[
            ft.Text("Resize the window", theme_style=ft.TextThemeStyle.LABEL_LARGE, color=ft.Colors.PRIMARY),
            ft.Text(f"{w:.0f} × {h:.0f}", theme_style=ft.TextThemeStyle.DISPLAY_SMALL),
            ft.Text("logical pixels, width × height", color=ft.Colors.ON_SURFACE_VARIANT),
            Ruler(w),
            ft.Container(
                padding=16,
                border_radius=12,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                content=ft.Column(
                    spacing=8,
                    controls=[
                        fact("Size class", screen.size_class),
                        fact("Orientation", "portrait" if screen.portrait else "landscape"),
                        fact("Pixel ratio", f"{screen.pixel_ratio:g}"),
                        fact("Physical pixels", f"{w * screen.pixel_ratio:.0f} × {h * screen.pixel_ratio:.0f}"),
                        fact("Safe area top / bottom", f"{screen.safe_top:g} / {screen.safe_bottom:g}"),
                    ],
                ),
            ),
            ft.Text("Sizes to try", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
            *[
                ft.Row(
                    controls=[
                        ft.Text(name, expand=True),
                        ft.Text(f"{cw} × {ch}", color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Container(
                            width=76,
                            alignment=ft.Alignment.CENTER_RIGHT,
                            content=ft.Text(
                                size_class(cw),
                                weight=ft.FontWeight.BOLD if size_class(cw) == screen.size_class else None,
                                color=ft.Colors.PRIMARY if size_class(cw) == screen.size_class else ft.Colors.ON_SURFACE_VARIANT,
                            ),
                        ),
                    ]
                )
                for name, cw, ch in COMMON
            ],
        ],
    )


def main(page: ft.Page):
    page.title = "How big is the screen?"
    page.padding = 20
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    screen = watch_screen(page)
    page.render(App, screen)


if __name__ == "__main__":
    ft.run(main)
