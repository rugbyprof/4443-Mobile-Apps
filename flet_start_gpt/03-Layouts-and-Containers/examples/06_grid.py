import flet as ft


def tile(label, expand=None):
    return ft.Container(width=72, height=52, expand=expand,
        bgcolor=ft.Colors.BLUE_700, border_radius=8,
        alignment=ft.Alignment(0, 0),
        content=ft.Text(label, color=ft.Colors.WHITE))


def main(page: ft.Page):
    page.title = "Grid"
    page.add(ft.Text("Sensor stations", size=24),
        ft.GridView(expand=True, max_extent=150, child_aspect_ratio=1.2,
                    spacing=10, run_spacing=10, controls=[
            tile(f"Node {i}") for i in range(1, 21)]))


if __name__ == "__main__":
    ft.run(main)
