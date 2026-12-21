import os
import httpx
import flet as ft
from storage import DATA, load_cache, save_cache

URL = os.environ.get('LAB_API_URL', 'http://127.0.0.1:8000')

def main(page: ft.Page):
    path = DATA / 'inventory.json'
    status = ft.Text('Not refreshed')
    rows = ft.Column([])
    def render(snapshot, label):
        status.value = label
        records = snapshot['records'] if snapshot else []
        rows.controls = [ft.Text(f"{d['name']} — {d['kind']}") for d in records] or [ft.Text('No records to display')]
        page.update()
    async def refresh(e):
        button.disabled = True
        status.value = 'Loading…'
        page.update()
        try:
            async with httpx.AsyncClient(base_url=URL, timeout=5) as client:
                response = await client.get('/devices')
                response.raise_for_status()
                records = response.json()
            if not isinstance(records, list) or not all(isinstance(d, dict) and all(isinstance(d.get(k), str) for k in ('id','name','kind')) and isinstance(d.get('online'), bool) for d in records):
                raise ValueError('Invalid records')
            try:
                save_cache(path, records)
                label = 'Live — cache saved'
            except OSError:
                label = 'Live — cache write failed'
            render({'records': records}, label)
        except (httpx.HTTPError, ValueError):
            try:
                snapshot = load_cache(path)
            except OSError:
                snapshot = None
            render(snapshot, 'Offline — cached at ' + snapshot['saved_at'] if snapshot else 'Unavailable — no usable cache')
        finally:
            button.disabled = False
            page.update()
    button = ft.Button(content='Refresh', on_click=refresh)
    page.scroll = ft.ScrollMode.AUTO
    page.add(ft.Text('Lab Monitor', size=26), button, status, rows)
    try:
        snapshot = load_cache(path)
    except OSError:
        snapshot = None
    render(snapshot, 'Cached — saved at ' + snapshot['saved_at'] if snapshot else 'No cache — refresh to load')

if __name__ == '__main__':
    ft.run(main)
