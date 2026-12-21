from dataclasses import asdict
from threading import Lock
from typing import Literal
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field, field_validator
from .inventory import seeded

class DeviceInput(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    kind: Literal['Temperature', 'Humidity', 'Light', 'Battery']
    online: bool = True

    @field_validator('name', mode='before')
    @classmethod
    def trim_name(cls, value):
        return value.strip() if isinstance(value, str) else value


def create_app():
    app = FastAPI(title='Lab Monitor API')
    inventory = seeded()
    lock = Lock()

    @app.get('/health')
    def health():
        return {'status': 'ok'}

    @app.get('/devices')
    def list_devices(query: str = '', status: Literal['all', 'online', 'offline'] = 'all'):
        with lock:
            return [asdict(d) for d in inventory.select(query=query, status=status)]

    @app.get('/devices/{key}')
    def get_device(key: str):
        with lock:
            if key not in inventory.devices:
                raise HTTPException(404, 'Device not found')
            return asdict(inventory.devices[key])

    @app.post('/devices', status_code=201)
    def create_device(body: DeviceInput):
        with lock:
            return asdict(inventory.add(**body.model_dump()))

    @app.put('/devices/{key}')
    def replace_device(key: str, body: DeviceInput):
        with lock:
            if key not in inventory.devices:
                raise HTTPException(404, 'Device not found')
            inventory.edit(key, **body.model_dump())
            return asdict(inventory.devices[key])

    @app.delete('/devices/{key}', status_code=204)
    def delete_device(key: str):
        with lock:
            if key not in inventory.devices:
                raise HTTPException(404, 'Device not found')
            inventory.remove(key)
        return Response(status_code=204)

    return app

app = create_app()
