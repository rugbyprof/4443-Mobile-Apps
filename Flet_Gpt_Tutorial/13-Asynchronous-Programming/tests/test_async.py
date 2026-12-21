import asyncio
import sys
import unittest
from pathlib import Path
import httpx
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples'))
from async_api import snapshot, Latest
from backend.main import create_app

class Tests(unittest.IsolatedAsyncioTestCase):
    async def test_backend(self):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=create_app()), base_url='http://test') as c:
            r = await c.get('/slow/light', params={'delay':0})
            self.assertEqual(r.json()['value'], 620)
            self.assertEqual((await c.get('/slow/light?delay=6')).status_code,422)
            self.assertEqual((await c.get('/devices')).status_code,200)
    async def test_partial_failure(self):
        async def handler(req):
            return httpx.Response(503) if req.url.path.endswith('light') else httpx.Response(200,json={'value':42})
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler),base_url='http://test') as c:
            result=await snapshot(c)
            self.assertEqual(result['humidity'],42)
            self.assertIsInstance(result['light'],httpx.HTTPStatusError)
    async def test_concurrent(self):
        entered=0
        ready=asyncio.Event()
        async def handler(req):
            nonlocal entered
            entered+=1
            if entered==3: ready.set()
            await ready.wait()
            return httpx.Response(200,json={'value':1})
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler),base_url='http://test') as c:
            self.assertEqual(len(await asyncio.wait_for(snapshot(c),2)),3)
    async def test_cancellation(self):
        async def handler(req):
            await asyncio.sleep(60)
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler),base_url='http://test') as c:
            task=asyncio.create_task(snapshot(c))
            await asyncio.sleep(0)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError): await task
    def test_latest(self):
        latest=Latest(); old=latest.begin(); new=latest.begin()
        self.assertFalse(latest.current(old)); self.assertTrue(latest.current(new))
