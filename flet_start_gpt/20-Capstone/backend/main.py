import asyncio
from dataclasses import asdict
from pathlib import Path
import os
from typing import Literal
from fastapi import FastAPI, HTTPException, Response, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field, field_validator
from .repository import Repository

class DeviceInput(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    kind: Literal['Temperature', 'Humidity', 'Light', 'Battery']
    online: bool = True

    @field_validator('name', mode='before')
    @classmethod
    def trim_name(cls, value):
        return value.strip() if isinstance(value, str) else value


def create_app(path=None):
    app = FastAPI(title='Lab Monitor API')
    inventory = Repository(path or os.environ.get("LAB_DB_PATH", "data/server.sqlite3"))

    @app.get('/health')
    def health():
        return {'status': 'ok'}

    @app.get('/devices')
    def list_devices(query: str = '', status: Literal['all', 'online', 'offline'] = 'all'):
        return [asdict(d) for d in inventory.select(query=query, status=status)]

    @app.get('/devices/{key}')
    def get_device(key: str):
        try:
            return asdict(inventory.get(key))
        except KeyError:
            raise HTTPException(404, 'Device not found')

    @app.post('/devices', status_code=201)
    def create_device(body: DeviceInput):
        return asdict(inventory.add(**body.model_dump()))

    @app.put('/devices/{key}')
    def replace_device(key: str, body: DeviceInput):
        try:
            return asdict(inventory.edit(key, **body.model_dump()))
        except KeyError:
            raise HTTPException(404, 'Device not found')

    @app.delete('/devices/{key}', status_code=204)
    def delete_device(key: str):
        try:
            inventory.remove(key)
        except KeyError:
            raise HTTPException(404, 'Device not found')
        return Response(status_code=204)

    @app.get('/slow/{sensor}')
    async def slow(sensor: Literal['temperature', 'humidity', 'light'], delay: float = 1.0):
        if not 0 <= delay <= 5:
            raise HTTPException(422, 'Delay must be between 0 and 5 seconds')
        await asyncio.sleep(delay)
        return {'sensor': sensor, 'value': {'temperature': 23.4, 'humidity': 48, 'light': 620}[sensor]}

    @app.websocket('/live')
    async def live(ws: WebSocket):
        await ws.accept()
        previous = None
        try:
            while True:
                revision = await asyncio.to_thread(inventory.revision)
                if revision != previous:
                    await ws.send_json({'revision': revision})
                    previous = revision
                try:
                    # Receive disconnects promptly; clients need not send data.
                    await asyncio.wait_for(ws.receive_text(), timeout=0.5)
                except asyncio.TimeoutError:
                    pass
        except WebSocketDisconnect:
            pass

    return app

app = create_app()
