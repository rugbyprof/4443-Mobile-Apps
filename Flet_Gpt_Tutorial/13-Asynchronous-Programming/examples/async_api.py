import asyncio
import os
import httpx

BASE_URL = os.getenv('LAB_API_URL', 'http://127.0.0.1:8000')
SENSORS = ('temperature', 'humidity', 'light')

async def reading(client, sensor):
    response = await client.get(f'/slow/{sensor}')
    response.raise_for_status()
    return response.json()['value']

async def snapshot(client):
    results = await asyncio.gather(*(reading(client, s) for s in SENSORS), return_exceptions=True)
    return dict(zip(SENSORS, results))

class Latest:
    def __init__(self):
        self.generation = 0
    def begin(self):
        self.generation += 1
        return self.generation
    def current(self, token):
        return token == self.generation
