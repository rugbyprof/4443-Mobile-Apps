import flet as ft


def main(page: ft.Page):
    page.title = "Events and Callbacks"
    page.scroll = ft.ScrollMode.AUTO
    status = ft.Text("Ready")

    def change(e):
        status.value = f"Selected: {e.control.data}"
        print(type(e).__name__, e.control.data)
        page.update()

    page.add(status, *[ft.Button(content=label, data=value, on_click=change)
        for label, value in [("Start", "running"), ("Pause", "paused"),
                             ("Reset", "ready")]])


if __name__ == "__main__":
    ft.run(main)
