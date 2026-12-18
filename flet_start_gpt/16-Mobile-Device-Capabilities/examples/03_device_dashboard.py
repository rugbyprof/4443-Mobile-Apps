import flet as ft
from device_api import SimulatedDevice, Permission, DeviceError

async def main(page: ft.Page):
    page.title = "Device Lab — simulation"
    device = SimulatedDevice()
    location = ft.Text("No location collected")
    motion = ft.Text("No acceleration collected")
    status = ft.Text("Permission unknown")

    async def permission(e):
        device.permission = Permission.GRANTED if e.control.value else Permission.DENIED
        location.value = "No location collected"
        status.value = f"Simulated permission: {device.permission.value}"
        page.update()

    async def availability(e):
        device.available = e.control.value
        location.value = motion.value = "No current reading"
        status.value = "Simulated hardware available" if device.available else "Unavailable"
        page.update()

    async def locate(e):
        try:
            pos = await device.location()
            location.value = f"{pos.latitude:.4f}, {pos.longitude:.4f} (±{pos.accuracy_m:g} m)"
        except DeviceError as exc:
            location.value = str(exc)
        page.update()

    async def sample(e):
        try:
            a = await device.acceleration()
            motion.value = f"x={a.x:g}, y={a.y:g}, z={a.z:g}; magnitude={a.magnitude:.2f} m/s²"
        except DeviceError as exc:
            motion.value = str(exc)
        page.update()

    page.add(ft.SafeArea(content=ft.Column([
        ft.Text("Device Lab", size=26),
        ft.Text("SIMULATION — no real location or sensor data"),
        ft.Switch(label="Grant simulated location permission", on_change=permission),
        ft.Switch(label="Hardware available", value=True, on_change=availability),
        status, ft.Button(content="Get location", on_click=locate), location,
        ft.Button(content="Sample acceleration", on_click=sample), motion,
    ], scroll=ft.ScrollMode.AUTO, expand=True), expand=True))

ft.run(main)
