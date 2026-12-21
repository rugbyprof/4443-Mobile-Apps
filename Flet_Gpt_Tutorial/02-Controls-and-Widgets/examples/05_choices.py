import flet as ft


def main(page: ft.Page):
    page.title = "Flet Controls"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    color = ft.Dropdown(
        label="Favorite color", value="blue",
        options=[ft.DropdownOption(key=k, text=v) for k, v in
                 [("blue", "Blue"), ("green", "Green"), ("red", "Red")]],
    )
    size = ft.RadioGroup(value="m", content=ft.Row([
        ft.Radio(value="s", label="Small"),
        ft.Radio(value="m", label="Medium"),
        ft.Radio(value="l", label="Large"),
    ]))
    result = ft.Text()

    def show(_event):
        result.value = f"Color: {color.value}; Size: {size.value}"
        page.update()

    size.on_change = show
    page.add(color, size, ft.Button(content="Show selection", on_click=show), result)
    show(None)


if __name__ == "__main__":
    ft.run(main)
