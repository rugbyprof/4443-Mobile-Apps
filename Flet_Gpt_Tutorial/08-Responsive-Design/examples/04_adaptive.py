import flet as ft

def main(page: ft.Page):
    page.title = "Adaptive layout"
    page.scroll = ft.ScrollMode.AUTO
    draft = ft.TextField(label="Notes — resize without losing this text")
    menu = ft.Container(content=ft.Text("Overview / Devices / Activity"), padding=12)
    layout = ft.ResponsiveRow([
        ft.Container(content=menu, col={"xs": 12, "md": 3}),
        ft.Container(content=draft, col={"xs": 12, "md": 9}),
    ])
    page.add(layout)

if __name__ == "__main__":
    ft.run(main)
