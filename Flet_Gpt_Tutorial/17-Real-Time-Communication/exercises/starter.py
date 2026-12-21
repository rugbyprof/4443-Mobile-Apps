from dataclasses import dataclass

@dataclass(frozen=True)
class InventoryEvent:
    revision: int
    equipment_id: str
    operation: str

# TODO: publish only after the SQLite transaction commits.
# TODO: refresh authoritative inventory after reconnect or revision gap.
# TODO: prevent duplicate subscriptions and stale updates.
