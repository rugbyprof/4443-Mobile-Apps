import flet as ft


def main(page: ft.Page):
    page.title = "Scrollable list"
    page.add(ft.Text("Sensor history", size=24),
        ft.ListView(expand=True, spacing=8, controls=[
            ft.Container(padding=12, bgcolor=ft.Colors.BLUE_50,
                content=ft.Text(f"Reading {i}: {20 + i / 10:.1f} °C", color=ft.Colors.BLACK))
            for i in range(1, 101)]))


if __name__ == "__main__":
    ft.run(main)
