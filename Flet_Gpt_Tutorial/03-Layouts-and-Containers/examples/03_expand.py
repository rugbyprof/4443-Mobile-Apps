import flet as ft


def tile(label, expand=None):
    return ft.Container(width=72, height=52, expand=expand,
        bgcolor=ft.Colors.BLUE_700, border_radius=8,
        alignment=ft.Alignment(0, 0),
        content=ft.Text(label, color=ft.Colors.WHITE))


def main(page: ft.Page):
    page.title = "Flexible space"
    page.add(ft.Text("Equal shares"),
        ft.Row([tile("A", expand=1), tile("B", expand=1)]),
        ft.Text("One to two shares"),
        ft.Row([tile("A", expand=1), tile("B", expand=2)]),
        ft.Text("Fixed + flexible"),
        ft.Row([tile("Fixed"), tile("Rest", expand=1)]))


if __name__ == "__main__":
    ft.run(main)
