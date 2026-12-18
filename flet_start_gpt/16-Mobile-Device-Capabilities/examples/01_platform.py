import flet as ft

def main(page: ft.Page):
    page.title = "Platform inspection"
    page.add(ft.Text(f"Client platform: {page.platform}"),
             ft.Text(f"Web client: {page.web}"),
             ft.Text("Platform alone does not prove sensor availability."))

ft.run(main)
