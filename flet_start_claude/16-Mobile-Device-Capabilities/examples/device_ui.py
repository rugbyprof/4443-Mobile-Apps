"""
device_ui.py - Small pieces of UI shared by this module's examples
==================================================================
    SimulatorPanel(sim)        knobs for a SimulatedLocation: permission, answer, accuracy, walking
    access_card(access, ...)   the right message and button for each Access value
    yes_no(ok)                 a green tick or a grey cross
"""

import flet as ft

from device import Access, SimulatedLocation, format_accuracy

ACCESS_LABELS = {
    Access.ASK: "Not asked",
    Access.ALLOWED: "Allowed",
    Access.BLOCKED: "Blocked",
    Access.OFF: "Location off",
}


def yes_no(ok: bool) -> ft.Icon:
    return ft.Icon(ft.Icons.CHECK_CIRCLE if ok else ft.Icons.CANCEL,
                   color=ft.Colors.PRIMARY if ok else ft.Colors.OUTLINE, size=20)


def use_simulator(sim) -> int:
    """Re-render the calling component whenever the simulator's knobs change.
    Returns a number that changes each time (handy as a dependency)."""
    version, set_version = ft.use_state(0)

    def subscribe():
        if isinstance(sim, SimulatedLocation):
            return sim.on_change(lambda: set_version(lambda v: v + 1))
        return None

    ft.use_effect(subscribe, [sim])
    return version


@ft.component
def SimulatorPanel(sim: SimulatedLocation, step_m: int = 10):
    """Everything a real phone won't let you change from a laptop."""
    use_simulator(sim)

    def chips(options, current, on_pick):
        return ft.Row(wrap=True, spacing=6, run_spacing=6, controls=[
            ft.Chip(label=ft.Text(label), selected=current == value, show_checkmark=False,
                    on_select=lambda e, v=value: on_pick(v))
            for value, label in options
        ])

    def walk(north=0, east=0):
        return lambda e: sim.move(north_m=north, east_m=east)

    arrow = lambda icon, tip, handler: ft.IconButton(icon, tooltip=tip, on_click=handler)

    return ft.Container(
        padding=12, border_radius=12,
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
        content=ft.Column(spacing=8, tight=True, controls=[
            ft.Row([ft.Icon(ft.Icons.SCIENCE_OUTLINED, color=ft.Colors.TERTIARY),
                    ft.Text("Simulator", weight=ft.FontWeight.BOLD),
                    ft.Text("(a pretend phone)", color=ft.Colors.ON_SURFACE_VARIANT)]),
            ft.Text("Permission right now", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            chips([(a, ACCESS_LABELS[a]) for a in (Access.ASK, Access.ALLOWED, Access.BLOCKED)],
                  sim.access_now if sim.service_on else None,
                  lambda a: sim.set(access_now=a, service_on=True)),
            ft.Row(spacing=4, controls=[
                ft.Switch(value=sim.service_on, label="Location services on",
                          on_change=lambda e: sim.set(service_on=e.control.value)),
            ]),
            ft.Text("When asked, the user taps", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            chips([("allow", "Allow"), ("deny", "Don't allow"), ("block", "Don't allow, ever")],
                  sim.answer, lambda a: sim.set(answer=a)),
            ft.Text(f"Accuracy  {format_accuracy(sim.accuracy)}", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            chips([(5, "Outdoors"), (40, "Indoors"), (400, "Wi-Fi only")], sim.accuracy,
                  lambda a: sim.set(accuracy=a)),
            ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                ft.Text(f"Walk {step_m} m", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Row(spacing=0, controls=[
                    arrow(ft.Icons.ARROW_UPWARD, "North", walk(north=step_m)),
                    arrow(ft.Icons.ARROW_DOWNWARD, "South", walk(north=-step_m)),
                    arrow(ft.Icons.ARROW_BACK, "West", walk(east=-step_m)),
                    arrow(ft.Icons.ARROW_FORWARD, "East", walk(east=step_m)),
                ]),
            ]),
            ft.TextButton("Make the next fix time out", icon=ft.Icons.TIMER_OFF_OUTLINED,
                          disabled=sim.fail_next is not None,
                          on_click=lambda e: sim.set(fail_next="timeout")),
        ]),
    )


def access_card(access: Access | None, busy: bool, on_ask, on_settings, can_open_settings: bool,
                why: str = "to stamp your notes with where you were") -> ft.Control:
    """One card per Access value: say what's wrong and offer the ONE thing that helps."""
    if access is None:
        return ft.Row([ft.ProgressRing(width=18, height=18, stroke_width=2), ft.Text("Checking location access...")])
    if access is Access.ALLOWED:
        return ft.Row([ft.Icon(ft.Icons.LOCATION_ON, color=ft.Colors.PRIMARY), ft.Text("Location allowed")])
    if access is Access.ASK:
        icon, title, body = ft.Icons.LOCATION_SEARCHING, "Use your location?", f"This app uses your location {why}. You'll be asked once."
        button = ft.FilledButton(ft.ProgressRing(width=16, height=16, stroke_width=2) if busy else "Continue",
                                 icon=None if busy else ft.Icons.LOCATION_ON, on_click=on_ask, disabled=busy)
    elif access is Access.BLOCKED:
        icon, title = ft.Icons.LOCATION_DISABLED, "Location is blocked"
        body = ("You chose not to share your location. Only the Settings app can change that now."
                if can_open_settings else
                "You chose not to share your location. Allow it in the browser's site settings (the icon left of the address).")
        button = ft.OutlinedButton("Open Settings", icon=ft.Icons.SETTINGS, on_click=on_settings,
                                   visible=can_open_settings)
    else:
        icon, title, body = ft.Icons.LOCATION_OFF, "Location is switched off", "Turn on location services for the whole device, then try again."
        button = ft.OutlinedButton("Try again", icon=ft.Icons.REFRESH, on_click=on_ask)
    return ft.Container(
        padding=16, border_radius=12, bgcolor=ft.Colors.SECONDARY_CONTAINER,
        content=ft.Column(tight=True, spacing=8, controls=[
            ft.Row([ft.Icon(icon, color=ft.Colors.ON_SECONDARY_CONTAINER),
                    ft.Text(title, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SECONDARY_CONTAINER)]),
            ft.Text(body, color=ft.Colors.ON_SECONDARY_CONTAINER),
            button,
        ]),
    )
