import asyncio
import httpx
import flet as ft
from async_api import BASE_URL, SENSORS, snapshot

async def main(page: ft.Page):
    page.title = 'Lab Monitor: polling'
    labels = {s: ft.Text(f'{s}: —') for s in SENSORS}
    status = ft.Text('Stopped')
    task = None
    generation = 0
    async def poll(token):
        try:
            async with httpx.AsyncClient(base_url=BASE_URL, timeout=6) as client:
                while token == generation:
                    status.value = 'Refreshing...'
                    page.update()
                    results = await snapshot(client)
                    if token != generation:
                        return
                    failures = 0
                    for sensor, result in results.items():
                        if isinstance(result, BaseException):
                            failures += 1
                            # Preserve the last successful value, visibly mark it stale.
                            labels[sensor].value = labels[sensor].value.removesuffix(' (stale)') + ' (stale)'
                        else:
                            labels[sensor].value = f'{sensor}: {result}'
                    status.value = f'Updated; {failures} failed'
                    page.update()
                    await asyncio.sleep(2)
        except asyncio.CancelledError:
            raise
    async def start(e):
        nonlocal task, generation
        if task is not None and not task.done():
            return
        generation += 1
        task = page.run_task(poll, generation)
        status.value = 'Started'
        page.update()
    async def stop(e):
        nonlocal generation
        generation += 1
        if task is not None:
            task.cancel()
        status.value = 'Stopped'
        page.update()
    async def disconnect(e):
        nonlocal generation
        generation += 1
        if task is not None:
            task.cancel()
    page.on_disconnect = disconnect
    page.add(status, *labels.values(), ft.Row([
        ft.Button(content='Start', on_click=start),
        ft.Button(content='Stop', on_click=stop)]))

if __name__ == '__main__':
    ft.run(main)
