import asyncio, os
import flet as ft
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException
from protocol import Latest, backoff

async def main(page: ft.Page):
    page.title = 'Live Lab Monitor'
    state = Latest()
    status = ft.Text('Stopped')
    readings = ft.Column()
    generation = 0
    task = None
    def render():
        readings.controls = [ft.Text(f"{k}: {v['value']} {v['unit']} | {v['timestamp']}")
                             for k,v in state.readings.items()]
        page.update()
    async def listen(token):
        attempt = 0
        while token == generation:
            try:
                async with connect(os.getenv('LAB_WS_URL','ws://127.0.0.1:8000/live'),
                                   open_timeout=5, ping_interval=20, ping_timeout=20) as ws:
                    if token != generation: return
                    status.value = 'Connected — waiting for samples'; render()
                    while token == generation:
                        raw = await asyncio.wait_for(ws.recv(), timeout=15)
                        if token != generation: return
                        if state.accept(raw):
                            attempt = 0
                            status.value = 'Receiving samples (see timestamps)'; render()
            except (OSError, WebSocketException, TimeoutError):
                if token != generation: return
                delay = backoff(attempt); attempt += 1
                status.value = f'Disconnected or idle — readings stale; retry in {delay}s'; render()
                await asyncio.sleep(delay)
    async def start(e):
        nonlocal task, generation
        if task is not None and not task.done(): return
        generation += 1
        task = page.run_task(listen, generation)
    async def stop(e):
        nonlocal generation, task
        generation += 1
        if task is not None: task.cancel()
        task = None
        status.value = 'Stopped — readings stale'; render()
    async def disconnect(e):
        nonlocal generation, task
        generation += 1
        if task is not None: task.cancel()
        task = None
    page.on_disconnect = disconnect
    page.add(ft.SafeArea(content=ft.Column([ft.Text('Live Lab Monitor',size=26),status,
        ft.Row([ft.Button(content='Start',on_click=start),ft.Button(content='Stop',on_click=stop)]),readings],
        scroll=ft.ScrollMode.AUTO)))

ft.run(main)
