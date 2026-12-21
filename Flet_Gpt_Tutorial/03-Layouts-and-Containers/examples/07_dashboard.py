import flet as ft


def sensor_card(label, value, unit, icon):
    return ft.Container(expand=1, padding=12, border_radius=12,
        bgcolor=ft.Colors.BLUE_50,
        content=ft.Column([
            ft.Icon(icon, color=ft.Colors.BLUE_700),
            ft.Text(label, color=ft.Colors.BLACK),
            ft.Text(f"{value} {unit}", size=20, weight=ft.FontWeight.BOLD,
                    color=ft.Colors.BLACK)], spacing=6))


def main(page: ft.Page):
    page.title = "IoT Dashboard"
    page.padding = 12
    page.appbar = ft.AppBar(title=ft.Text("Lab Monitor"))
    page.add(ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, controls=[
        ft.Text("Lab overview", size=26, weight=ft.FontWeight.BOLD),
        ft.Text("Simulated readings • Node 01"),
        ft.Row([sensor_card("Temperature", 23.4, "°C", ft.Icons.THERMOSTAT),
                sensor_card("Humidity", 48, "%", ft.Icons.WATER_DROP)]),
        ft.Row([sensor_card("Light", 620, "lx", ft.Icons.LIGHT_MODE),
                sensor_card("Battery", 86, "%", ft.Icons.BATTERY_FULL)]),
        ft.Divider(), ft.Text("Recent activity", size=20),
        *[ft.Container(padding=10, content=ft.Text(message)) for message in
          ["Node connected", "Temperature sampled", "Battery checked"]],
        ft.Text("Demo data — no hardware connected")]))


if __name__ == "__main__":
    ft.run(main)
