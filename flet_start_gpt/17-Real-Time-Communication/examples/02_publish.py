import asyncio, os, random
import httpx

async def main():
    async with httpx.AsyncClient(base_url=os.getenv('LAB_API_URL','http://127.0.0.1:8000'), timeout=5) as client:
        while True:
            for sensor, low, high in [('temperature',18,30),('humidity',30,70),('light',100,900)]:
                response = await client.post('/publish', json={'sensor':sensor,'value':random.randint(low,high)})
                response.raise_for_status()
                print(response.json())
            await asyncio.sleep(2)

if __name__ == '__main__':
    asyncio.run(main())
