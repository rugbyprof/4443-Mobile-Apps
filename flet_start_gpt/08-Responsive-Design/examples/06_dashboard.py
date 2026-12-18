import flet as ft
from sensor_model import DashboardState, SENSORS
from design_tokens import LIGHT, DARK, SPACE, battery_status
from styles import heading, body, caption, card, apply_palette

def main(page: ft.Page):
    page.title = "Responsive Lab Monitor"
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
        cards = []
        for name, _, unit, _, _ in SENSORS:
            tile = card(ft.Column([
                caption(name, palette),
                heading(f"{state.readings[name]} {unit}", palette),
                ft.Button(content="Sample", data=name, on_click=sample)
            ], spacing=6), palette)
            tile.col = {"xs": 12, "sm": 6, "xl": 3}
            cards.append(tile)
        page.controls = [ft.SafeArea(content=ft.Column([
            heading("Lab Monitor", palette),
            caption(f"Simulated readings · {state.samples} samples", palette),
            ft.Text(label, color=getattr(palette, role)),
            ft.ResponsiveRow(cards, spacing=SPACE, run_spacing=SPACE),
            ft.Row([ft.Button(content="Refresh all", on_click=refresh),
                    ft.Button(content="Reset", on_click=reset),
                    ft.Button(content="Light mode" if dark else "Dark mode", on_click=toggle)], wrap=True),
            heading("Activity", palette),
            *[body(line, palette) for line in state.activity]
        ]))]
        page.update()
    render()

if __name__ == "__main__":
    ft.run(main)
