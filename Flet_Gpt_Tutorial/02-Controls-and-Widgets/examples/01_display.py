import flet as ft


def main(page: ft.Page):
    page.title = "Flet Controls"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    page.add(
        ft.Text("Control Gallery", size=30, weight=ft.FontWeight.BOLD),
        ft.Icon(ft.Icons.PHONE_ANDROID, size=48, color=ft.Colors.BLUE),
        ft.Text("Display controls communicate information."),
        ft.Divider(),
        ft.Image(src="phone.png", width=120, height=120),
    )


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")
