from dataclasses import dataclass

DEVICES = {"temperature": "Temperature", "humidity": "Humidity", "light": "Light", "battery": "Battery"}

@dataclass(frozen=True)
class Route:
    screen: str
    device: str | None = None


def resolve(path: str) -> Route:
    if path in ("/", "/activity", "/settings"):
        return Route({"/": "dashboard", "/activity": "activity", "/settings": "settings"}[path])
    parts = path.split("/")
    if len(parts) == 3 and parts[:2] == ["", "device"] and parts[2] in DEVICES:
        return Route("device", parts[2])
    return Route("not_found")


def stack_for(path: str) -> list[str]:
    return ["/"] if path == "/" else ["/", path]
