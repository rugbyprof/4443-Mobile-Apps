"""
The screens, tapped and typed into with no window (Module 18's AppTester).
These check what a user would SEE; the rules themselves are tested lower down.
"""

import logging

import pytest

from apptest import AppTester
from recall.ui.screens import App


@pytest.fixture
async def app(state, deck):
    state.refresh()
    async with AppTester.start(component=App, args=(state,), views=True) as app:
        yield app


async def test_the_deck_list_says_what_to_study_today(app):
    assert app.find(key="today").value == "3 cards to study"
    assert app.exists(text="Big-O", within=app.find(key="deck-1"))
    assert app.exists(text="3 new · 3 cards")


async def test_a_whole_study_session(app):
    await app.tap(text="Big-O")
    await app.tap(text="Study 3 cards")
    assert app.route == "/decks/1/study"
    assert app.exists(text="Binary search?") and not app.exists(key="answer")

    await app.tap(key="show")
    assert app.find(key="answer").value == "O(log n)"
    await app.tap(text="Again")
    assert app.exists(text="Linear search?") and app.exists(text="3 to go · 1 again")
    for _ in range(3):
        await app.tap(key="show")
        await app.tap(text="Good")
    assert app.exists(text="Session complete")
    await app.tap(text="Back to the deck")
    assert app.route == "/decks/1" and app.exists(text="Nothing to study now")


async def test_adding_cards_keeps_the_dialog_open_for_the_next_one(app, state):
    await app.tap(text="Big-O")
    await app.tap(tooltip="New card")
    await app.enter_text("Bubble sort?", label="Question")
    await app.enter_text("O(n²)", label="Answer")
    await app.tap(text="Add", within=app.dialog)
    assert app.exists(text="1 added. Type the next one, or press Done.", within=app.dialog)
    assert app.find(label="Question").value == ""
    await app.tap(text="Done", within=app.dialog)
    assert app.dialog is None and app.exists(text="Bubble sort?")


async def test_an_empty_answer_is_shown_under_its_field(app):
    await app.tap(text="Big-O")
    await app.tap(tooltip="New card")
    await app.enter_text("Heap sort?", label="Question")
    await app.tap(text="Add", within=app.dialog)
    assert app.error_under("Answer") == "Write the answer"


async def test_editing_and_deleting_a_card(app):
    await app.tap(text="Big-O")
    await app.tap(text="Merge sort?")
    await app.enter_text("O(n log n), always", label="Answer")
    await app.tap(text="Save", within=app.dialog)
    assert app.snack == "Card saved"
    await app.tap(text="Merge sort?")
    assert app.find(label="Answer").value == "O(n log n), always"
    await app.tap(text="Delete", within=app.dialog)
    assert not app.exists(text="Merge sort?")


async def test_a_deck_name_that_is_taken(app, state):
    state.create_deck({"name": "SQL", "description": ""})
    await app.tap(text="Big-O")
    await app.tap(tooltip="Rename deck")
    await app.enter_text("sql", label="Name")
    await app.tap(text="Save", within=app.dialog)
    assert app.error_under("Name") == "You already have a deck called SQL"


async def test_deleting_a_deck_asks_first(app):
    await app.tap(text="Big-O")
    await app.tap(tooltip="Delete deck")
    assert app.exists(text="Its 3 cards and their history will be deleted.", within=app.dialog)
    await app.tap(text="Delete", within=app.dialog)
    assert app.route == "/" and app.snack == "Deleted the deck Big-O"
    assert app.exists(text="No decks yet")


async def test_the_library_lists_decks_and_adds_one(app, library):
    await app.tap(tooltip="Library")
    await app.wait_for(text="SQL basics")
    await app.tap(text="Add", within=app.find(key="library-sql"))
    assert app.snack == "Added SQL basics: 2 cards"
    assert app.exists(text="Added", within=app.find(key="library-sql"))
    await app.back()
    assert app.exists(text="SQL basics")                 # now in the deck list


async def test_the_library_being_down_is_a_screen_with_a_way_out(app, library):
    library.failure = "Can't reach the library at http://library.test. Are you online?"
    await app.tap(tooltip="Library")
    await app.wait_for(text="The library isn't available")
    library.failure = ""
    await app.tap(text="Try again")
    await app.wait_for(text="SQL basics")


async def test_settings_check_what_was_typed_and_the_theme_applies_at_once(app, state):
    await app.tap(tooltip="Settings")
    await app.enter_text("500", label="New cards per deck, per day")
    await app.tap(text="Save")
    assert app.error_under("New cards per deck, per day") == "At most 100 a day"
    await app.choose("dark")
    assert state.settings.theme == "dark" and app.page.theme_mode.value == "dark"


async def test_statistics_after_studying(app, state):
    state.start_study(1)
    state.reveal()
    state.answer(3)
    await app.tap(tooltip="Statistics")
    assert app.exists(text="1", within=app.find(key="streak"))
    assert app.exists(text="1", within=app.find(key="answers-today"))
    assert app.exists(text="—", within=app.find(key="retention"))     # only new cards so far
    assert app.exists(text="0/3", within=app.find(key="learned"))


# --- the whole app, from main(): what a fresh install does ---------------------------------

@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    for name in ("RECALL_STORAGE", "RECALL_DB", "RECALL_SAMPLES", "RECALL_LIBRARY"):
        monkeypatch.delenv(name, raising=False)
    yield tmp_path
    root = logging.getLogger()                       # setup_logging added a file handler: remove it
    for handler in [h for h in root.handlers if getattr(h, "release_log", False)]:
        root.removeHandler(handler)
        handler.close()


@pytest.fixture
def main():
    import main as module                            # src/main.py
    return module.main


async def test_a_fresh_install_has_the_sample_decks_in_sqlite(env, main):
    async with AppTester.start(main) as app:
        assert app.exists(text="Python basics") and app.exists(text="Flet course review")
        assert app.find(key="today").value == "16 cards to study"
        await app.tap(tooltip="About")
        await app.tap(text="Show log", within=app.dialog)
        assert app.exists(containing="first start: added 16 sample cards", within=app.dialog)
    assert (env / "recall.db").is_file()


async def test_a_broken_setting_gets_a_screen_not_a_crash(env, main, monkeypatch):
    monkeypatch.setenv("RECALL_STORAGE", "cloud")
    async with AppTester.start(main) as app:
        assert app.exists(text="Recall can't start")
