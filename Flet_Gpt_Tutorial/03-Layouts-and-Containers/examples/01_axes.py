import flet as ft


def tile(label, expand=None):
    return ft.Container(width=72, height=52, expand=expand,
        bgcolor=ft.Colors.BLUE_700, border_radius=8,
        alignment=ft.Alignment(0, 0),
        content=ft.Text(label, color=ft.Colors.WHITE))


def main(page: ft.Page):
    page.title = "Axes"
    page.scroll = ft.ScrollMode.AUTO
    page.add(
        ft.Text("Row: main axis is horizontal"),
        ft.Row([tile("A"), tile("B"), tile("C")],
               alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
               vertical_alignment=ft.CrossAxisAlignment.CENTER),
        ft.Text("Column: main axis is vertical"),
        ft.Container(height=240, bgcolor=ft.Colors.BLUE_50,
            content=ft.Column([tile("A"), tile("B"), tile("C")],
                alignment=ft.MainAxisAlignment.SPACE_EVENLY,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER)))


if __name__ == "__main__":
    ft.run(main)
