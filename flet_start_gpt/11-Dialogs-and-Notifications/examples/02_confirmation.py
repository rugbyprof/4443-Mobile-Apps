import flet as ft

def main(page: ft.Page):
    page.title = "Dialogs and feedback"
    page.padding = 16
    status = ft.Text("Device registered")
    def ask(e):
        def confirm(e):
            page.pop_dialog()
            status.value = "Device removed"
            page.update()
        page.show_dialog(ft.AlertDialog(modal=True,
            title=ft.Text("Remove device?"),
            content=ft.Text("Remove Lab A from this session?"),
            actions=[ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog()),
                     ft.TextButton("Remove", on_click=confirm)]))
    page.add(status, ft.Button(content="Remove device", on_click=ask))

if __name__ == "__main__":
    ft.run(main)
