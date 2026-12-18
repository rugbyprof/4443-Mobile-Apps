"""
Example 06 - A Device Layer: the Real Phone or a Simulator
==========================================================
WhereAmI, the screen at the bottom, does everything a location screen
should do: check access without prompting, explain and ask, handle "no",
"never" and "location off", get a fix, follow the user, and turn every
failure into a sentence. It never imports flet_geolocator. It's handed
`location`, and calls four methods on it:

    await location.access()     -> Access.ALLOWED / ASK / BLOCKED / OFF   (never prompts)
    await location.request()    -> Access ...                             (shows the prompt)
    await location.fix()        -> Fix(lat, lon, accuracy, at)  or raises LocationError
    location.watch(callback)    / location.watch(None)

The switch at the top is the COMPOSITION ROOT (Module 15): it hands the
screen either DeviceLocation (flet-geolocator: the real thing) or
SimulatedLocation (device.py: a pretend phone you control). The screen
is keyed by the choice, so switching gives you a fresh screen.

Try, with the simulator:
  * Press Continue with each "When asked" answer. "Don't allow" leaves
    you at ASK (Android lets you ask again); "Don't allow, ever" gives
    BLOCKED, and the screen stops asking and points to Settings.
  * Switch location services off: a different message, a different fix.
  * Make the next fix time out: the error appears as a sentence, and the
    old fix stays on screen, marked as old.
  * Turn on Follow me and walk with the arrows. Change the accuracy.

Then switch to "This device" and compare: same screen, real answers.

Also notice: when you come back to the app (from the Settings app, or
another tab), WhereAmI checks access again (on_app_lifecycle_state_change
with RESUME). Users really do go to Settings and come back.

Run it:
    flet run examples/06_device_layer.py
    flet run --android examples/06_device_layer.py
"""

import flet as ft

from device import (Access, DeviceLocation, Fix, LocationError, SimulatedLocation, accuracy_words,
                    format_accuracy, format_coords, support)
from device_ui import ACCESS_LABELS, SimulatorPanel, access_card, use_simulator


@ft.component
def WhereAmI(location, can_open_settings: bool):
    page = ft.context.page
    use_simulator(location)                               # redraw when simulator knobs change (no-op otherwise)
    access, set_access = ft.use_state(None)
    busy, set_busy = ft.use_state(False)
    fix, set_fix = ft.use_state(None)                     # the latest Fix
    stale, set_stale = ft.use_state(False)                # True when the last attempt failed
    error, set_error = ft.use_state("")
    following, set_following = ft.use_state(False)
    trail, set_trail = ft.use_state(0)                    # how many fixes arrived while following

    async def check():
        set_access(await location.access())

    ft.use_effect(check, [])

    # Re-check when the user comes back to the app (e.g. from the Settings app)
    def listen_for_return():
        async def changed(e: ft.AppLifecycleStateChangeEvent):
            if e.state == ft.AppLifecycleState.RESUME:
                await check()

        page.on_app_lifecycle_state_change = changed
        return lambda: setattr(page, "on_app_lifecycle_state_change", None)

    ft.use_effect(listen_for_return, [])

    # The simulator's access can change behind our back (its panel): follow it
    async def follow_simulator():
        if location.simulated:
            await check()

    ft.use_effect(follow_simulator, [getattr(location, "access_now", None), getattr(location, "service_on", None)])

    async def locate(e=None):
        set_busy(True)
        set_error("")
        try:
            if await location.access() is not Access.ALLOWED:
                set_access(await location.request())      # only prompts if it still may
            set_fix(await location.fix())
            set_stale(False)
        except LocationError as ex:
            if not isinstance(ex.reason, Access):          # the access card already explains those
                set_error(ex.message)
            set_stale(True)
        finally:
            set_access(await location.access())
            set_busy(False)

    def got(f: Fix):
        set_fix(f)
        set_stale(False)
        set_trail(lambda n: n + 1)

    def follow(on: bool):
        location.watch(got if on else None)
        set_following(on)
        set_trail(0)

    def stop_following_on_exit():
        return lambda: location.watch(None)               # leaving the screen stops the stream

    ft.use_effect(stop_following_on_exit, [])

    async def settings(e):
        if not await location.open_settings():
            set_error("Couldn't open Settings here: change it in the browser's site settings.")

    fix_view = ft.Text("No location yet.", color=ft.Colors.ON_SURFACE_VARIANT)
    if fix:
        fix_view = ft.Column(tight=True, spacing=2, controls=[
            ft.Text(format_coords(fix.lat, fix.lon), size=20, weight=ft.FontWeight.BOLD,
                    color=ft.Colors.ON_SURFACE_VARIANT if stale else None),
            ft.Text(f"{format_accuracy(fix.accuracy)} · {accuracy_words(fix.accuracy)}"
                    + (" · simulated" if fix.simulated else "")),
            ft.Text("This is the LAST location we had: the newest attempt failed.", color=ft.Colors.ERROR,
                    visible=stale, size=12),
        ])

    return ft.Column(spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
        ft.Row([ft.Text("access() says:"),
                ft.Text("..." if access is None else ACCESS_LABELS[access], weight=ft.FontWeight.BOLD)]),
        access_card(access, busy, on_ask=locate, on_settings=settings, can_open_settings=can_open_settings),
        ft.Card(content=ft.Container(padding=16, content=ft.Column(tight=True, spacing=10, controls=[
            ft.Text("Where am I?", weight=ft.FontWeight.BOLD, size=16),
            fix_view,
            ft.Text(error, color=ft.Colors.ERROR, visible=bool(error)),
            ft.Row(wrap=True, controls=[
                ft.FilledButton(ft.ProgressRing(width=16, height=16, stroke_width=2) if busy else "Get my location",
                                icon=None if busy else ft.Icons.MY_LOCATION, on_click=locate,
                                disabled=busy or access in (Access.BLOCKED, Access.OFF)),
                ft.Switch(label="Follow me", value=following, disabled=access is not Access.ALLOWED,
                          on_change=lambda e: follow(e.control.value)),
            ]),
            ft.Text(f"{trail} updates while following", size=12, color=ft.Colors.ON_SURFACE_VARIANT,
                    visible=following),
        ]))),
    ])


@ft.component
def App():
    page = ft.context.page
    s = support(page)
    mode, set_mode = ft.use_state("device" if s.mobile else "simulator")
    # Both are created once. Only the chosen one is handed to the screen.
    real = ft.use_ref(lambda: DeviceLocation()).current
    sim = ft.use_ref(lambda: SimulatedLocation()).current
    location = real if mode == "device" else sim

    return ft.View(
        route="/",
        appbar=ft.AppBar(title=ft.Text("Device layer"), center_title=False),
        scroll=ft.ScrollMode.AUTO, padding=12,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.SegmentedButton(
                selected=[mode], show_selected_icon=False,
                segments=[ft.Segment(value="device", label=ft.Text("This device"), icon=ft.Icon(ft.Icons.PHONE_ANDROID)),
                          ft.Segment(value="simulator", label=ft.Text("Simulator"), icon=ft.Icon(ft.Icons.SCIENCE_OUTLINED))],
                on_change=lambda e: set_mode(e.control.selected[0]),
            ),
            ft.Text(f"location = {type(location).__name__}(...)", font_family="monospace", size=12,
                    color=ft.Colors.ON_SURFACE_VARIANT),
            WhereAmI(location, can_open_settings=not page.web, key=mode),
            SimulatorPanel(sim) if mode == "simulator" else ft.Container(),
        ],
    )


def main(page: ft.Page):
    page.title = "Device layer"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BROWN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
