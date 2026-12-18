import flet as ft

def profile_card(name: str, major: str) -> ft.Container:
    return ft.Container(
        padding=16, border_radius=12,
        bgcolor=ft.Colors.BLUE_100,
        content=ft.Column(controls=[
            ft.Text(name, size=24, color=ft.Colors.BLACK),
            ft.Text(major, color=ft.Colors.BLACK)
        ])
    )

def main(page: ft.Page):
    page.scroll = ft.ScrollMode.AUTO
    page.add(profile_card('Ada Lovelace', 'Computing'),
             profile_card('Grace Hopper', 'Computer Science'))

if __name__ == '__main__':
    ft.run(main)
