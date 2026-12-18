"""
The storage contract: every test runs on BOTH repositories (Module 18, contract tests),
plus what only SQLite does: migrations, and keeping data after it's closed.
"""

import sqlite3
from datetime import date, datetime

import pytest

from recall.errors import DuplicateName, NotFound, StorageError
from recall.models import Card, Deck, Review, Settings
from recall.repository import MemoryRepository
from recall.sqlite_repository import MIGRATIONS, SqliteRepository

AT = datetime(2026, 12, 18, 9, 0)


@pytest.fixture(params=["memory", "sqlite"])
def any_repo(request, tmp_path):
    repo = MemoryRepository() if request.param == "memory" else SqliteRepository(tmp_path / "recall.db")
    yield repo
    repo.close()


def test_ids_are_given_and_decks_come_back_by_name(any_repo):
    b = any_repo.add_deck(Deck("binary trees"))
    a = any_repo.add_deck(Deck("Algorithms", "Sorting"))
    assert a.id and b.id and a.id != b.id
    assert [d.name for d in any_repo.decks()] == ["Algorithms", "binary trees"]
    assert any_repo.deck(a.id) == a


def test_deck_names_are_unique_ignoring_case(any_repo):
    any_repo.add_deck(Deck("SQL"))
    with pytest.raises(DuplicateName):
        any_repo.add_deck(Deck("sql"))
    other = any_repo.add_deck(Deck("Git"))
    with pytest.raises(DuplicateName):
        any_repo.update_deck(Deck("Sql", id=other.id))


def test_missing_things_are_not_found(any_repo):
    with pytest.raises(NotFound):
        any_repo.deck(99)
    with pytest.raises(NotFound):
        any_repo.card(99)
    with pytest.raises(NotFound):
        any_repo.add_card(Card(99, "Q", "A"))
    with pytest.raises(NotFound):
        any_repo.delete_deck(99)


def test_cards_keep_every_field(any_repo):
    deck = any_repo.add_deck(Deck("Big-O"))
    card = any_repo.add_card(Card(deck.id, "Q", "A\nsecond line", date(2026, 12, 20), 3, 2.35, 4, 1))
    assert any_repo.card(card.id) == card
    assert any_repo.cards(deck.id) == [card]


def test_record_answer_saves_the_card_and_the_review(any_repo):
    deck = any_repo.add_deck(Deck("Big-O"))
    card = any_repo.add_card(Card(deck.id, "Q", "A"))
    studied = Card(deck.id, "Q", "A", date(2026, 12, 19), 1, 2.5, 1, 0, card.id)
    any_repo.record_answer(studied, Review(card.id, deck.id, 3, AT, 1, was_new=True))
    assert any_repo.card(card.id) == studied
    [review] = any_repo.reviews(since=AT)
    assert (review.card_id, review.rating, review.was_new, review.at) == (card.id, 3, True, AT)
    assert any_repo.reviews(since=datetime(2026, 12, 18, 9, 1)) == []


def test_deleting_a_deck_deletes_its_cards_and_reviews(any_repo):
    deck = any_repo.add_deck(Deck("Big-O"))
    keep = any_repo.add_deck(Deck("Keep"))
    card = any_repo.add_card(Card(deck.id, "Q", "A"))
    kept = any_repo.add_card(Card(keep.id, "Q", "A"))
    any_repo.record_answer(card, Review(card.id, deck.id, 3, AT, 1))
    any_repo.delete_deck(deck.id)
    assert any_repo.all_cards() == [kept]
    assert any_repo.reviews(since=AT) == []


def test_import_deck_adds_the_deck_and_all_its_cards(any_repo):
    deck = any_repo.import_deck(Deck("SQL", source="sql"), [("Q1", "A1"), ("Q2", "A2")])
    assert deck.source == "sql"
    assert [c.front for c in any_repo.cards(deck.id)] == ["Q1", "Q2"]


def test_import_deck_is_all_or_nothing(any_repo):
    any_repo.add_deck(Deck("SQL"))
    with pytest.raises(DuplicateName):
        any_repo.import_deck(Deck("sql", source="sql"), [("Q1", "A1")])
    assert [d.name for d in any_repo.decks()] == ["SQL"]
    assert any_repo.all_cards() == []


def test_settings_start_with_the_defaults_and_are_kept(any_repo):
    assert any_repo.settings() == Settings()
    any_repo.save_settings(Settings(5, "dark", "https://decks.example.edu"))
    assert any_repo.settings() == Settings(5, "dark", "https://decks.example.edu")


# --- SQLite only ---------------------------------------------------------------------

def test_the_data_is_still_there_after_closing(tmp_path):
    repo = SqliteRepository(tmp_path / "recall.db")
    deck = repo.add_deck(Deck("Big-O"))
    repo.add_card(Card(deck.id, "Q", "A"))
    repo.close()
    again = SqliteRepository(tmp_path / "recall.db")
    assert [c.front for c in again.cards(deck.id)] == ["Q"]
    again.close()


def test_a_version_1_database_is_upgraded_and_keeps_its_data(tmp_path):
    """A phone with 1.0.0's database installs 1.1.0: the settings table is added, nothing is lost."""
    path = tmp_path / "old.db"
    old = sqlite3.connect(path)
    old.executescript(f"BEGIN; {MIGRATIONS[0]} PRAGMA user_version = 1; COMMIT;")
    old.execute("INSERT INTO decks (name) VALUES ('From 1.0.0')")
    old.commit()
    old.close()

    repo = SqliteRepository(path)
    assert repo.schema_version == len(MIGRATIONS)
    assert [d.name for d in repo.decks()] == ["From 1.0.0"]
    assert repo.settings() == Settings()
    repo.close()


def test_a_broken_file_is_a_storage_error(tmp_path):
    path = tmp_path / "recall.db"
    path.write_bytes(b"this is not a database" * 100)
    with pytest.raises(StorageError):
        SqliteRepository(path)
