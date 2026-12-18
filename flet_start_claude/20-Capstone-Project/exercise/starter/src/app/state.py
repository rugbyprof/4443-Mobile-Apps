"""
state.py - the view model the screens read (Module 15)
======================================================
Screens read AppState's fields and call its commands. Each command
returns an Outcome: a message for a SnackBar, or errors per field.
No screen calls the service, and no screen has a try/except.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import flet as ft

from .errors import AppError, NotFound, ValidationError
from .models import Note
from .service import NoteService, note_fields


@dataclass(frozen=True)
class Outcome:
    message: str = ""
    errors: dict = field(default_factory=dict)     # field -> message; "form" = not about one field
    value: object = None

    @property
    def ok(self) -> bool:
        return not self.errors


@ft.observable
class AppState:
    def __init__(self, service: NoteService):
        self._service = service
        self.query = ""
        self.notes: tuple = ()
        self.revision = 0
        self.refresh()

    def refresh(self):
        self.notes = tuple(self._service.notes(self.query))
        self.revision += 1

    def search(self, text: str):
        self.query = text
        self.refresh()

    def note(self, note_id: int) -> Note | None:
        try:
            return self._service.note(note_id)
        except NotFound:
            return None

    def add(self, fields: dict) -> Outcome:
        values, errors = note_fields(fields)
        if errors:
            return Outcome(errors=errors)
        return self._run(lambda: self._service.add(**values), lambda n: f"Added {n.title}")

    def edit(self, note_id: int, fields: dict) -> Outcome:
        values, errors = note_fields(fields)
        if errors:
            return Outcome(errors=errors)
        return self._run(lambda: self._service.edit(note_id, **values), lambda n: "Saved")

    def delete(self, note_id: int) -> Outcome:
        return self._run(lambda: self._service.delete(note_id), lambda n: f"Deleted {n.title}")

    def _run(self, action, describe) -> Outcome:
        try:
            result = action()
        except ValidationError as e:
            return Outcome(errors={e.field: e.message})
        except AppError as e:
            return Outcome(errors={"form": e.message})
        self.refresh()
        return Outcome(message=describe(result), value=result)
