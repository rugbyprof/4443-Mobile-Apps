from dataclasses import dataclass
from enum import Enum
from typing import Protocol
import math

class Permission(Enum):
    UNKNOWN = "unknown"
    GRANTED = "granted"
    DENIED = "denied"

class DeviceError(Exception):
    pass

@dataclass(frozen=True)
class Position:
    latitude: float
    longitude: float
    accuracy_m: float

    def __post_init__(self):
        if not (-90 <= self.latitude <= 90 and -180 <= self.longitude <= 180
                and math.isfinite(self.accuracy_m) and self.accuracy_m >= 0):
            raise ValueError("Invalid position")

@dataclass(frozen=True)
class Acceleration:
    x: float
    y: float
    z: float

    @property
    def magnitude(self):
        return math.hypot(self.x, self.y, self.z)

class DeviceProvider(Protocol):
    async def location(self) -> Position: ...
    async def acceleration(self) -> Acceleration: ...

class SimulatedDevice:
    """Deterministic fictional readings; never accesses real hardware."""
    def __init__(self):
        self.permission = Permission.UNKNOWN
        self.available = True
        self.index = 0

    async def location(self):
        if not self.available:
            raise DeviceError("Location unavailable")
        if self.permission is not Permission.GRANTED:
            raise DeviceError("Location permission not granted")
        return Position(33.9, -98.5, 12.0)

    async def acceleration(self):
        if not self.available:
            raise DeviceError("Sensor unavailable")
        samples = (Acceleration(0, 0, 9.81), Acceleration(9.81, 0, 0),
                   Acceleration(2, 3, 8))
        sample = samples[self.index % len(samples)]
        self.index += 1
        return sample
