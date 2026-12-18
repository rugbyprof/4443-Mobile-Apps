import flet as ft

def main(page: ft.Page):
    page.title = "Dialogs and feedback"
    page.padding = 16
    def save(e):
        page.show_dialog(ft.SnackBar(content=ft.Text("Preferences saved for this session")))
    page.add(ft.Button(content="Save", on_click=save))

if __name__ == "__main__":
    ft.run(main)
