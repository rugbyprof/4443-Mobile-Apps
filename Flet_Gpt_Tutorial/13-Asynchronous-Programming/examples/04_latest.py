import asyncio
from async_api import Latest

async def main():
    latest = Latest()
    async def search(text, delay):
        token = latest.begin()
        await asyncio.sleep(delay)
        print(text, 'accepted' if latest.current(token) else 'discarded')
    old = asyncio.create_task(search('l', 1))
    await asyncio.sleep(.1)
    new = asyncio.create_task(search('lab', .1))
    await asyncio.gather(old, new)

if __name__ == '__main__':
    asyncio.run(main())
