import flet as ft
from sensor_model import DashboardState, SENSORS

def main(page: ft.Page):
    page.title = "Stateful Lab Monitor"
    page.scroll = ft.ScrollMode.AUTO
    state = DashboardState()
    labels = {name: ft.Text(size=20, color=ft.Colors.BLACK) for name, *_ in SENSORS}
    summary = ft.Text()
    activity = ft.Column(spacing=4)

    def render():
        for name, _, unit, _, _ in SENSORS:
            labels[name].value = f"{state.readings[name]} {unit}"
        warning = "Low battery" if state.low_battery else "Battery OK"
        summary.value = f"Samples: {state.samples} | {warning}"
        activity.controls = [ft.Text(line) for line in state.activity]
        page.update()

    def sample(e):
        state.sample(e.control.data)
        render()

    def refresh(_event):
        state.refresh()
        render()

    def reset(_event):
        state.reset()
        render()

    def card(name):
        return ft.Container(expand=1, padding=12, border_radius=12,
            bgcolor=ft.Colors.BLUE_50, content=ft.Column([
                ft.Text(name, color=ft.Colors.BLACK), labels[name],
                ft.Button(content="Sample", data=name, on_click=sample)]))

    page.appbar = ft.AppBar(title=ft.Text("Lab Monitor"))
    page.add(ft.Text("Simulated readings"), summary,
             ft.Row([card("Temperature"), card("Humidity")]),
             ft.Row([card("Light"), card("Battery")]),
             ft.Row([ft.Button(content="Refresh all", on_click=refresh),
                     ft.Button(content="Reset", on_click=reset)], wrap=True),
             ft.Text("Activity", size=20), activity)
    render()

if __name__ == "__main__":
    ft.run(main)
