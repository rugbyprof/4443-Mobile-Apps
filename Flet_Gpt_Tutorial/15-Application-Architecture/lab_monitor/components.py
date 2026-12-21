import flet as ft

def device_card(device, remove, enabled):
    return ft.Container(padding=12, border_radius=10, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
        content=ft.Row([
            ft.Column([ft.Text(device.name, weight=ft.FontWeight.BOLD), ft.Text(device.kind + (' · Online' if device.online else ' · Offline'))], expand=True),
            ft.TextButton('Remove', data=device.id, on_click=remove, disabled=not enabled)
        ]))
