"""The screens, with no window (Module 18's AppTester). Test what a user SEES."""

import logging

import pytest

from apptest import AppTester
from app.ui.screens import App


@pytest.fixture
async def app(state):
    async with AppTester.start(component=App, args=(state,), views=True) as app:
        yield app


async def test_adding_a_note(app):
    await app.tap(tooltip="New note")
    await app.enter_text("Shopping", label="Title")
    await app.tap(text="Save", within=app.dialog)
    assert app.snack == "Added Shopping" and app.exists(text="Shopping")


async def test_a_note_needs_a_title(app):
    await app.tap(tooltip="New note")
    await app.tap(text="Save", within=app.dialog)
    assert app.error_under("Title") == "Give the note a title"


async def test_deleting_asks_first(app, state):
    state.add({"title": "Old", "body": ""})          # changed outside the screen...
    await app.settle()                               # ...so let it redraw first
    await app.tap(text="Old")
    await app.tap(tooltip="Delete")
    await app.tap(text="Delete", within=app.dialog)
    assert app.route == "/" and app.snack == "Deleted Old"


@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    monkeypatch.delenv("APP_STORAGE", raising=False)
    yield tmp_path
    root = logging.getLogger()
    for handler in [h for h in root.handlers if getattr(h, "release_log", False)]:
        root.removeHandler(handler)
        handler.close()


async def test_the_whole_app_starts_from_main(env):
    import main
    async with AppTester.start(main.main) as app:
        assert app.exists(text="No notes yet. Press + to add one.")
    assert (env / "app.db").is_file()
