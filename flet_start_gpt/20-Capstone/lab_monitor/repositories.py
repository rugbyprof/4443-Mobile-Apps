from typing import Protocol
from uuid import uuid4
import httpx
from .models import Device

class Repository(Protocol):
    async def list(self) -> list[Device]: ...
    async def create(self, name: str, kind: str, online: bool) -> Device: ...
    async def remove(self, key: str) -> None: ...

class RemoteRepository:
    def __init__(self, url):
        self.url = url

    async def list(self):
        async with httpx.AsyncClient(base_url=self.url, timeout=5) as client:
            response = await client.get('/devices')
            response.raise_for_status()
            rows = response.json()
            if not isinstance(rows, list):
                raise ValueError('Expected a list')
            return [Device.from_dict(row) for row in rows]

    async def create(self, name, kind, online):
        async with httpx.AsyncClient(base_url=self.url, timeout=5) as client:
            response = await client.post('/devices', json=dict(name=name, kind=kind, online=online))
            response.raise_for_status()
            return Device.from_dict(response.json())

    async def remove(self, key):
        async with httpx.AsyncClient(base_url=self.url, timeout=5) as client:
            response = await client.delete('/devices/' + key)
            response.raise_for_status()

class MemoryRepository:
    def __init__(self, devices=()):
        self.devices = {d.id: d for d in devices}

    async def list(self):
        return list(self.devices.values())

    async def create(self, name, kind, online):
        d = Device(uuid4().hex, name, kind, online)
        self.devices[d.id] = d
        return d

    async def remove(self, key):
        del self.devices[key]
