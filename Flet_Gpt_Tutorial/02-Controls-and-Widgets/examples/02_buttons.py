import flet as ft


def main(page: ft.Page):
    page.title = "Flet Controls"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    status = ft.Text("Ready")

    def change_status(e):
        status.value = e.control.data
        page.update()

    page.add(
        status,
        ft.Button(content="Start", data="Running", on_click=change_status),
        ft.Button(content="Reset", data="Ready", on_click=change_status),
        ft.IconButton(icon=ft.Icons.PAUSE, data="Paused", on_click=change_status),
    )


if __name__ == "__main__":
    ft.run(main)
