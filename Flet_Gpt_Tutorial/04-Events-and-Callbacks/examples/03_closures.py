import flet as ft


def main(page: ft.Page):
    page.title = "Events and Callbacks"
    page.scroll = ft.ScrollMode.AUTO
    count = 0
    label = ft.Text("0", size=30)

    def increment(_event):
        nonlocal count
        count += 1
        label.value = str(count)
        page.update()

    page.add(label, ft.Button(content="+1", on_click=increment))


if __name__ == "__main__":
    ft.run(main)
