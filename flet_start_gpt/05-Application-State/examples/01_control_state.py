import flet as ft

def main(page: ft.Page):
    label = ft.Text("0", size=30)
    def increment(_event):
        label.value = str(int(label.value) + 1)
        page.update()
    page.add(label, ft.Button(content="+1", on_click=increment))

if __name__ == "__main__":
    ft.run(main)
