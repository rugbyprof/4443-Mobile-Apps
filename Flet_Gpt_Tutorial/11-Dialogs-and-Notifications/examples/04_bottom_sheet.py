import flet as ft

def main(page: ft.Page):
    page.title = "Dialogs and feedback"
    page.padding = 16
    status = ft.Text("No filter")
    def choose(e):
        status.value = e.control.data
        page.pop_dialog()
        page.update()
    def open_sheet(e):
        page.show_dialog(ft.BottomSheet(content=ft.Container(padding=20,
            content=ft.Column([ft.Text("Filter devices", size=22)] + [
                ft.TextButton(x, data=x, on_click=choose)
                for x in ("All", "Online", "Offline")], tight=True))))
    page.add(status, ft.Button(content="Filters", on_click=open_sheet))

if __name__ == "__main__":
    ft.run(main)
