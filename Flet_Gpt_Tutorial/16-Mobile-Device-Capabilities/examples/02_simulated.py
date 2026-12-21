import asyncio
from device_api import SimulatedDevice, Permission, DeviceError

async def main():
    device = SimulatedDevice()
    try:
        await device.location()
    except DeviceError as exc:
        print(exc)
    device.permission = Permission.GRANTED
    print(await device.location())
    for _ in range(3):
        reading = await device.acceleration()
        print(reading, reading.magnitude)

if __name__ == "__main__":
    asyncio.run(main())
