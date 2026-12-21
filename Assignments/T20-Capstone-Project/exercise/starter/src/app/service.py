"""
service.py - your app's rules (STARTER: two rules, to show where yours go)
=========================================================================
    * a note needs a title of 1-60 characters (spaces cleaned)
    * search finds every word in the title or the body

Every rule of your app lives here, takes a Repository and a clock, and
raises an AppError when it says no. Test each rule here, with a fake
clock and a MemoryRepository (tests/test_service.py).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import Callable

from .errors import ValidationError
from .models import Note
from .repository import Repository

TITLE_MAX = 60
BODY_MAX = 2000


def clean(text) -> str:
    return " ".join(str(text or "").split())


def note_fields(fields: dict) -> tuple[dict, dict]:
    """{'title', 'body'} -> (values, errors), every problem at once (Module 06)."""
    title, body = clean(fields.get("title")), str(fields.get("body") or "").strip()
    errors = {}
    if not title:
        errors["title"] = "Give the note a title"
    elif len(title) > TITLE_MAX:
        errors["title"] = f"At most {TITLE_MAX} characters ({len(title)} now)"
    if len(body) > BODY_MAX:
        errors["body"] = f"At most {BODY_MAX} characters ({len(body)} now)"
    return {"title": title, "body": body}, errors


class NoteService:
    def __init__(self, repo: Repository, clock: Callable[[], datetime] = datetime.now):
        self._repo = repo
        self._clock = clock

    def notes(self, query: str = "") -> list[Note]:
        words = query.casefold().split()
        return [n for n in self._repo.notes() if all(w in f"{n.title} {n.body}".casefold() for w in words)]

    def note(self, note_id: int) -> Note:
        return self._repo.note(note_id)

    def add(self, title: str, body: str = "") -> Note:
        values = self._checked(title, body)
        return self._repo.add(Note(created=self._clock().replace(microsecond=0), **values))

    def edit(self, note_id: int, title: str, body: str = "") -> Note:
        values = self._checked(title, body)
        return self._repo.update(replace(self._repo.note(note_id), **values))

    def delete(self, note_id: int) -> Note:
        note = self._repo.note(note_id)
        self._repo.delete(note_id)
        return note

    @staticmethod
    def _checked(title, body) -> dict:
        values, errors = note_fields({"title": title, "body": body})
        if errors:
            field, message = next(iter(errors.items()))
            raise ValidationError(field, message)
        return values
