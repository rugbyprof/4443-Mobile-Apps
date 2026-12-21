import flet as ft

def main(page: ft.Page):
    page.title = "Responsive grid"
    page.scroll = ft.ScrollMode.AUTO
    page.add(ft.ResponsiveRow([
        ft.Container(content=ft.Text(f"Card {i+1}", color=ft.Colors.BLACK),
                     col={"xs": 12, "sm": 6, "xl": 3},
                     bgcolor=ft.Colors.BLUE_100, padding=20, border_radius=12)
        for i in range(8)
    ], spacing=12, run_spacing=12))

if __name__ == "__main__":
    ft.run(main)
