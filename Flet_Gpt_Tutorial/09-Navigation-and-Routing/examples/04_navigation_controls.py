import flet as ft

TABS = ("Home", "Activity", "Settings")
ICONS = (ft.Icons.HOME, ft.Icons.HISTORY, ft.Icons.SETTINGS)

def main(page: ft.Page):
    selected = 0
    def select(e):
        nonlocal selected
        selected = e.control.selected_index
        render()
    def render(e=None):
        wide = (page.width or 0) >= 800
        body = ft.Column([ft.Text(TABS[selected], size=30)], expand=True)
        page.navigation_bar = None
        if wide:
            rail = ft.NavigationRail(selected_index=selected, on_change=select, destinations=[ft.NavigationRailDestination(icon=icon, label=name) for name, icon in zip(TABS, ICONS)])
            page.controls = [ft.Row([rail, body], expand=True)]
        else:
            page.navigation_bar = ft.NavigationBar(selected_index=selected, on_change=select, destinations=[ft.NavigationBarDestination(icon=icon, label=name) for name, icon in zip(TABS, ICONS)])
            page.controls = [body]
        page.update()
    page.on_resize = render
    render()

if __name__ == "__main__":
    ft.run(main)
