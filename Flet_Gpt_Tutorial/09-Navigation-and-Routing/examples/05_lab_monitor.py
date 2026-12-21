import flet as ft
from routes import DEVICES, resolve, stack_for
from sensor_model import DashboardState, SENSORS

TABS = ("/", "/activity", "/settings")
LABELS = ("Dashboard", "Activity", "Settings")
ICONS = (ft.Icons.HOME, ft.Icons.HISTORY, ft.Icons.SETTINGS)
UNITS = {name: unit for name, _, unit, _, _ in SENSORS}

def main(page: ft.Page):
    page.title = "Lab Monitor"
    state = DashboardState()
    dark = False

    def navigate(e):
        page.go(TABS[e.control.selected_index])

    def sample(e):
        state.sample(DEVICES[e.control.data])
        render()

    def refresh(e):
        state.refresh()
        render()

    def reset(e):
        state.reset()
        render()

    def theme(e):
        nonlocal dark
        dark = e.control.value
        render()

    def open_device(e):
        page.go(f"/device/{e.control.data}")

    def screen(path):
        route = resolve(path)
        if route.screen == "dashboard":
            tiles = []
            for key, name in DEVICES.items():
                tiles.append(ft.Container(col={"xs": 12, "sm": 6, "xl": 3}, padding=16, border_radius=12, border=ft.border.all(1, ft.Colors.OUTLINE), content=ft.Column([ft.Text(name), ft.Text(f"{state.readings[name]} {UNITS[name]}", size=24), ft.Button(content="Details", data=key, on_click=open_device)])))
            return [ft.Text(f"Samples: {state.samples}"), ft.ResponsiveRow(tiles), ft.Button(content="Refresh all", on_click=refresh)]
        if route.screen == "device":
            name = DEVICES[route.device]
            return [ft.Text(name, size=28), ft.Text(f"{state.readings[name]} {UNITS[name]}", size=24), ft.Button(content="Sample", data=route.device, on_click=sample)]
        if route.screen == "activity":
            return [ft.Text("Activity history", size=24), *[ft.Text(line) for line in state.activity]] if state.activity else [ft.Text("No activity yet")]
        if route.screen == "settings":
            return [ft.Switch(label="Dark mode", value=dark, on_change=theme), ft.Button(content="Reset readings", on_click=reset)]
        return [ft.Text("Route not found"), ft.Button(content="Dashboard", on_click=lambda _: page.go("/"))]

    def render(e=None):
        page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT
        page.views.clear()
        for path in stack_for(page.route):
            route = resolve(path)
            selected = TABS.index(path) if path in TABS else 0
            title = DEVICES[route.device] if route.device else route.screen.replace("_", " ").title()
            bar = ft.NavigationBar(selected_index=selected, on_change=navigate, destinations=[ft.NavigationBarDestination(icon=icon, label=label) for icon, label in zip(ICONS, LABELS)])
            page.views.append(ft.View(route=path, appbar=ft.AppBar(title=ft.Text(title)), navigation_bar=bar, controls=[ft.SafeArea(content=ft.Column(screen(path), scroll=ft.ScrollMode.AUTO, expand=True), expand=True)]))
        page.update()

    def pop(e):
        if len(page.views) > 1:
            page.go(page.views[-2].route)

    page.on_route_change = render
    page.on_view_pop = pop
    render()

if __name__ == "__main__":
    ft.run(main)
