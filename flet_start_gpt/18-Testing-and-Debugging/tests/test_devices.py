import pytest
from devices.provider import SimulatedDevice, Permission, DeviceError

@pytest.mark.asyncio
async def test_permission():
    device = SimulatedDevice()
    with pytest.raises(DeviceError):
        await device.location()
    device.permission = Permission.GRANTED
    assert (await device.location()).accuracy_m == 12
    device.permission = Permission.DENIED
    with pytest.raises(DeviceError):
        await device.location()

@pytest.mark.asyncio
async def test_unavailable():
    device = SimulatedDevice()
    device.available = False
    with pytest.raises(DeviceError):
        await device.acceleration()
