import flet as ft

def main(page: ft.Page):
    page.title = "Flexible sizing"
    page.add(ft.Row([
        ft.Container(content=ft.Text("Fixed 80"), width=80, bgcolor=ft.Colors.BLUE_100, padding=8),
        ft.Container(content=ft.Text("Remaining space"), expand=True, bgcolor=ft.Colors.GREEN_100, padding=8),
    ]))

if __name__ == "__main__":
    ft.run(main)
