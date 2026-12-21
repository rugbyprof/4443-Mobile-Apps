import asyncio
from uuid import uuid4
from datetime import datetime, timezone
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

app = FastAPI()

@app.get('/health')
def health():
    return {'status': 'ok'}

@app.websocket('/ws')
async def stream(ws: WebSocket):
    await ws.accept()
    # Each connection has its own simulated stream and sequence.
    # Shared broadcasting is implemented separately below.
    stream_id = uuid4().hex
    seq = 0
    try:
        while True:
            seq += 1
            await ws.send_json({'stream': stream_id, 'seq': seq,
                'sensor': 'temperature', 'value': 20 + seq % 10,
                'unit': 'C', 'timestamp': datetime.now(timezone.utc).isoformat()})
            await asyncio.sleep(1)
    except (WebSocketDisconnect, OSError):
        pass

# One event loop, one process. Bounded queues isolate slow subscribers.
subscribers = set()
stream_id = uuid4().hex
sequence = 0
latest = None
from pydantic import BaseModel, Field
from typing import Literal

class Sample(BaseModel):
    sensor: Literal['temperature', 'humidity', 'light']
    value: float = Field(allow_inf_nan=False)

@app.post('/publish')
async def publish(sample: Sample):
    global sequence, latest
    sequence += 1
    latest = {'stream': stream_id, 'seq': sequence, 'sensor': sample.sensor,
        'value': sample.value, 'unit': {'temperature':'C','humidity':'%','light':'lx'}[sample.sensor],
        'timestamp': datetime.now(timezone.utc).isoformat()}
    for queue in subscribers:
        if queue.full():
            queue.get_nowait()  # drop oldest, not suitable for financial events
        queue.put_nowait(latest)
    return latest

@app.websocket('/live')
async def live(ws: WebSocket):
    await ws.accept()
    queue = asyncio.Queue(maxsize=16)
    subscribers.add(queue)
    if latest is not None:
        queue.put_nowait(latest)
    async def send():
        while True:
            await ws.send_json(await queue.get())
    async def receive():
        while True:
            await ws.receive_text()  # detects disconnect even when idle
    tasks = [asyncio.create_task(send()), asyncio.create_task(receive())]
    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    except asyncio.CancelledError:
        pass
    finally:
        subscribers.discard(queue)
        for task in tasks:
            task.cancel()
        try:
            await asyncio.gather(*tasks, return_exceptions=True)
        except asyncio.CancelledError:
            pass
