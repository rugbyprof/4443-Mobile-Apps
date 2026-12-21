from dataclasses import dataclass, field
from datetime import datetime
import random

# Immutable configuration, shared safely across instances.
SENSORS = (
    ("Temperature", 23.4, "°C", 18, 30),
    ("Humidity", 48, "%", 30, 70),
    ("Light", 620, "lx", 100, 900),
    ("Battery", 86, "%", 60, 100),
)

def defaults():
    return {name: value for name, value, unit, low, high in SENSORS}

@dataclass
class DashboardState:
    readings: dict[str, float] = field(default_factory=defaults)
    activity: list[str] = field(default_factory=list)
    samples: int = 0

    @property
    def low_battery(self) -> bool:
        return self.readings["Battery"] < 70

    def log(self, message):
        self.activity.insert(0, f"{datetime.now():%H:%M:%S} {message}")
        del self.activity[8:]

    def sample(self, name, rng=None):
        rng = random if rng is None else rng
        for key, _, _, low, high in SENSORS:
            if key == name:
                self.readings[key] = rng.randint(low, high)
                self.samples += 1
                self.log(f"Sampled {key}")
                return
        raise KeyError(name)

    def refresh(self):
        for name, *_ in SENSORS:
            self.sample(name)

    def reset(self):
        self.readings = defaults()
        self.samples = 0
        self.activity.clear()
        self.log("Reset readings")
