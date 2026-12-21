import flet as ft


def main(page: ft.Page):
    page.title = "Events and Callbacks"
    page.scroll = ft.ScrollMode.AUTO
    result = ft.Text("Click a button")

    def show(number):
        result.value = f"Selected {number}"
        page.update()

    # Each lambda looks up the same variable when clicked.
    broken = [ft.Button(content=str(i), on_click=lambda e: show(i))
              for i in range(3)]
    # A default argument captures the current value at construction.
    fixed = [ft.Button(content=str(i), on_click=lambda e, n=i: show(n))
             for i in range(3)]

    def handler(e):
        show(e.control.data)

    shared = [ft.Button(content=str(i), data=i, on_click=handler)
              for i in range(3)]
    page.add(result, ft.Text("Broken"), ft.Row(broken),
             ft.Text("Captured"), ft.Row(fixed),
             ft.Text("Shared handler"), ft.Row(shared))


if __name__ == "__main__":
    ft.run(main)
