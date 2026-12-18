import flet as ft


def main(page: ft.Page):
    page.title = "Events and Callbacks"
    page.scroll = ft.ScrollMode.AUTO
    live = ft.Text("Live: ")
    submitted = ft.Text("Submitted: ")

    def changed(e):
        live.value = f"Live: {e.control.value}"
        page.update()

    def submit(_event):
        submitted.value = f"Submitted: {field.value}"
        page.update()

    field = ft.TextField(label="Message", on_change=changed, on_submit=submit)
    page.add(field, live, submitted, ft.Button(content="Submit", on_click=submit))


if __name__ == "__main__":
    ft.run(main)
