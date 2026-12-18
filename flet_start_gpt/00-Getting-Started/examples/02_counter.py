import flet as ft


def main(page: ft.Page):
    page.title = "Counter"
    count = ft.Text("0", size=40)

    def increment(e):
        count.value = str(int(count.value) + 1)
        page.update()

    page.add(count, ft.Button(content="Increment", on_click=increment))


if __name__ == "__main__":
    ft.run(main)
