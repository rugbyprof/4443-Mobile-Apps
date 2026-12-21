import flet as ft


def main(page: ft.Page):
    page.title = "Events and Callbacks"
    page.scroll = ft.ScrollMode.AUTO
    import random
    from datetime import datetime

    defaults = {"Temperature": (23.4, "°C"), "Humidity": (48, "%"),
                "Light": (620, "lx"), "Battery": (86, "%")}
    labels = {name: ft.Text(f"{value} {unit}", size=20, color=ft.Colors.BLACK)
              for name, (value, unit) in defaults.items()}
    activity = ft.Column(spacing=4)

    def log(message):
        activity.controls.insert(0, ft.Text(f"{datetime.now():%H:%M:%S} {message}"))
        del activity.controls[8:]

    def set_reading(name, value):
        labels[name].value = f"{value} {defaults[name][1]}"

    def sample(name):
        ranges = {"Temperature": (18, 30), "Humidity": (30, 70),
                  "Light": (100, 900), "Battery": (60, 100)}
        low, high = ranges[name]
        set_reading(name, random.randint(low, high))

    def refresh(e):
        name = e.control.data
        if name == "all":
            for sensor in defaults:
                sample(sensor)
        else:
            sample(name)
        log(f"Refreshed {name}")
        page.update()

    def reset(_event):
        for name, (value, unit) in defaults.items():
            set_reading(name, value)
        activity.controls.clear()
        log("Reset readings")
        page.update()

    def card(name):
        return ft.Container(expand=1, padding=12, border_radius=12,
            bgcolor=ft.Colors.BLUE_50, content=ft.Column([
                ft.Text(name, color=ft.Colors.BLACK), labels[name],
                ft.Button(content="Sample", data=name, on_click=refresh)]))

    page.appbar = ft.AppBar(title=ft.Text("Lab Monitor"))
    page.add(ft.Text("Simulated sensor readings"),
             ft.Row([card("Temperature"), card("Humidity")]),
             ft.Row([card("Light"), card("Battery")]),
             ft.Row([ft.Button(content="Refresh all", data="all", on_click=refresh),
                     ft.Button(content="Reset", on_click=reset)], wrap=True),
             ft.Text("Activity", size=20), activity)


if __name__ == "__main__":
    ft.run(main)
