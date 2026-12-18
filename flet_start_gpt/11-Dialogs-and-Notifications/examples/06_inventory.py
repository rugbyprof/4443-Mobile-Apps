import flet as ft
from inventory import seeded, KINDS
from feedback_model import Removal

def main(page: ft.Page):
    page.title = "Lab Monitor — Feedback"
    model = seeded()
    removal = Removal(model)
    query = ft.TextField(label="Search")
    listing = ft.Column(spacing=8)
    summary = ft.Text()
    undo_button = ft.Button(content="Undo last removal", disabled=True)

    def render(e=None):
        rows = model.select(query.value or "")
        summary.value = f"Showing {len(rows)} of {len(model.devices)} devices"
        listing.controls = [card(d) for d in rows] or [ft.Text("No matching devices" if model.devices else "No devices registered")]
        undo_button.disabled = removal.last is None
        page.update()

    def notify(message):
        page.show_dialog(ft.SnackBar(content=ft.Text(message)))

    def undo(e):
        if removal.undo():
            render()
            notify("Device restored")

    def ask_remove(e):
        key = e.control.data
        device = model.devices.get(key)
        if device is None:
            return
        def confirm(e):
            page.pop_dialog()
            if key not in model.devices:
                notify("Device no longer exists")
                return
            removal.remove(key)
            render()
            notify(f"Removed {device.name}. Undo is available.")
        page.show_dialog(ft.AlertDialog(modal=True,
            title=ft.Text(f"Remove {device.name}?"),
            content=ft.Text("This removes the device from the current session. Only the most recent removal can be undone."),
            actions=[ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog()),
                     ft.TextButton("Remove", on_click=confirm)]))

    def form(key=None):
        device = model.devices.get(key)
        if key is not None and device is None:
            return
        name = ft.TextField(label="Name", value=device.name if device else "", max_length=40)
        kind = ft.Dropdown(label="Type", value=device.kind if device else KINDS[0],
            options=[ft.DropdownOption(key=x, text=x) for x in KINDS])
        online = ft.Switch(label="Online", value=device.online if device else True)
        def save(e):
            try:
                if key is None:
                    model.add(name.value or "", kind.value, online.value)
                else:
                    model.edit(key, name.value or "", kind.value, online.value)
            except ValueError as exc:
                name.error_text = str(exc)
                page.update()
                return
            except KeyError:
                page.pop_dialog()
                notify("Device no longer exists")
                return
            page.pop_dialog()
            render()
            notify("Device saved")
        page.show_dialog(ft.AlertDialog(modal=True, scrollable=True,
            title=ft.Text("Edit device" if device else "Register device"),
            content=ft.Column([name, kind, online], tight=True),
            actions=[ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog()),
                     ft.TextButton("Save", on_click=save)]))

    def card(d):
        return ft.Container(padding=12, border_radius=8, border=ft.border.all(1, ft.Colors.OUTLINE),
            content=ft.Column([ft.Text(d.name, size=20), ft.Text(f"{d.kind} · {'Online' if d.online else 'Offline'}"),
                ft.Row([ft.Button(content="Edit", data=d.id, on_click=lambda e: form(e.control.data)),
                        ft.Button(content="Remove", data=d.id, on_click=ask_remove)], wrap=True)]))

    query.on_change = render
    undo_button.on_click = undo
    page.add(ft.SafeArea(expand=True, content=ft.Column([
        ft.Text("Device inventory", size=26), query, summary,
        ft.Row([ft.Button(content="Register", on_click=lambda e: form()), undo_button], wrap=True), listing
    ], scroll=ft.ScrollMode.AUTO, expand=True)))
    render()

if __name__ == "__main__":
    ft.run(main)
