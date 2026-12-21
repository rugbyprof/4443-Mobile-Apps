import flet as ft

def main(page: ft.Page):
    page.title = 'Material themes'
    page.theme = ft.Theme(color_scheme_seed='#2454A4')
    page.dark_theme = ft.Theme(color_scheme_seed='#93C5FD')
    page.theme_mode = ft.ThemeMode.SYSTEM
    def change(e):
        page.theme_mode = e.control.data
        page.update()
    page.add(ft.Text('Choose a theme', size=24),
             ft.TextField(label='Device name'), ft.Checkbox(label='Enabled'),
             ft.Row([ft.Button(content=label, data=mode, on_click=change)
                     for label, mode in [('Light', ft.ThemeMode.LIGHT),
                                         ('Dark', ft.ThemeMode.DARK),
                                         ('System', ft.ThemeMode.SYSTEM)]], wrap=True))

ft.run(main)
