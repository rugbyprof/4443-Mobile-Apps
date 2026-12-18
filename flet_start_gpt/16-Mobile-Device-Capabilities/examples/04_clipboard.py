import flet as ft

async def main(page: ft.Page):
    # Clipboard is a client-side service. Requires a compatible Flet version.
    clipboard = ft.Clipboard()
    page.services.append(clipboard)
    status = ft.Text()

    async def copy(e):
        try:
            await clipboard.set("Lab Monitor: simulated device report")
            status.value = "Report copied"
        except Exception:
            status.value = "Clipboard unavailable; select the report manually."
        page.update()

    page.add(ft.Text("Lab Monitor: simulated device report", selectable=True),
             ft.Button(content="Copy report", on_click=copy), status)

ft.run(main)
