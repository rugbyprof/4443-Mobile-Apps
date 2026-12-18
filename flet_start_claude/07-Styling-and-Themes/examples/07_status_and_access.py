"""
Example 07 - Status Colours and Accessibility
=============================================
Material's scheme has an `error` role, but no "success", "warning" or
"info". Apps add their own: EXTENDED colours. Since the theme doesn't
know about them, YOU must pick a light AND a dark version of each, and
choose between them yourself:

    STATUS["ok"]["dark" if is_dark else "light"]   ->  (background, text)

Which needs one more fact: is the screen ACTUALLY dark right now? With
ThemeMode.SYSTEM that's the device's choice, so main() reads
page.platform_brightness and listens to on_platform_brightness_change.
Pick "System", then change your computer's light/dark setting.

1. DON'T RELY ON COLOUR ALONE
   About 1 in 12 men (and 1 in 200 women) have some colour-vision
   deficiency, and a phone in bright sun washes colour out. The left list
   says "red = failing" with a dot; the right list says it with an icon,
   a word AND colour. Turn on GREYSCALE: can you still tell which build
   failed?

2. TAP TARGETS
   Material asks for touch targets of at least 48 x 48. Turn on "Show
   tap areas": the bare 18-pixel icons are hard to hit with a thumb;
   IconButton pads the same icon out to 48.

Contrast (how readable text is on its background) is the exercise.

Run it:
    flet run examples/07_status_and_access.py
"""

from dataclasses import dataclass

import flet as ft

# Extended colours: kind -> mode -> (background, text/icon). Hand-picked, and
# checked for contrast (README table): every text colour is at least 4.5:1.
STATUS = {
    "ok": {"light": ("#E6F4EA", "#1E6B34"), "dark": ("#16341F", "#8FD9A3")},
    "warn": {"light": ("#FFF4D6", "#7A5200"), "dark": ("#3D2E05", "#F5C451")},
    "fail": {"light": ("#FDE7E7", "#A8201A"), "dark": ("#4A1513", "#F5A3A0")},
    "info": {"light": ("#E3EEFD", "#1D4F91"), "dark": ("#13294A", "#9DC2F5")},
}
ICONS = {"ok": ft.Icons.CHECK_CIRCLE, "warn": ft.Icons.WARNING_AMBER, "fail": ft.Icons.CANCEL, "info": ft.Icons.SYNC}
WORDS = {"ok": "Passing", "warn": "Flaky", "fail": "Failing", "info": "Running"}
DOTS = {"ok": "#34A853", "warn": "#FBBC04", "fail": "#EA4335", "info": "#4285F4"}  # the colour-only version

BUILDS = [("web-app", "ok"), ("api", "fail"), ("mobile", "warn"), ("docs", "ok"), ("worker", "info")]


def grey(hex_color: str) -> str:
    """Approximately how a colour looks in greyscale (its brightness, as grey)."""
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    v = round(0.2126 * r + 0.7152 * g + 0.0722 * b)
    return f"#{v:02X}{v:02X}{v:02X}"


@ft.observable
@dataclass
class Device:
    """Facts about the device that main() keeps up to date."""
    system_dark: bool = False


# ---------------------------------------------------------------------------
@ft.component
def ColourOnlyRow(name: str, kind: str, greyscale: bool):
    dot = grey(DOTS[kind]) if greyscale else DOTS[kind]
    return ft.Container(  # same height as a StatusRow, so the two lists line up
        height=28,
        content=ft.Row([ft.Container(width=12, height=12, border_radius=6, bgcolor=dot), ft.Text(name, color=ft.Colors.ON_SURFACE)]),
    )


@ft.component
def StatusRow(name: str, kind: str, greyscale: bool, is_dark: bool):
    bg, fg = STATUS[kind]["dark" if is_dark else "light"]
    if greyscale:
        bg, fg = grey(bg), grey(fg)
    return ft.Container(
        bgcolor=bg,
        border_radius=8,
        height=28,
        padding=ft.Padding.symmetric(horizontal=8),
        content=ft.Row(
            spacing=6,
            controls=[
                ft.Icon(ICONS[kind], color=fg, size=18),
                ft.Text(name, color=fg, weight=ft.FontWeight.BOLD, expand=True),
                ft.Text(WORDS[kind], color=fg, size=12),
            ],
        ),
    )


@ft.component
def TapTargets(show: bool):
    outline = ft.Border.all(1, ft.Colors.ERROR) if show else None
    bare = [
        ft.Container(content=ft.Icon(icon, size=18), border=outline, on_click=lambda e: None)
        for icon in (ft.Icons.EDIT, ft.Icons.SHARE, ft.Icons.DELETE)
    ]
    padded = [
        ft.Container(content=ft.IconButton(icon, icon_size=18, on_click=lambda e: None), border=outline)
        for icon in (ft.Icons.EDIT, ft.Icons.SHARE, ft.Icons.DELETE)
    ]
    return ft.Column(
        spacing=4,
        controls=[
            ft.Row([ft.Text("Bare icons", width=110, color=ft.Colors.ON_SURFACE_VARIANT), ft.Row(bare, spacing=6)]),
            ft.Row([ft.Text("IconButton", width=110, color=ft.Colors.ON_SURFACE_VARIANT), ft.Row(padded, spacing=0)]),
        ],
    )


def heading(text: str) -> ft.Control:
    return ft.Text(text, theme_style=ft.TextThemeStyle.TITLE_MEDIUM, color=ft.Colors.PRIMARY)


@ft.component
def App(device: Device):
    mode, set_mode = ft.use_state("light")
    greyscale, set_greyscale = ft.use_state(False)
    show_taps, set_show_taps = ft.use_state(False)

    ft.context.page.theme_mode = ft.ThemeMode(mode)
    is_dark = mode == "dark" or (mode == "system" and device.system_dark)

    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=10,
        controls=[
            ft.Text("Status for everyone", theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            ft.SegmentedButton(
                selected=[mode],
                on_change=lambda e: set_mode(e.control.selected[0]),
                segments=[
                    ft.Segment(value="light", label=ft.Text("Light"), icon=ft.Icon(ft.Icons.LIGHT_MODE)),
                    ft.Segment(value="system", label=ft.Text("System"), icon=ft.Icon(ft.Icons.BRIGHTNESS_AUTO)),
                    ft.Segment(value="dark", label=ft.Text("Dark"), icon=ft.Icon(ft.Icons.DARK_MODE)),
                ],
            ),
            ft.Text(
                f"Showing: {'dark' if is_dark else 'light'}"
                + (f" (the device is set to {'dark' if device.system_dark else 'light'})" if mode == "system" else ""),
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            heading("1 · Don't rely on colour alone"),
            ft.Switch(label="Greyscale", value=greyscale, on_change=lambda e: set_greyscale(e.control.value)),
            ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    ft.Column(
                        width=110,
                        spacing=6,
                        controls=[ft.Text("Colour only", size=12, color=ft.Colors.ON_SURFACE_VARIANT)]
                        + [ColourOnlyRow(n, k, greyscale) for n, k in BUILDS],
                    ),
                    ft.Column(
                        expand=True,
                        spacing=6,
                        controls=[ft.Text("Icon + word + colour", size=12, color=ft.Colors.ON_SURFACE_VARIANT)]
                        + [StatusRow(n, k, greyscale, is_dark) for n, k in BUILDS],
                    ),
                ],
            ),
            heading("2 · Tap targets"),
            ft.Switch(label="Show tap areas", value=show_taps, on_change=lambda e: set_show_taps(e.control.value)),
            TapTargets(show_taps),
        ],
    )


def main(page: ft.Page):
    page.title = "Status and accessibility"
    page.padding = 20
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE_GREY)
    page.dark_theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE_GREY)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852

    device = Device(system_dark=page.platform_brightness == ft.Brightness.DARK)

    def brightness_changed(e):
        device.system_dark = page.platform_brightness == ft.Brightness.DARK  # observable: App re-renders

    page.on_platform_brightness_change = brightness_changed
    page.render(App, device)


if __name__ == "__main__":
    ft.run(main)
