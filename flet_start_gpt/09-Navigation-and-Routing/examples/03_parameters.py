import flet as ft
from routes import resolve, DEVICES

def main(page: ft.Page):
    def render(e=None):
        route = resolve(page.route)
        page.controls = [ft.Text(f"Route: {page.route}", size=22)]
        if route.screen == "dashboard":
            page.controls.extend(ft.Button(content=name, data=key, on_click=open_device) for key, name in DEVICES.items())
            page.controls.append(ft.Button(content="Invalid device", on_click=lambda _: page.go("/device/unknown")))
        elif route.screen == "device":
            page.controls.append(ft.Text(DEVICES[route.device]))
        else:
            page.controls.append(ft.Text("No device at this address"))
        page.controls.append(ft.Button(content="Home", on_click=lambda _: page.go("/")))
        page.update()
    def open_device(e):
        page.go(f"/device/{e.control.data}")
    page.on_route_change = render
    render()

if __name__ == "__main__":
    ft.run(main)
