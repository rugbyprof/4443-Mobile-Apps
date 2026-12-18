import flet as ft

def main(page: ft.Page):
    page.title = 'Visual hierarchy'
    page.scroll = ft.ScrollMode.AUTO
    page.add(ft.Text('Lab monitor', size=28, weight=ft.FontWeight.BOLD),
             ft.Text('Temperature', size=16),
             ft.Text('23.4 °C', size=32, weight=ft.FontWeight.BOLD),
             ft.Text('Simulated reading', size=14),
             ft.Button(content='Refresh'))

ft.run(main)
