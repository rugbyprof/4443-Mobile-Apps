import flet as ft

def main(page: ft.Page):
    name = ft.TextField(label="Name", max_length=80)
    status = ft.Text()
    def submit(_):
        value = (name.value or "").strip()
        name.error_text = None if value else "Name is required."
        status.value = f"Hello, {value}!" if value else "Please correct the field."
        page.update()
    name.on_submit = submit
    page.add(name, ft.Button(content="Submit", on_click=submit), status)

if __name__ == "__main__":
    ft.run(main)
