from typing import Protocol
from dataclasses import dataclass

@dataclass(frozen=True)
class Equipment:
    id: str
    name: str
    available: int

class EquipmentRepository(Protocol):
    async def list(self) -> list[Equipment]: ...
    # TODO: checkout and return methods

# TODO: memory implementation, service validation, ViewModel, Flet view.
