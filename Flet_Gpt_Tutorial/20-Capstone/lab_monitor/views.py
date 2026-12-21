import flet as ft
import asyncio
from .live import watch
from .components import device_card
from .models import KINDS

async def mount(page, vm, api_url):
    page.title = 'Lab Monitor'
    status = ft.Text(vm.message)
    search = ft.TextField(label='Search')
    name = ft.TextField(label='Device name')
    kind = ft.Dropdown(label='Type', value=KINDS[0], options=[ft.DropdownOption(key=k, text=k) for k in KINDS])
    rows = ft.ListView(expand=True, spacing=8)
    refresh_button = ft.Button(content='Refresh')
    add_button = ft.Button(content='Register')
    pending = False
    connection = ft.Text("Live updates: starting")

    def render():
        status.value = vm.message
        refresh_button.disabled = pending or vm.busy
        add_button.disabled = pending or vm.busy or not vm.live
        rows.controls = [device_card(d, ask_remove, vm.live and not pending and not vm.busy) for d in vm.visible] or [ft.Text('No matches' if vm.records else 'No records')]
        page.update()

    async def run(operation, *args):
        nonlocal pending
        if pending:
            return False
        pending = True
        status.value = 'Working…'
        refresh_button.disabled = add_button.disabled = True
        page.update()
        try:
            return await operation(*args)
        finally:
            pending = False
            render()

    async def refresh(e):
        await run(vm.refresh)

    async def add(e):
        if await run(vm.create, name.value or '', kind.value):
            name.value = ''
            page.update()

    async def ask_remove(e):
        if pending or not vm.live:
            return
        key = e.control.data
        async def confirm(e):
            page.pop_dialog()
            await run(vm.remove, key)
        page.show_dialog(ft.AlertDialog(modal=True, title=ft.Text('Remove device?'), actions=[ft.TextButton('Cancel', on_click=lambda e: page.pop_dialog()), ft.TextButton('Remove', on_click=confirm)]))

    def changed(e):
        vm.query = search.value or ''
        render()

    search.on_change = changed
    refresh_button.on_click = refresh
    add_button.on_click = add
    page.add(ft.SafeArea(expand=True, content=ft.Column([ft.Text('Lab Monitor', size=26), status, connection, refresh_button, search, name, kind, add_button, rows], expand=True)))
    await run(vm.refresh)

    async def refresh_live():
        while pending:
            await asyncio.sleep(0.1)
        await run(vm.refresh)

    def connection_status(message):
        connection.value = 'Live updates: ' + message
        if message.startswith('Disconnected'):
            vm.live = False
            vm.message = 'Connection lost; displayed records may be stale'
        render()

    task = page.run_task(watch, api_url, refresh_live, connection_status)

    async def disconnect(e):
        task.cancel()

    page.on_disconnect = disconnect
