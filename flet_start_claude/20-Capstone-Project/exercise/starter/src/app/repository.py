"""
repository.py - the storage contract, and a version kept in memory
==================================================================
The service asks a Repository for notes; it never knows where they're
kept. MemoryRepository and SqliteRepository keep the same promises, and
tests/test_repository.py checks both with ONE set of tests.

When you change the records, change the Protocol, both repositories and
the contract tests together.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Protocol

from .errors import NotFound
from .models import Note


class Repository(Protocol):
    def notes(self) -> list[Note]: ...
    def note(self, note_id: int) -> Note: ...
    def add(self, note: Note) -> Note: ...
    def update(self, note: Note) -> Note: ...
    def delete(self, note_id: int) -> None: ...
    def close(self) -> None: ...


class MemoryRepository:
    def __init__(self):
        self._notes: dict[int, Note] = {}
        self._next_id = 1

    def notes(self) -> list[Note]:
        """Newest first."""
        return sorted(self._notes.values(), key=lambda n: (n.created, n.id), reverse=True)

    def note(self, note_id: int) -> Note:
        try:
            return self._notes[note_id]
        except KeyError:
            raise NotFound(f"There's no note {note_id}") from None

    def add(self, note: Note) -> Note:
        saved = replace(note, id=self._next_id)
        self._next_id += 1
        self._notes[saved.id] = saved
        return saved

    def update(self, note: Note) -> Note:
        self.note(note.id)
        self._notes[note.id] = note
        return note

    def delete(self, note_id: int) -> None:
        self.note(note_id)
        del self._notes[note_id]

    def close(self) -> None:
        pass
