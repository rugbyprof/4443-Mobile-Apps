import asyncio
import httpx
import pytest
from lab_monitor.repositories import MemoryRepository
from lab_monitor.services import InventoryService
from lab_monitor.state import InventoryViewModel

@pytest.fixture
def vm(tmp_path):
    return InventoryViewModel(InventoryService(MemoryRepository(), tmp_path / 'cache.json'))

@pytest.mark.asyncio
async def test_create_search(vm):
    await vm.refresh()
    assert await vm.create(' Lab A ', 'Light')
    vm.query = 'lab'
    assert [d.name for d in vm.visible] == ['Lab A']
    vm.query = 'missing'
    assert vm.visible == []
    assert len(vm.records) == 1

@pytest.mark.asyncio
async def test_offline(vm, monkeypatch):
    await vm.refresh()
    await vm.create('Lab A', 'Light')
    async def fail():
        raise httpx.ConnectError('offline')
    monkeypatch.setattr(vm.service.repository, 'list', fail)
    await vm.refresh()
    assert not vm.live
    assert len(vm.records) == 1
    assert not await vm.create('Lab B', 'Light')

@pytest.mark.asyncio
async def test_busy_and_cancel(vm, monkeypatch):
    started = asyncio.Event()
    async def wait():
        started.set()
        await asyncio.Event().wait()
    monkeypatch.setattr(vm.service.repository, 'list', wait)
    task = asyncio.create_task(vm.refresh())
    try:
        await asyncio.wait_for(started.wait(), 2)
        assert vm.busy
        assert not await vm.create('Lab A', 'Light')
    finally:
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    assert not vm.busy
