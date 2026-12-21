"""repository.py - keeps classes and bookings in memory, in the order they were added."""

from __future__ import annotations

from .models import Booking, GymClass, same_member


class MemoryRepository:
    def __init__(self):
        self._classes: dict[str, GymClass] = {}
        self._bookings: list[Booking] = []

    # classes
    def add_class(self, gym_class: GymClass) -> None:
        self._classes[gym_class.id] = gym_class

    def get_class(self, class_id: str) -> GymClass | None:
        return self._classes.get(class_id)

    def all_classes(self) -> list[GymClass]:
        return list(self._classes.values())

    # bookings
    def add_booking(self, booking: Booking) -> None:
        self._bookings.append(booking)

    def bookings_for(self, class_id: str) -> list[Booking]:
        return [b for b in self._bookings if b.class_id == class_id]

    def bookings_of(self, member: str) -> list[Booking]:
        return [b for b in self._bookings if same_member(b.member, member)]

    def replace_booking(self, booking: Booking) -> None:
        """Swap in a changed copy of a booking (same class, same member)."""
        for i, b in enumerate(self._bookings):
            if b.class_id == booking.class_id and same_member(b.member, booking.member):
                self._bookings[i] = booking
                return

    def remove_booking(self, booking: Booking) -> None:
        self._bookings.remove(booking)
