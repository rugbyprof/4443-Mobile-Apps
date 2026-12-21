"""
Example 01 - What Can This Device Do?
=====================================
Run this file in three places and compare the screens:

    flet run examples/01_what_can_it_do.py              a desktop window
    flet run --web examples/01_what_can_it_do.py        a browser tab
    flet run --android examples/01_what_can_it_do.py    your phone, in the Flet app (scan the QR code)
    flet run --ios examples/01_what_can_it_do.py        (iPhone: same idea)

The table comes from support(page) in device.py. It follows the checks
Flet itself makes: a camera exists on a phone or in a browser, a compass
only on a phone, and so on.

Things to notice:
  * WHERE THE CODE RUNS. Your Python code is running on your COMPUTER in
    all three cases. The window, the tab or the Flet app is the client:
    it draws the controls and it owns the hardware. When you ask for the
    battery level, the question travels to the client and the answer
    comes back. That's why every device call is `await`ed.
  * Battery and network status work almost everywhere, even on a laptop.
    Unplug your charger, or switch Wi-Fi off and on: the cards update by
    themselves (on_state_change, on_change).
  * "Try it anyway" creates an Accelerometer without checking first. On
    a desktop Flet refuses with FletUnsupportedPlatformException. Some
    controls (the camera) are worse: once one is on the page, EVERY later
    update fails. So check support first, and create only what exists.

Run it:
    flet run examples/01_what_can_it_do.py
"""

import flet as ft

from device import support
from device_ui import yes_no

FEATURES = [
    # (field on Support, name, what it's for, where it works)
    ("location", "Location", "Where am I? (flet-geolocator)", "everywhere"),
    ("camera", "Camera", "Preview and take photos (flet-camera)", "phone, browser"),
    ("motion", "Motion sensors", "Accelerometer, gyroscope, shake", "phone, browser on a phone"),
    ("compass", "Compass", "Magnetometer", "phone only"),
    ("barometer", "Barometer", "Air pressure (floors, weather)", "phone only, if it has one"),
    ("permissions", "Permission handler", "Ask for any permission (flet-permission-handler)", "phone, browser, Windows"),
    ("notifications", "Notifications", "System notifications (flet-notifications)", "everywhere"),
    ("haptics", "Haptic feedback", "Little vibrations", "phone (elsewhere: does nothing)"),
]

BATTERY_WORDS = {
    ft.BatteryState.CHARGING: "charging",
    ft.BatteryState.DISCHARGING: "on battery",
    ft.BatteryState.FULL: "full",
    ft.BatteryState.CONNECTED_NOT_CHARGING: "plugged in, not charging",
    ft.BatteryState.UNKNOWN: "unknown",
}


def battery_icon(level: int | None, state) -> ft.IconData:
    if state == ft.BatteryState.CHARGING:
        return ft.Icons.BATTERY_CHARGING_FULL
    if level is None:
        return ft.Icons.BATTERY_UNKNOWN
    return ft.Icons.BATTERY_FULL if level > 80 else ft.Icons.BATTERY_5_BAR if level > 50 else ft.Icons.BATTERY_3_BAR if level > 20 else ft.Icons.BATTERY_ALERT


@ft.component
def StatusCards():
    """Battery and network: two services that work on desktop, web and phone."""
    battery = ft.use_ref(lambda: ft.Battery()).current           # created once, kept between renders
    network = ft.use_ref(lambda: ft.Connectivity()).current
    info, set_info = ft.use_state({"level": None, "state": None, "saver": None, "links": None, "error": ""})

    def merge(**changes):
        set_info(lambda old: {**old, **changes})

    async def load():
        try:
            merge(level=await battery.get_battery_level(), state=await battery.get_battery_state(),
                  links=await network.get_connectivity())
        except Exception as ex:                                  # e.g. a browser without the Battery API
            merge(error=f"{type(ex).__name__}: {ex}")
        try:
            merge(saver=await battery.is_in_battery_save_mode())
        except Exception:                                        # not every platform can tell (web can't)
            merge(saver="n/a")

    async def battery_changed(e: ft.BatteryStateChangeEvent):
        merge(state=e.state, level=await battery.get_battery_level())

    def links_changed(e: ft.ConnectivityChangeEvent):
        merge(links=e.connectivity)

    def subscribe():
        battery.on_state_change = battery_changed                # the handlers can change after creation
        network.on_change = links_changed
        battery.update()
        network.update()

    ft.use_effect(load, [])
    ft.use_effect(subscribe, [])

    links = info["links"]
    links_text = ("checking..." if links is None else
                  "offline" if links == [ft.ConnectivityType.NONE] else
                  ", ".join(link.value for link in links))
    level = info["level"]
    return ft.Row(spacing=12, vertical_alignment=ft.CrossAxisAlignment.START, controls=[
        ft.Card(expand=True, content=ft.Container(padding=12, content=ft.Column(tight=True, controls=[
            ft.Icon(battery_icon(level, info["state"]), color=ft.Colors.PRIMARY),
            ft.Text("Battery", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text("..." if level is None else f"{level}%", size=22, weight=ft.FontWeight.BOLD),
            ft.Text(BATTERY_WORDS.get(info["state"], "..."), color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text({True: "Battery saver: on", False: "Battery saver: off", "n/a": "Battery saver: can't tell here",
                     None: ""}[info["saver"]], size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ]))),
        ft.Card(expand=True, content=ft.Container(padding=12, content=ft.Column(tight=True, controls=[
            ft.Icon(ft.Icons.WIFI if links and ft.ConnectivityType.WIFI in links else
                    ft.Icons.SIGNAL_CELLULAR_ALT if links and ft.ConnectivityType.MOBILE in links else
                    ft.Icons.WIFI_OFF, color=ft.Colors.PRIMARY),
            ft.Text("Network", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(links_text, size=22, weight=ft.FontWeight.BOLD),
            ft.Text("updates by itself", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(info["error"], size=12, color=ft.Colors.ERROR, visible=bool(info["error"])),
        ]))),
    ])


@ft.component
def App():
    page = ft.context.page
    s = support(page)
    attempt, set_attempt = ft.use_state("")

    def try_anyway(e):
        try:
            ft.Accelerometer()                     # registers itself with the page right away
            set_attempt("Created an Accelerometer: it works here.")
        except ft.FletUnsupportedPlatformException as ex:
            set_attempt(f"FletUnsupportedPlatformException: {ex}")

    rows = [
        ft.ListTile(
            leading=yes_no(getattr(s, field)),
            title=ft.Text(name),
            subtitle=ft.Text(f"{purpose} · {where}"),
            dense=True,
        )
        for field, name, purpose, where in FEATURES
    ]

    return ft.View(
        route="/",
        appbar=ft.AppBar(title=ft.Text("What can this device do?"), center_title=False),
        scroll=ft.ScrollMode.AUTO,
        padding=16,
        controls=[
            ft.Container(
                padding=16, border_radius=12, bgcolor=ft.Colors.PRIMARY_CONTAINER,
                content=ft.Column(tight=True, spacing=4, controls=[
                    ft.Text("Running in", color=ft.Colors.ON_PRIMARY_CONTAINER),
                    ft.Text(s.where, size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_PRIMARY_CONTAINER),
                    ft.Text(f"page.platform = {page.platform}   page.web = {page.web}",
                            size=12, color=ft.Colors.ON_PRIMARY_CONTAINER, font_family="monospace"),
                ]),
            ),
            StatusCards(),
            ft.Text("Device features in this client", weight=ft.FontWeight.BOLD),
            ft.Card(content=ft.Column(spacing=0, controls=rows)),
            ft.Text("Try it anyway", weight=ft.FontWeight.BOLD),
            ft.Text("Create an Accelerometer without asking support() first:", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.OutlinedButton("Create ft.Accelerometer()", icon=ft.Icons.SCREEN_ROTATION, on_click=try_anyway),
            ft.Text(attempt, color=ft.Colors.ERROR if "Exception" in attempt else ft.Colors.PRIMARY, selectable=True),
        ],
    )


def main(page: ft.Page):
    page.title = "What can it do?"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BROWN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
