from dataclasses import dataclass

@dataclass(frozen=True)
class Inspection:
    equipment_id: str
    note: str
    # TODO: optional position, accuracy, source, timestamp

# TODO: inject a device provider, handle denied permission and unavailable
# hardware, and allow an inspection without collecting location.
