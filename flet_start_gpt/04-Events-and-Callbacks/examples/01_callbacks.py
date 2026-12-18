import flet as ft


def main(page: ft.Page):
    page.title = "Events and Callbacks"
    page.scroll = ft.ScrollMode.AUTO
    status = ft.Text("Ready", size=24)

    def start(_event):
        status.value = "Running"
        page.update()

    page.add(status, ft.Button(content="Start", on_click=start))


if __name__ == "__main__":
    ft.run(main)
