import asyncio
from dataclasses import asdict
from .models import Device, KINDS
from .storage import load_cache, save_cache

class InventoryService:
    def __init__(self, repository, cache_path):
        self.repository = repository
        self.cache_path = cache_path

    async def fetch(self):
        return await self.repository.list()

    async def cache(self, rows):
        await asyncio.to_thread(save_cache, self.cache_path, [asdict(d) for d in rows])

    async def cached(self):
        snapshot = await asyncio.to_thread(load_cache, self.cache_path)
        if snapshot is None:
            return None
        return [Device.from_dict(d) for d in snapshot['records']], snapshot['saved_at']

    async def create(self, name, kind):
        name = name.strip()
        if not 1 <= len(name) <= 40 or kind not in KINDS:
            raise ValueError('Enter a name of 1–40 characters and a valid type')
        return await self.repository.create(name, kind, True)

    async def remove(self, key):
        await self.repository.remove(key)
