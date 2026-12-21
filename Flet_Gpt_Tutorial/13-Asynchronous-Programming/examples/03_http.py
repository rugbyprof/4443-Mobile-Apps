import asyncio
import time
import httpx
from async_api import BASE_URL, SENSORS, reading, snapshot

async def main():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=6) as client:
        start = time.perf_counter()
        for sensor in SENSORS:
            print(sensor, await reading(client, sensor))
        print('Sequential:', time.perf_counter()-start)
        start = time.perf_counter()
        print(await snapshot(client))
        print('Concurrent:', time.perf_counter()-start)

if __name__ == '__main__':
    asyncio.run(main())
