import flet as ft


def main(page: ft.Page):
    page.title = "Flet Controls"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    name = ft.TextField(label="Device name", value="My phone")
    alerts = ft.Switch(label="Notifications", value=True)
    wifi = ft.Checkbox(label="Wi-Fi only", value=False)
    mode = ft.Dropdown(label="Mode", value="normal", options=[
        ft.DropdownOption(key="normal", text="Normal"),
        ft.DropdownOption(key="quiet", text="Quiet"),
    ])
    volume = ft.Slider(min=0, max=100, divisions=10, value=50)
    level = ft.Text("Volume: 50%")
    bar = ft.ProgressBar(value=0.5)
    summary = ft.Text("No settings applied yet.")

    def volume_changed(e):
        level.value = f"Volume: {e.control.value:.0f}%"
        bar.value = e.control.value / 100
        page.update()

    def apply(_event):
        summary.value = (f"{name.value} | {mode.value} | Alerts: {alerts.value} | "
                         f"Wi-Fi only: {wifi.value} | Volume: {volume.value:.0f}%")
        page.update()

    def reset(_event):
        name.value = "My phone"
        alerts.value = True
        wifi.value = False
        mode.value = "normal"
        volume.value = 50
        level.value = "Volume: 50%"
        bar.value = 0.5
        summary.value = "No settings applied yet."
        page.update()

    volume.on_change = volume_changed
    page.add(ft.Text("Device settings", size=28, weight=ft.FontWeight.BOLD),
             name, alerts, wifi, mode, level, volume, bar,
             ft.Row([ft.Button(content="Apply", on_click=apply),
                     ft.Button(content="Reset", on_click=reset)]),
             ft.Divider(), summary)


if __name__ == "__main__":
    ft.run(main)
