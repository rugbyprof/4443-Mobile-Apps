from dataclasses import dataclass
import flet as ft

@dataclass(frozen=True)
class Device:
    name: str
    device_id: str
    interval: int
    protocol: str


def validate_device(name, device_id, interval, protocol, confirmed):
    # TODO: normalize input, validate all fields and cross-field rule.
    # Return (Device or None, dictionary of errors).
    raise NotImplementedError


def main(page: ft.Page):
    page.scroll = ft.ScrollMode.AUTO
    devices = []
    name = ft.TextField(label="Device name")
    device_id = ft.TextField(label="Device ID")
    interval = ft.TextField(label="Sample interval (seconds)")
    protocol = ft.Dropdown(label="Protocol", options=[ft.DropdownOption(key=k, text=k) for k in ("HTTP", "MQTT")])
    confirmed = ft.Checkbox(label="Confirm registration")
    status = ft.Text("TODO: implement validation and commit")
    # TODO: submit handler, inline errors, duplicate ID check, reset draft,
    # and derived saved count. Never append invalid records.
    page.add(name, device_id, interval, protocol, confirmed, status)

if __name__ == "__main__":
    ft.run(main)
