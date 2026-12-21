import asyncio
import time

async def job(name):
    await asyncio.sleep(1)
    return name

async def main():
    start = time.perf_counter()
    for name in 'ABC':
        time.sleep(1)
    print('Blocking:', time.perf_counter() - start)
    start = time.perf_counter()
    for name in 'ABC':
        await job(name)
    print('Sequential async:', time.perf_counter() - start)
    start = time.perf_counter()
    print(await asyncio.gather(*(job(n) for n in 'ABC')))
    print('Concurrent async:', time.perf_counter() - start)

if __name__ == '__main__':
    asyncio.run(main())
