import asyncio, os
from websockets.asyncio.client import connect

async def main():
    async with connect(os.getenv('LAB_WS_URL', 'ws://127.0.0.1:8000/ws')) as ws:
        for _ in range(5):
            print(await ws.recv())

if __name__ == '__main__':
    asyncio.run(main())
