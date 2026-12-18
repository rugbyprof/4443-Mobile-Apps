import flet as ft

# def profile_card(name: str, major: str) -> ft.Container:
#     return ft.Container(
#         padding=16, border_radius=12,
#         bgcolor=ft.Colors.BLUE_100,
#         content=ft.Column(controls=[
#             ft.Text(name, size=24, color=ft.Colors.BLACK),
#             ft.Text(major, color=ft.Colors.BLACK)
#         ])
#     )


def course_card(title: str, code: str) -> ft.Container:
    # TODO: return a container with a column of two text controls.
    return ft.Container(
        padding=16,
        border_radius=12,
        bgcolor=ft.Colors.BLUE_100,
        content=ft.Column(
            controls=[
                ft.Text(title, size=24, color=ft.Colors.BLACK),
                ft.Text(code, color=ft.Colors.BLACK),
            ]
        ),
    )
    # raise NotImplementedError


def main(page: ft.Page):
    page.appbar = ft.AppBar(title=ft.Text("My Courses"))
    page.scroll = ft.ScrollMode.AUTO
    # TODO: add three course cards, status text and a button.


if __name__ == "__main__":
    ft.run(main)
