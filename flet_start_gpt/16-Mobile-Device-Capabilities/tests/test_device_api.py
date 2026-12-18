import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from device_api import SimulatedDevice, Permission, DeviceError, Position, Acceleration

class DeviceTests(unittest.IsolatedAsyncioTestCase):
    async def test_unknown(self):
        with self.assertRaises(DeviceError):
            await SimulatedDevice().location()

    async def test_grant_and_revoke(self):
        d = SimulatedDevice()
        d.permission = Permission.GRANTED
        self.assertEqual((await d.location()).accuracy_m, 12)
        d.permission = Permission.DENIED
        with self.assertRaises(DeviceError):
            await d.location()

    async def test_unavailable(self):
        d = SimulatedDevice()
        d.available = False
        d.permission = Permission.GRANTED
        for operation in (d.location, d.acceleration):
            with self.assertRaises(DeviceError):
                await operation()

    async def test_samples(self):
        d = SimulatedDevice()
        self.assertNotEqual(await d.acceleration(), await d.acceleration())

    def test_magnitude(self):
        self.assertAlmostEqual(Acceleration(3, 4, 0).magnitude, 5)

    def test_invalid_position(self):
        for args in [(91, 0, 1), (0, 181, 1), (0, 0, -1), (0, 0, float('nan'))]:
            with self.assertRaises(ValueError):
                Position(*args)
