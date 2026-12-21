import flet as ft


def main(page: ft.Page):
    status = ft.Text("Ready", size=24)

    def start(e):
        status.value = "Running"
        page.update()

    def reset(e):
        status.value = "Ready"
        page.update()

    page.add(
        status,
        ft.Button(content="Start", on_click=start),
        ft.Button(content="Reset", on_click=reset),
    )


if __name__ == "__main__":
    ft.run(main)


# def start(e):
#     print(type(e))
#     print(e)
#     print(e.control)
#     print(e.name)
