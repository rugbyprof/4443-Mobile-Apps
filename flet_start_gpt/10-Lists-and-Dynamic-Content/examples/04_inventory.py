import flet as ft
from inventory import seeded, KINDS

def main(page: ft.Page):
    page.title = "Lab Monitor — Device inventory"
    model = seeded()
    editing = None
    query = ft.TextField(label="Search devices", expand=True)
    status = ft.Dropdown(label="Status", value="all", options=[ft.DropdownOption(key=x, text=x.title()) for x in ("all", "online", "offline")], expand=True)
    order = ft.Dropdown(label="Sort", value="name", options=[ft.DropdownOption(key=x, text=x.title()) for x in ("name", "type")], expand=True)
    name = ft.TextField(label="Device name", max_length=40)
    kind = ft.Dropdown(label="Type", value=KINDS[0], options=[ft.DropdownOption(key=x, text=x) for x in KINDS])
    online = ft.Switch(label="Online", value=True)
    message = ft.Text("")
    heading = ft.Text("Register device", size=22)
    summary = ft.Text()
    listing = ft.ListView(expand=True, spacing=8)

    def render(e=None):
        rows = model.select(query.value or "", status.value, order.value)
        summary.value = f"Showing {len(rows)} of {len(model.devices)} devices"
        listing.controls = [card(d) for d in rows]
        if not rows:
            listing.controls = [ft.Text("No devices registered" if not model.devices else "No matching devices")]
        page.update()

    def clear_form():
        nonlocal editing
        editing = None
        name.value = ""
        kind.value = KINDS[0]
        online.value = True
        heading.value = "Register device"
        name.error_text = None

    def save(e):
        try:
            if editing is None:
                model.add(name.value or "", kind.value, online.value)
            else:
                model.edit(editing, name.value or "", kind.value, online.value)
        except ValueError as exc:
            name.error_text = str(exc)
            page.update()
            return
        clear_form()
        message.value = "Saved."
        render()

    def edit(e):
        nonlocal editing
        d = model.devices[e.control.data]
        editing = d.id
        name.value, kind.value, online.value = d.name, d.kind, d.online
        name.error_text = None
        heading.value = "Edit device"
        message.value = ""
        page.update()

    def remove(e):
        key = e.control.data
        model.remove(key)
        if editing == key:
            clear_form()
        message.value = "Device removed."
        render()

    def cancel(e):
        clear_form()
        message.value = ""
        page.update()

    def card(d):
        return ft.Container(padding=12, border_radius=8, border=ft.border.all(1, ft.Colors.OUTLINE),
            content=ft.Column([ft.Text(d.name, size=20), ft.Text(f"{d.kind} · {'Online' if d.online else 'Offline'}"),
                ft.Row([ft.Button(content="Edit", data=d.id, on_click=edit),
                        ft.Button(content="Remove", data=d.id, on_click=remove)], wrap=True)]))

    query.on_change = render
    status.on_change = render
    order.on_change = render
    page.add(ft.SafeArea(expand=True, content=ft.Column([
        ft.Text("Device inventory", size=26), query,
        ft.Row([status, order]), summary,
        ft.Container(content=listing, height=220),
        heading, name, kind, online,
        ft.Row([ft.Button(content="Save", on_click=save), ft.Button(content="Cancel", on_click=cancel)], wrap=True), message
    ], scroll=ft.ScrollMode.AUTO, expand=True)))
    render()

if __name__ == "__main__":
    ft.run(main)
