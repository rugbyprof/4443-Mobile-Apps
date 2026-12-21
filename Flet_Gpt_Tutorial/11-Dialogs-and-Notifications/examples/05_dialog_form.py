import flet as ft

def main(page: ft.Page):
    page.title = "Dialogs and feedback"
    page.padding = 16
    saved = ft.Text("No device registered")
    def open_form(e):
        name = ft.TextField(label="Device name", max_length=40)
        def save(e):
            value = (name.value or "").strip()
            if not 1 <= len(value) <= 40:
                name.error_text = "Enter 1–40 characters"
                page.update()
                return
            saved.value = value
            page.pop_dialog()
            page.update()
        page.show_dialog(ft.AlertDialog(modal=True, title=ft.Text("Register device"),
            content=name, actions=[ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog()),
                                   ft.TextButton("Save", on_click=save)]))
    page.add(saved, ft.Button(content="Register", on_click=open_form))

if __name__ == "__main__":
    ft.run(main)
