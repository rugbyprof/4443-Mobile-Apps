import flet as ft

def main(page: ft.Page):
    page.title = "Collections"
    items = [f"Device {i:02}" for i in range(1, 51)]
    listing = ft.ListView(controls=[ft.Text(name) for name in items], expand=True, spacing=8)
    grid = ft.GridView(controls=[ft.Container(content=ft.Text(name), padding=12,
                       bgcolor=ft.Colors.BLUE_100) for name in items],
                       max_extent=160, child_aspect_ratio=2, spacing=8, run_spacing=8, expand=True)
    body = ft.Column([listing], expand=True)
    def switch(e):
        body.controls = [grid if e.control.value else listing]
        page.update()
    page.add(ft.Switch(label="Grid layout", on_change=switch), body)

if __name__ == "__main__":
    ft.run(main)
