"""
Example 04 - Contract Tests, Temporary Files and Settings
=========================================================
Three pytest tools for code that touches the outside world:

  * A PARAMETRIZED FIXTURE. `any_repo` below has two params, so every
    test that asks for it runs TWICE: once on MemoryRepository, once on
    SqliteRepository. That's Module 15's contract tests, done by pytest.
    Add a third repository to `params` and every promise is checked on
    it too.

  * tmp_path. A fresh, empty folder for this test only (a pathlib.Path),
    deleted by pytest later. Real files, never your real data.

  * monkeypatch. Change an environment variable (or an attribute) for
    one test only; pytest puts it back afterwards, even if the test fails.

The fixture uses `yield` instead of `return`: the code after `yield`
runs when the test is over (here: close the database), pass or fail.
"""

from datetime import datetime
from pathlib import Path

import pytest

from inventory.config import load_config
from inventory.errors import DuplicateSku, StorageError
from inventory.models import CREATE, ISSUE, Item, Movement
from inventory.repository import MemoryRepository
from inventory.service import InventoryService
from inventory.sqlite_repository import SqliteRepository

AT = datetime(2026, 12, 17, 9, 0)
ARDUINO = Item("ELC-101", "Arduino Uno", "Electronics", 8, 4, 2450)


@pytest.fixture(params=["memory", "sqlite"])
def any_repo(request, tmp_path):
    """Every test that uses this runs once per kind of repository."""
    if request.param == "memory":
        yield MemoryRepository()
    else:
        repo = SqliteRepository(tmp_path / "inventory.db")
        yield repo
        repo.close()                       # teardown: runs after the test, pass or fail


# --- the contract: every repository must keep these promises ----------------
def test_get_gives_back_what_add_stored(any_repo):
    any_repo.add(ARDUINO)
    assert any_repo.get("ELC-101") == ARDUINO
    assert any_repo.get("NOP-000") is None


def test_add_refuses_a_used_sku(any_repo):
    any_repo.add(ARDUINO)
    with pytest.raises(DuplicateSku):
        any_repo.add(ARDUINO)


def test_all_is_sorted_by_name_ignoring_case(any_repo):
    for sku, name in [("B-1", "breadboard"), ("A-1", "Zip ties"), ("C-1", "arduino")]:
        any_repo.add(Item(sku, name, "Hardware"))
    assert [i.name for i in any_repo.all()] == ["arduino", "breadboard", "Zip ties"]


def test_record_saves_the_item_and_the_movement_newest_first(any_repo):
    any_repo.add(ARDUINO, Movement("ELC-101", 8, CREATE, "", AT))
    any_repo.record(Item("ELC-101", "Arduino Uno", "Electronics", 5, 4, 2450),
                    Movement("ELC-101", -3, ISSUE, "club", AT))
    moves = any_repo.movements("ELC-101")
    assert [m.change for m in moves] == [-3, 8]
    assert moves[0].at == AT and moves[0].id is not None
    assert any_repo.get("ELC-101").quantity == 5


def test_delete_takes_the_history_with_it(any_repo):
    any_repo.add(ARDUINO, Movement("ELC-101", 8, CREATE, "", AT))
    any_repo.delete("ELC-101")
    assert any_repo.all() == [] and any_repo.movements("ELC-101") == []


# --- only SQLite: survives, and translates its errors ------------------------
def test_sqlite_data_survives_closing_the_file(tmp_path):
    path = tmp_path / "inventory.db"
    first = SqliteRepository(path)
    InventoryService(first).create(ARDUINO)
    first.close()

    second = SqliteRepository(path)
    assert second.get("ELC-101") == ARDUINO
    second.close()


def test_a_sqlite_failure_comes_out_as_storage_error(tmp_path):
    repo = SqliteRepository(tmp_path / "inventory.db")
    repo._conn.execute("PRAGMA query_only = ON")         # reach inside ONLY to break it on purpose
    with pytest.raises(StorageError) as caught:
        repo.add(ARDUINO)
    assert type(caught.value.__cause__).__name__ == "OperationalError"     # the original is kept
    repo.close()


def test_a_file_that_isnt_a_database_is_a_storage_error(tmp_path):
    path = tmp_path / "inventory.db"
    path.write_text("this is not a database")
    with pytest.raises(StorageError, match="Couldn't open"):
        SqliteRepository(path)


# --- settings: monkeypatch the environment -----------------------------------
def test_storage_comes_from_the_environment(monkeypatch):
    monkeypatch.setenv("INVENTORY_STORAGE", " Memory ")
    assert load_config().storage == "memory"


def test_the_database_goes_in_flets_data_folder(monkeypatch, tmp_path):
    monkeypatch.delenv("INVENTORY_DB", raising=False)
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    assert load_config().db_path == Path(tmp_path) / "inventory.db"


def test_an_unknown_storage_is_refused(monkeypatch):
    monkeypatch.setenv("INVENTORY_STORAGE", "excel")
    with pytest.raises(ValueError, match="must be one of"):
        load_config()
