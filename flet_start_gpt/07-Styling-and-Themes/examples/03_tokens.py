import flet as ft
from design_tokens import LIGHT, DARK
from styles import heading, body, caption, card, apply_palette

def main(page: ft.Page):
    page.title = 'Design tokens'
    dark = False
    def toggle(_event):
        nonlocal dark
        dark = not dark
        render()
    def render():
        palette = DARK if dark else LIGHT
        page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT
        apply_palette(page, palette)
        page.controls = [heading('Lab monitor', palette),
            card(ft.Column([body('Temperature', palette), heading('23.4 °C', palette),
                            caption('Simulated reading', palette)]), palette),
            ft.Button(content='Switch theme', on_click=toggle)]
        page.update()
    render()

ft.run(main)
