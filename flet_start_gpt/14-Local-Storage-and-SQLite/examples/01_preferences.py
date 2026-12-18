import flet as ft
from storage import DATA, load_json, save_json

def main(page: ft.Page):
    path = DATA / 'preferences.json'
    prefs = load_json(path, {})
    dark = isinstance(prefs, dict) and prefs.get('dark') is True
    page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT
    status = ft.Text('Preferences loaded')
    def change(e):
        page.theme_mode = ft.ThemeMode.DARK if e.control.value else ft.ThemeMode.LIGHT
        try:
            save_json(path, {'dark': e.control.value})
            status.value = 'Saved'
        except OSError:
            status.value = 'Could not save preferences'
        page.update()
    page.add(ft.Switch(label='Dark mode', value=dark, on_change=change), status)

if __name__ == '__main__':
    ft.run(main)
