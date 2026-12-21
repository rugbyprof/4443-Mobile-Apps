import flet as ft
from sensor_model import DashboardState, SENSORS
from design_tokens import LIGHT, DARK, SPACE, battery_status
from styles import heading, body, caption, card, apply_palette

def main(page: ft.Page):
    page.title = 'Styled Lab Monitor'
    page.scroll = ft.ScrollMode.AUTO
    state = DashboardState()
    dark = False
    def toggle(_event):
        nonlocal dark
        dark = not dark
        render()
    def sample(e):
        state.sample(e.control.data)
        render()
    def refresh(_event):
        state.refresh()
        render()
    def reset(_event):
        state.reset()
        render()
    def render():
        palette = DARK if dark else LIGHT
        page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT
        apply_palette(page, palette)
        label, role = battery_status(state.readings['Battery'])
        def sensor_card(name, unit):
            return card(ft.Column([
                caption(name, palette),
                heading(f'{state.readings[name]} {unit}', palette),
                ft.Button(content='Sample', data=name, on_click=sample)
            ], spacing=6), palette, expand=1)
        cards = [sensor_card(name, unit) for name, _, unit, _, _ in SENSORS]
        page.controls = [heading('Lab Monitor', palette),
            caption(f'Simulated readings · {state.samples} samples', palette),
            ft.Button(content='Light mode' if dark else 'Dark mode', on_click=toggle),
            ft.Text(label, color=getattr(palette, role), weight=ft.FontWeight.BOLD),
            ft.Row(cards[:2], spacing=SPACE), ft.Row(cards[2:], spacing=SPACE),
            ft.Row([ft.Button(content='Refresh all', on_click=refresh),
                    ft.Button(content='Reset', on_click=reset)], wrap=True),
            heading('Activity', palette),
            *[body(line, palette) for line in state.activity]]
        page.update()
    render()

if __name__ == '__main__':
    ft.run(main)
