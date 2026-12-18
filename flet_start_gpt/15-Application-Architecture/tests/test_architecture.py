import tempfile
import unittest
from pathlib import Path
import httpx
from lab_monitor.models import Device
from lab_monitor.repositories import MemoryRepository
from lab_monitor.services import InventoryService
from lab_monitor.state import InventoryViewModel

class BrokenRepository(MemoryRepository):
    async def list(self):
        raise httpx.ConnectError('offline')

class Tests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'cache.json'
        self.repo = MemoryRepository([Device('a','Lab A','Light',True)])
        self.vm = InventoryViewModel(InventoryService(self.repo,self.path))

    async def test_refresh(self):
        await self.vm.refresh()
        self.assertTrue(self.vm.live)
        self.assertEqual(len(self.vm.records),1)

    async def test_search(self):
        await self.vm.refresh()
        self.vm.query = 'LAB'
        self.assertEqual(len(self.vm.visible),1)
        self.vm.query = 'missing'
        self.assertEqual(self.vm.visible,[])
        self.assertEqual(len(self.vm.records),1)

    async def test_create_remove(self):
        await self.vm.refresh()
        self.assertTrue(await self.vm.create('New','Battery'))
        key = next(d.id for d in self.vm.records if d.name=='New')
        self.assertTrue(await self.vm.remove(key))
        self.assertEqual(len(self.vm.records),1)

    async def test_validation(self):
        await self.vm.refresh()
        self.assertFalse(await self.vm.create(' ','Light'))
        self.assertEqual(len(self.repo.devices),1)

    async def test_offline(self):
        await self.vm.refresh()
        other = InventoryViewModel(InventoryService(BrokenRepository(),self.path))
        await other.refresh()
        self.assertFalse(other.live)
        self.assertEqual(other.records,self.vm.records)
        self.assertFalse(await other.create('New','Light'))

    async def test_busy(self):
        await self.vm.refresh()
        self.vm.busy = True
        self.assertFalse(await self.vm.remove('a'))
        self.assertIn('a',self.repo.devices)
