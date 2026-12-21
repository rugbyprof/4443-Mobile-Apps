"""
Example 07 - Greenhouse Dashboard: Phone and Tablet (practical application)
===========================================================================
A dashboard for a greenhouse with six growing zones. Every technique in
this module, in one app:

                  compact (phone)        medium (600+)          expanded (840+)
    navigation    NavigationBar          NavigationRail         rail, extended
    Overview      tiles 2 x 2, chart,    tiles 2 x 2 or 4 x 1,  tiles 4 x 1; chart and
                  alerts underneath      chart, alerts          alerts SIDE BY SIDE
    Zones         list -> detail (back)  list | detail          list | detail

  * Size classes come from screen.py (Example 01).
  * The summary tiles are a ResponsiveRow (Example 02): it spans the full
    content width, so the screen-based breakpoints are fine there.
  * Navigation adapts (Example 03) and Zones is list/detail (Example 04).
  * TempChart MEASURES ITSELF (Example 05): 24 bars when it's wide enough,
    the last 12 hours when it isn't, wherever it's placed.
  * Reading tiles in the zone detail use Row(wrap=True) with fixed-width
    tiles: wrapping is based on the space the Row actually has, so it suits
    a pane of any width. (A ResponsiveRow there would follow the SCREEN.)
  * ALL state is above the layout switch: the Greenhouse model (observable,
    made in main) plus `tab` and `selected` in App. Water a zone, open a
    detail, then resize: nothing is lost.

Press "Next hour" (top right) to run the simulation: soil dries, the
temperature drifts, and alerts appear. Water a zone to fix "Dry soil".
The data is simulated; Module 13 connects to live data.

Run it:
    flet run examples/07_dashboard.py
"""

import random
from dataclasses import dataclass, field, replace

import flet as ft
from screen import Screen, watch_screen

# ===========================================================================
# Model
# ===========================================================================
@dataclass(frozen=True)  # frozen: change a zone by replacing it, so the list notifies
class Zone:
    id: str
    crop: str
    icon: str
    temp: float
    humidity: int
    moisture: int        # soil moisture, %
    light: int           # thousand lux
    min_moisture: int    # below this: "Dry soil"
    max_temp: float      # above this: "Too hot"
    history: tuple = ()  # the last 24 hourly temperatures, oldest first


def starting_zones(rng: random.Random) -> list:
    specs = [
        ("A", "Tomatoes", ft.Icons.LOCAL_FLORIST, 24, 62, 30, 28),
        ("B", "Herbs", ft.Icons.GRASS, 22, 55, 25, 27),
        ("C", "Seedlings", ft.Icons.SPA, 23, 70, 45, 26),
        ("D", "Peppers", ft.Icons.LOCAL_FIRE_DEPARTMENT, 26, 58, 35, 30),
        ("E", "Lettuce", ft.Icons.ECO, 19, 65, 40, 24),
        ("F", "Strawberries", ft.Icons.FAVORITE, 21, 60, 35, 27),
    ]
    zones = []
    for zid, crop, icon, base, humidity, min_m, max_t in specs:
        history = tuple(round(base + 3 * rng.uniform(-1, 1), 1) for _ in range(24))
        zones.append(Zone(zid, crop, icon, history[-1], humidity, min_m + rng.randint(5, 30), rng.randint(18, 40), min_m, max_t, history))
    return zones


@dataclass(frozen=True)
class Alert:
    zone: Zone
    kind: str   # "fail" or "warn"
    text: str


@ft.observable
@dataclass
class Greenhouse:
    zones: list = field(default_factory=list)
    hour: int = 0
    seed: int = 7

    def __post_init__(self):
        self._rng = random.Random(self.seed)
        if not self.zones:
            self.zones = starting_zones(self._rng)

    def zone(self, zone_id: str | None) -> Zone | None:
        return next((z for z in self.zones if z.id == zone_id), None)

    @property
    def alerts(self) -> list:
        found = []
        for z in self.zones:
            if z.moisture < z.min_moisture:
                found.append(Alert(z, "fail", f"Dry soil: {z.moisture}% (needs {z.min_moisture}%)"))
            if z.temp > z.max_temp:
                found.append(Alert(z, "warn", f"Too hot: {z.temp:.1f}° (max {z.max_temp:.0f}°)"))
        return found

    def water(self, zone_id: str):
        self.zones = [replace(z, moisture=80) if z.id == zone_id else z for z in self.zones]

    def next_hour(self):
        rng = self._rng
        new = []
        for z in self.zones:
            temp = round(min(36.0, max(12.0, z.temp + rng.uniform(-1.2, 1.6))), 1)
            new.append(replace(z, temp=temp, moisture=max(0, z.moisture - rng.randint(1, 4)), history=z.history[1:] + (temp,)))
        self.zones = new
        self.hour += 1


# ===========================================================================
# Small pieces
# ===========================================================================
TONE = {
    "fail": (ft.Colors.ERROR_CONTAINER, ft.Colors.ON_ERROR_CONTAINER, ft.Icons.ERROR, "Action"),
    "warn": (ft.Colors.TERTIARY_CONTAINER, ft.Colors.ON_TERTIARY_CONTAINER, ft.Icons.WARNING_AMBER, "Watch"),
}


def card(content: ft.Control, padding: int = 16, expand=None) -> ft.Control:
    return ft.Container(
        content=content,
        expand=expand,
        padding=padding,
        border_radius=16,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
    )


def title(text: str) -> ft.Control:
    return ft.Text(text, theme_style=ft.TextThemeStyle.TITLE_MEDIUM)


@ft.component
def StatTile(icon: ft.IconData, value: str, label: str, col: dict):
    return ft.Container(
        col=col,
        padding=14,
        border_radius=16,
        bgcolor=ft.Colors.SECONDARY_CONTAINER,
        content=ft.Column(
            spacing=2,
            controls=[
                ft.Icon(icon, color=ft.Colors.ON_SECONDARY_CONTAINER),
                ft.Text(value, theme_style=ft.TextThemeStyle.HEADLINE_SMALL, color=ft.Colors.ON_SECONDARY_CONTAINER),
                ft.Text(label, theme_style=ft.TextThemeStyle.LABEL_MEDIUM, color=ft.Colors.ON_SECONDARY_CONTAINER),
            ],
        ),
    )


@ft.component
def TempChart(history: tuple, heading: str):
    """A bar chart that measures itself: 24 bars if there's room, else 12."""
    width, set_width = ft.use_state(0)
    hours = 24 if width >= 420 else 12
    shown = history[-hours:]
    low, high = min(shown), max(shown)
    span = (high - low) or 1

    bars = [
        ft.Container(
            expand=1,
            height=16 + 84 * (t - low) / span,
            bgcolor=ft.Colors.TERTIARY if i == len(shown) - 1 else ft.Colors.PRIMARY,
            border_radius=ft.BorderRadius.only(top_left=3, top_right=3),
            tooltip=f"{t:.1f}°",
        )
        for i, t in enumerate(shown)
    ]
    return ft.Container(
        on_size_change=lambda e: set_width(round(e.width)),
        content=card(
            ft.Column(
                spacing=8,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[title(heading), ft.Text(f"{low:.0f}°–{high:.0f}°", color=ft.Colors.ON_SURFACE_VARIANT)],
                    ),
                    ft.Container(height=100, content=ft.Row(bars, spacing=3, vertical_alignment=ft.CrossAxisAlignment.END)),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(f"{hours} h ago", size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                            ft.Text("now", size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                        ],
                    ),
                ],
            )
        ),
    )


@ft.component
def AlertRow(alert: Alert, on_water, on_open):
    bg, fg, icon, word = TONE[alert.kind]
    return ft.Container(
        bgcolor=bg,
        border_radius=12,
        padding=ft.Padding.only(left=12, right=4, top=4, bottom=4),
        on_click=lambda e: on_open(alert.zone.id),
        content=ft.Row(
            spacing=8,
            controls=[
                ft.Icon(icon, color=fg),
                ft.Column(
                    expand=True,
                    spacing=0,
                    controls=[
                        ft.Text(f"{word} · Zone {alert.zone.id} {alert.zone.crop}", weight=ft.FontWeight.BOLD, color=fg),
                        ft.Text(alert.text, size=12, color=fg),
                    ],
                ),
                ft.TextButton("Water", icon=ft.Icons.WATER_DROP, on_click=lambda e: on_water(alert.zone.id)) if alert.kind == "fail" else ft.Container(),
            ],
        ),
    )


@ft.component
def AlertsPanel(alerts: list, on_water, on_open, limit: int | None = None):
    shown = alerts[:limit] if limit else alerts
    extra = len(alerts) - len(shown)
    return card(
        ft.Column(
            spacing=8,
            controls=[title(f"Needs attention ({len(alerts)})")]
            + ([AlertRow(a, on_water, on_open) for a in shown] or [ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, color=ft.Colors.PRIMARY), ft.Text("All zones are fine.")])])
            + ([ft.Text(f"…and {extra} more under Alerts", size=12, color=ft.Colors.ON_SURFACE_VARIANT)] if extra > 0 else []),
        )
    )


# ===========================================================================
# Screens
# ===========================================================================
@ft.component
def OverviewScreen(house: Greenhouse, size: str, on_water, on_open):
    zones = house.zones
    avg_temp = sum(z.temp for z in zones) / len(zones)
    avg_hum = sum(z.humidity for z in zones) / len(zones)
    driest = min(zones, key=lambda z: z.moisture)
    alerts = house.alerts
    tile_col = {"xs": 6, "md": 3}  # 2 x 2, then 4 in a row from 768

    # Average of all zones, hour by hour, for the chart.
    history = tuple(round(sum(col) / len(col), 1) for col in zip(*(z.history for z in zones)))

    chart = TempChart(history, "Average temperature")
    if size in ("expanded", "large"):
        bottom = ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[ft.Container(expand=3, content=chart), ft.Container(expand=2, content=AlertsPanel(alerts, on_water, on_open, limit=4))],
        )
    else:
        bottom = ft.Column([chart, AlertsPanel(alerts, on_water, on_open, limit=3)], spacing=12)

    return ft.Column(
        spacing=12,
        controls=[
            ft.ResponsiveRow(
                spacing=12,
                run_spacing=12,
                controls=[
                    StatTile(ft.Icons.THERMOSTAT, f"{avg_temp:.1f}°", "Average temperature", tile_col),
                    StatTile(ft.Icons.WATER_DROP, f"{avg_hum:.0f}%", "Average humidity", tile_col),
                    StatTile(ft.Icons.GRASS, f"{driest.moisture}%", f"Driest: zone {driest.id}", tile_col),
                    StatTile(ft.Icons.NOTIFICATIONS, str(len(alerts)), "Alerts", tile_col),
                ],
            ),
            bottom,
        ],
    )


@ft.component
def ZoneList(house: Greenhouse, selected: str | None, on_open, highlight: bool):
    alert_zones = {a.zone.id for a in house.alerts}
    return ft.Column(
        spacing=0,
        controls=[
            ft.ListTile(
                leading=ft.CircleAvatar(content=ft.Text(z.id), bgcolor=ft.Colors.PRIMARY_CONTAINER, color=ft.Colors.ON_PRIMARY_CONTAINER),
                title=ft.Text(z.crop),
                subtitle=ft.Text(f"{z.temp:.1f}° · soil {z.moisture}%"),
                trailing=ft.Icon(ft.Icons.ERROR, color=ft.Colors.ERROR, tooltip="Needs attention") if z.id in alert_zones else None,
                selected=highlight and z.id == selected,
                selected_tile_color=ft.Colors.SECONDARY_CONTAINER,
                on_click=lambda e, zid=z.id: on_open(zid),
            )
            for z in house.zones
        ],
    )


def reading(icon: ft.IconData, label: str, value: str, warn: bool = False) -> ft.Control:
    """A fixed-width tile: in a Row(wrap=True) they flow to fit ANY pane."""
    color = ft.Colors.ERROR if warn else ft.Colors.ON_SURFACE
    return ft.Container(
        width=150,
        padding=12,
        border_radius=12,
        bgcolor=ft.Colors.ERROR_CONTAINER if warn else ft.Colors.SURFACE_CONTAINER_HIGH,
        content=ft.Column(
            spacing=2,
            controls=[
                ft.Icon(icon, size=20, color=color),
                ft.Text(value, theme_style=ft.TextThemeStyle.TITLE_LARGE, color=color),
                ft.Text(label, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ],
        ),
    )


@ft.component
def ZoneDetail(zone: Zone | None, on_water):
    if zone is None:
        return ft.Container(
            padding=40,
            alignment=ft.Alignment.CENTER,
            content=ft.Text("Pick a zone", color=ft.Colors.ON_SURFACE_VARIANT),
        )
    dry = zone.moisture < zone.min_moisture
    hot = zone.temp > zone.max_temp
    return ft.Column(
        spacing=16,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Row(
                controls=[
                    ft.Icon(zone.icon, size=36, color=ft.Colors.PRIMARY),
                    ft.Column(
                        spacing=0,
                        expand=True,
                        controls=[
                            ft.Text(f"Zone {zone.id}", theme_style=ft.TextThemeStyle.LABEL_LARGE, color=ft.Colors.PRIMARY),
                            ft.Text(zone.crop, theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
                        ],
                    ),
                ]
            ),
            ft.Row(
                wrap=True,
                spacing=10,
                run_spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    reading(ft.Icons.THERMOSTAT, f"Temperature (max {zone.max_temp:.0f}°)", f"{zone.temp:.1f}°", warn=hot),
                    reading(ft.Icons.WATER_DROP, "Humidity", f"{zone.humidity}%"),
                    reading(ft.Icons.GRASS, f"Soil (needs {zone.min_moisture}%)", f"{zone.moisture}%", warn=dry),
                    reading(ft.Icons.WB_SUNNY, "Light", f"{zone.light}k lux"),
                ],
            ),
            ft.Column(
                spacing=4,
                controls=[
                    ft.Text("Soil moisture", color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.ProgressBar(value=zone.moisture / 100, height=10, border_radius=5, color=ft.Colors.ERROR if dry else ft.Colors.PRIMARY),
                ],
            ),
            ft.Row([ft.FilledButton("Water now", icon=ft.Icons.WATER_DROP, on_click=lambda e: on_water(zone.id))]),
            TempChart(zone.history, "Temperature"),
        ],
    )


# ===========================================================================
# App: picks the arrangement; all state is up here
# ===========================================================================
OVERVIEW, ZONES, ALERTS = 0, 1, 2


@ft.component
def App(screen: Screen, house: Greenhouse):
    tab, set_tab = ft.use_state(OVERVIEW)
    selected, set_selected = ft.use_state(None)  # zone id

    size = screen.size_class
    alerts = house.alerts

    def open_zone(zone_id: str):
        set_selected(zone_id)
        set_tab(ZONES)

    def water(zone_id: str):
        house.water(zone_id)

    # ---- the screen for the current tab ----
    leading = None
    heading = ["Overview", "Zones", "Alerts"][tab]
    if tab == OVERVIEW:
        body = OverviewScreen(house, size, water, open_zone)
    elif tab == ALERTS:
        body = AlertsPanel(alerts, water, open_zone)
    elif screen.compact:
        zone = house.zone(selected)
        if zone is None:
            body = card(ZoneList(house, selected, set_selected, highlight=False), padding=0)
        else:
            heading = f"Zone {zone.id}"
            leading = ft.IconButton(ft.Icons.ARROW_BACK, tooltip="Back", on_click=lambda e: set_selected(None))
            body = ZoneDetail(zone, water)
    else:
        body = ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.START,
            spacing=16,
            controls=[
                ft.Container(width=280, content=card(ZoneList(house, selected, set_selected, highlight=True), padding=0)),
                ft.Container(expand=True, content=ZoneDetail(house.zone(selected), water)),
            ],
        )

    page_body = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, controls=[ft.Container(padding=16, content=body)])

    # ---- navigation for the current size ----
    badge_icon = ft.Icon(ft.Icons.NOTIFICATIONS_OUTLINED, badge=ft.Badge(label=str(len(alerts)), label_visible=bool(alerts)))
    if screen.compact:
        nav_bar = ft.NavigationBar(
            selected_index=tab,
            on_change=lambda e: set_tab(e.control.selected_index),
            destinations=[
                ft.NavigationBarDestination(icon=ft.Icons.DASHBOARD_OUTLINED, label="Overview"),
                ft.NavigationBarDestination(icon=ft.Icons.GRID_VIEW, label="Zones"),
                ft.NavigationBarDestination(icon=badge_icon, label="Alerts"),
            ],
        )
        controls = [page_body]
    else:
        extended = size in ("expanded", "large")
        rail = ft.NavigationRail(
            selected_index=tab,
            on_change=lambda e: set_tab(e.control.selected_index),
            extended=extended,
            min_extended_width=200,
            label_type=None if extended else ft.NavigationRailLabelType.ALL,
            destinations=[
                ft.NavigationRailDestination(icon=ft.Icons.DASHBOARD_OUTLINED, label="Overview"),
                ft.NavigationRailDestination(icon=ft.Icons.GRID_VIEW, label="Zones"),
                ft.NavigationRailDestination(icon=badge_icon, label="Alerts"),
            ],
        )
        nav_bar = None
        controls = [ft.Row(expand=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.START, controls=[rail, ft.VerticalDivider(width=1), page_body])]

    return ft.View(
        route="/",
        padding=0,
        appbar=ft.AppBar(
            leading=leading,
            title=ft.Text(heading),
            center_title=False,
            actions=[
                ft.Text(f"Hour {house.hour}", color=ft.Colors.ON_SURFACE_VARIANT),
                ft.IconButton(ft.Icons.FAST_FORWARD, tooltip="Next hour", on_click=lambda e: house.next_hour()),
            ],
        ),
        navigation_bar=nav_bar,
        controls=controls,
    )


def main(page: ft.Page):
    page.title = "Greenhouse"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.GREEN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App, watch_screen(page), Greenhouse())


if __name__ == "__main__":
    ft.run(main)
