import flet as ft

def main(page: ft.Page):
    page.title = "Route stack"
    def change(e=None):
        page.views.clear()
        page.views.append(ft.View(route="/", controls=[ft.AppBar(title=ft.Text("Home")), ft.Button(content="Details", on_click=lambda _: page.go("/details"))]))
        if page.route != "/":
            page.views.append(ft.View(route=page.route, controls=[ft.AppBar(title=ft.Text("Details" if page.route == "/details" else "Not found")), ft.Text(page.route), ft.Button(content="Home", on_click=lambda _: page.go("/"))]))
        page.update()
    def pop(e):
        if len(page.views) > 1:
            page.go(page.views[-2].route)
    page.on_route_change = change
    page.on_view_pop = pop
    change()

if __name__ == "__main__":
    ft.run(main)
