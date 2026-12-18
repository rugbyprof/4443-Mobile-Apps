"""The view model: Outcomes, the study session and the library, with no page at all."""

from recall.models import AGAIN, GOOD


def test_a_form_reports_every_problem_at_once(state):
    outcome = state.create_deck({"name": "", "description": "x" * 121})
    assert set(outcome.errors) == {"name", "description"}


def test_a_refused_rule_lands_under_its_field(state, deck):
    outcome = state.add_card(deck.id, {"front": "Binary search?", "back": "again"})
    assert outcome.errors == {"front": "This deck already has that question"}


def test_a_change_refreshes_what_the_screens_read(state):
    before = state.revision
    outcome = state.create_deck({"name": "Git", "description": ""})
    assert outcome.ok and outcome.message == "Added the deck Git"
    assert [s.deck.name for s in state.decks] == ["Git"]
    assert state.revision > before


def test_a_study_session_from_start_to_finish(state, deck):
    state.refresh()
    state.start_study(deck.id)
    s = state.session
    assert (s.total, s.remaining, s.card.front, s.revealed) == (3, 3, "Binary search?", False)

    assert not state.answer(GOOD).ok                     # can't answer before seeing the answer
    state.reveal()
    assert [text for _, text in state.choices()] == ["today", "1 day", "1 day", "4 days"]
    state.answer(AGAIN)                                  # forgotten: comes back at the end
    assert state.session.remaining == 3 and state.session.card.front == "Linear search?"

    for _ in range(3):
        state.reveal()
        state.answer(GOOD)
    s = state.session
    assert s.done and (s.answered, s.forgotten) == (4, 1)
    assert state.summary(deck.id).to_study == 0          # the deck list knows


def test_a_card_deleted_during_a_session_is_skipped(state, deck):
    state.start_study(deck.id)
    second = state.cards(deck.id)[1]
    state.delete_card(second.id)
    state.reveal()
    state.answer(GOOD)
    assert state.session.card.front == "Merge sort?"


async def test_the_library_loads_and_a_deck_is_added_once(state, library):
    await state.load_library()
    assert state.library_status == "ready" and [d.name for d in state.library] == ["SQL basics"]
    assert library.urls == ["http://library.test"]       # the default, until Settings has one

    outcome = await state.add_from_library("sql")
    assert outcome.message == "Added SQL basics: 2 cards"
    assert state.library_added == {"sql"} and state.library_busy == ""
    again = await state.add_from_library("sql")
    assert again.errors == {"form": "SQL basics is already in your decks"}


async def test_a_library_failure_is_a_state_not_a_crash(state, library):
    library.failure = "Can't reach the library at http://library.test. Are you online?"
    await state.load_library()
    assert state.library_status == "error" and "Are you online" in state.library_error
    outcome = await state.add_from_library("sql")
    assert not outcome.ok


async def test_the_library_address_from_settings_wins(state, library):
    assert state.save_settings({"new_per_day": "10", "library_url": "https://decks.example.edu/"}).ok
    await state.load_library()
    assert library.urls[-1] == "https://decks.example.edu"
