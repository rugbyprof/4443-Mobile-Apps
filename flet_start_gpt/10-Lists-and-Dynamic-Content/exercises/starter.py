import flet as ft
from dataclasses import dataclass
from uuid import uuid4

@dataclass(frozen=True)
class Equipment:
    id: str
    name: str
    quantity: int


def main(page: ft.Page):
    inventory = {e.id: e for e in [Equipment(uuid4().hex, "ESP32", 5), Equipment(uuid4().hex, "Arduino", 3)]}
    search = ft.TextField(label="Search")
    results = ft.ListView(expand=True)
    # TODO: implement filtered/sorted projection, reusable cards, CRUD,
    # validation, stable IDs, summary and empty states.
    page.add(search, results)

if __name__ == "__main__":
    ft.run(main)
