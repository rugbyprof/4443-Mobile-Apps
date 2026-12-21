import flet as ft

def main(page: ft.Page):
    page.title = "Safe area and scrolling"
    page.add(ft.SafeArea(content=ft.Column([
        ft.Text("Activity", size=26),
        *[ft.Text(f"Activity entry {i+1}") for i in range(40)]
    ], scroll=ft.ScrollMode.AUTO, expand=True), expand=True))

if __name__ == "__main__":
    ft.run(main)
