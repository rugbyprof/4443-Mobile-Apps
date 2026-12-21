import flet as ft


def main(page: ft.Page):
    page.title = "Hello Flet"
    page.add(ft.Text("Hello, mobile world!", size=30))


if __name__ == "__main__":
    ft.run(main)
