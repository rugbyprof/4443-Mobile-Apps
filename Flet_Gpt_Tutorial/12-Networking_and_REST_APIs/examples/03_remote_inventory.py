import flet as ft
from threading import Lock
from api_client import DeviceAPI, APIError


def main(page: ft.Page):
    page.title = 'Remote Lab Monitor'
    page.scroll = ft.ScrollMode.AUTO
    api = DeviceAPI()
    gate = Lock()
    records = []
    editing = None
    name = ft.TextField(label='Device name', max_length=40)
    kind = ft.Dropdown(label='Type', value='Temperature', options=[
        ft.DropdownOption(key=k, text=k) for k in ('Temperature','Humidity','Light','Battery')])
    online = ft.Checkbox(label='Online', value=True)
    status = ft.Text('Not loaded')
    busy = ft.ProgressBar(visible=False)
    rows = ft.Column()
    heading = ft.Text('Register device', size=20)

    def render():
        rows.controls = [ft.Row(wrap=True, controls=[
            ft.Text(f"{d['name']} — {d['kind']} ({'online' if d['online'] else 'offline'})"),
            ft.Button(content='Edit', data=d['id'], on_click=edit),
            ft.Button(content='Remove', data=d['id'], on_click=ask_remove)
        ]) for d in records] or [ft.Text('No devices')]

    def load():
        records[:] = api.list()
        render()
        status.value = f'{len(records)} devices loaded'

    def perform(action):
        if not gate.acquire(blocking=False):
            return
        try:
            busy.visible = True
            status.value = 'Working…'
            page.update()
            action()
        except APIError as exc:
            status.value = str(exc)
        finally:
            busy.visible = False
            gate.release()
            page.update()

    def clear():
        nonlocal editing
        editing = None
        name.value = ''
        kind.value = 'Temperature'
        online.value = True
        heading.value = 'Register device'

    def edit(e):
        nonlocal editing
        if gate.locked():
            return
        d = next((d for d in records if d['id'] == e.control.data), None)
        if d is None:
            return
        editing = d['id']
        name.value, kind.value, online.value = d['name'], d['kind'], d['online']
        heading.value = 'Edit device'
        page.update()

    def save(e):
        def action():
            value = (name.value or '').strip()
            if not value:
                status.value = 'Device name is required.'
                return
            if editing is None:
                api.create(value, kind.value, online.value)
            else:
                api.update(editing, value, kind.value, online.value)
            clear()
            try:
                load()
            except APIError as exc:
                status.value = f'Saved, but refresh failed: {exc}'
        perform(action)

    def ask_remove(e):
        if gate.locked():
            return
        key = e.control.data
        def confirm(_):
            page.pop_dialog()
            def action():
                api.delete(key)
                if editing == key:
                    clear()
                try:
                    load()
                except APIError as exc:
                    status.value = f'Removed, but refresh failed: {exc}'
            perform(action)
        page.show_dialog(ft.AlertDialog(modal=True, title=ft.Text('Remove device?'),
            content=ft.Text('This removes the record from the server.'), actions=[
                ft.TextButton('Cancel', on_click=lambda _: page.pop_dialog()),
                ft.TextButton('Remove', on_click=confirm)]))

    def cancel(_):
        if not gate.locked():
            clear()
            page.update()

    page.add(ft.Text('Remote Lab Monitor', size=26),
             ft.Button(content='Refresh', on_click=lambda _: perform(load)),
             busy, status, rows, ft.Divider(), heading, name, kind, online,
             ft.Row(wrap=True, controls=[ft.Button(content='Save', on_click=save),
                                       ft.Button(content='Cancel', on_click=cancel)]))
    perform(load)

if __name__ == '__main__':
    ft.run(main)
