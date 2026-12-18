import flet as ft

def main(page: ft.Page):
    page.title = "Switch screens"
    count = 0
    body = ft.Column()
    def home(_=None):
        body.controls = [ft.Text(f"Visits to details: {count}"), ft.Button(content="Details", on_click=details)]
        page.update()
    def details(_):
        nonlocal count
        count += 1
        body.controls = [ft.Text("Details screen"), ft.Button(content="Home", on_click=home)]
        page.update()
    page.add(body)
    home()

if __name__ == "__main__":
    ft.run(main)
