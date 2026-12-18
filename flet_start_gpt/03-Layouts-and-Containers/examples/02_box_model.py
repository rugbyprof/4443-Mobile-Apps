import flet as ft


def main(page: ft.Page):
    page.title = "Box model"
    page.add(ft.Container(
        bgcolor=ft.Colors.BLUE_100, padding=20, margin=15,
        border_radius=12,
        content=ft.Container(bgcolor=ft.Colors.WHITE, padding=10,
                             content=ft.Text("Content", color=ft.Colors.BLACK))))


if __name__ == "__main__":
    ft.run(main)
