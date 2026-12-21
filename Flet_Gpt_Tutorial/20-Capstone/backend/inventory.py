from dataclasses import dataclass, replace
from uuid import uuid4

KINDS = ("Temperature", "Humidity", "Light", "Battery")

@dataclass(frozen=True)
class Device:
    id: str
    name: str
    kind: str
    online: bool = True

class Inventory:
    def __init__(self):
        self.devices = {}

    def add(self, name, kind, online=True):
        name = name.strip()
        if not name or len(name) > 40 or kind not in KINDS:
            raise ValueError("Enter a name (1–40 characters) and valid type.")
        device = Device(uuid4().hex, name, kind, online)
        self.devices[device.id] = device
        return device

    def edit(self, device_id, name, kind, online):
        name = name.strip()
        if not name or len(name) > 40 or kind not in KINDS:
            raise ValueError("Enter a name (1–40 characters) and valid type.")
        self.devices[device_id] = replace(self.devices[device_id], name=name, kind=kind, online=online)

    def remove(self, device_id):
        del self.devices[device_id]

    def select(self, query="", status="all", sort="name"):
        query = query.strip().casefold()
        rows = [d for d in self.devices.values()
                if query in f"{d.name} {d.kind}".casefold()
                and (status == "all" or (status == "online" and d.online)
                     or (status == "offline" and not d.online))]
        keys = {"name": lambda d: (d.name.casefold(), d.id),
                "type": lambda d: (d.kind, d.name.casefold(), d.id)}
        return sorted(rows, key=keys[sort])

def seeded():
    inventory = Inventory()
    for name, kind, online in [("Lab A", "Temperature", True), ("Lab B", "Humidity", False),
                               ("Window", "Light", True), ("Robot", "Battery", True)]:
        inventory.add(name, kind, online)
    return inventory
