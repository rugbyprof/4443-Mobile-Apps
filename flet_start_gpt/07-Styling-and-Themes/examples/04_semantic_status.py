import flet as ft
from design_tokens import LIGHT, battery_status
from styles import apply_palette, heading

def main(page: ft.Page):
    page.theme_mode = ft.ThemeMode.LIGHT
    apply_palette(page, LIGHT)
    status = ft.Text(size=20, weight=ft.FontWeight.BOLD)
    def render(value):
        label, role = battery_status(value)
        status.value = f'{value:.0f}% — {label}'
        status.color = getattr(LIGHT, role)
        page.update()
    def change(e):
        render(e.control.value)
    page.add(heading('Battery status', LIGHT), status,
             ft.Slider(min=0, max=100, divisions=100, value=86, on_change=change))
    render(86)

ft.run(main)
