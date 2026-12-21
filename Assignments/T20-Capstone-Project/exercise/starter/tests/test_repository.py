"""The storage contract, on both repositories (Module 18: contract tests)."""

from datetime import datetime

import pytest

from app.errors import NotFound
from app.models import Note
from app.repository import MemoryRepository
from app.sqlite_repository import SqliteRepository

AT = datetime(2026, 12, 18, 9, 0)


@pytest.fixture(params=["memory", "sqlite"])
def any_repo(request, tmp_path):
    repo = MemoryRepository() if request.param == "memory" else SqliteRepository(tmp_path / "app.db")
    yield repo
    repo.close()


def test_a_saved_note_comes_back_with_an_id(any_repo):
    note = any_repo.add(Note("Title", "Body", AT))
    assert note.id is not None
    assert any_repo.note(note.id) == note


def test_a_missing_note_is_not_found(any_repo):
    with pytest.raises(NotFound):
        any_repo.note(99)
    with pytest.raises(NotFound):
        any_repo.delete(99)


def test_sqlite_keeps_the_notes_after_closing(tmp_path):
    repo = SqliteRepository(tmp_path / "app.db")
    repo.add(Note("Kept", "", AT))
    repo.close()
    again = SqliteRepository(tmp_path / "app.db")
    assert [n.title for n in again.notes()] == ["Kept"]
    again.close()
