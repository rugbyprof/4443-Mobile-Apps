import flet as ft

def main(page: ft.Page):
    page.title = "Dialogs and feedback"
    page.padding = 16
    def show(e):
        dialog = ft.AlertDialog(title=ft.Text("About Lab Monitor"),
            content=ft.Text("Readings are simulated."),
            actions=[ft.TextButton("OK", on_click=lambda e: page.pop_dialog())])
        page.show_dialog(dialog)
    page.add(ft.Button(content="About", on_click=show))

if __name__ == "__main__":
    ft.run(main)
