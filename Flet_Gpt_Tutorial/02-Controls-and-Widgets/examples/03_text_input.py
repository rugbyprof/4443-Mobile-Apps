import flet as ft


def main(page: ft.Page):
    page.title = "Flet Controls"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    name = ft.TextField(label="Name", hint_text="Ada")
    password = ft.TextField(label="Password", password=True, can_reveal_password=True)
    result = ft.Text()

    def submit(_event):
        result.value = f"Hello, {name.value or 'guest'}!"
        page.update()

    page.add(name, password, ft.Button(content="Submit", on_click=submit), result)


if __name__ == "__main__":
    ft.run(main)
