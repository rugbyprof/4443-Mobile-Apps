import flet as ft


def main(page: ft.Page):
    page.appbar = ft.AppBar(title=ft.Text("Directory"))
    page.add(
        ft.Container(
            padding=16,
            border=ft.Border.all(width=2, color=ft.Colors.BLUE),
            border_radius=10,
            # Optional: rounds the corners
            content=ft.Column(
                controls=[
                    ft.Text("Ada Lovelace", size=24),
                    ft.Row(controls=[ft.Icon(ft.Icons.SCHOOL), ft.Text("Student")]),
                ]
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
