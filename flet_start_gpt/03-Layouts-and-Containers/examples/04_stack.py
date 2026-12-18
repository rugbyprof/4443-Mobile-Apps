import flet as ft


def main(page: ft.Page):
    page.title = "Stack"
    page.add(ft.Stack(width=260, height=150, controls=[
        ft.Container(width=260, height=150, bgcolor=ft.Colors.BLUE_100,
                     border_radius=12),
        ft.Container(left=15, top=15, content=ft.Text("Sensor A", color=ft.Colors.BLACK)),
        ft.Container(right=12, top=12, bgcolor=ft.Colors.GREEN_700,
                     padding=8, border_radius=8,
                     content=ft.Text("ONLINE", color=ft.Colors.WHITE)),
        ft.Container(left=15, bottom=15, content=ft.Text("23.4 °C", size=30, color=ft.Colors.BLACK))]))


if __name__ == "__main__":
    ft.run(main)
