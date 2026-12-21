"""
Example 06 - Testing the Screens
================================
apptest.py (next to this folder) runs the WHOLE app inside a test, with
no window: the real components, the Router, the dialogs and SnackBars.
A test then acts like a user:

    await app.tap(text="Arduino Uno")                       find by what's written on it
    await app.tap(tooltip="Delete")                         ...or by its tooltip
    await app.enter_text("50", label="How many are going out?")
    await app.enter_text("board", key="search")             ...or by a key you gave it
    app.texts(), app.snack, app.dialog, app.route, app.error_under("label")

These tests are `async def`: the app runs on the event loop, and every
action waits until the screen has settled. (pytest.ini's
asyncio_mode = auto lets pytest run them; no decorator needed.)

Find controls the way a USER would: by their words, label or tooltip.
When there's nothing to read (a search box), give the control a `key=`;
we added key="search" to inventory/ui/screens.py for this file.

The last test checks a plain function (summary_card) with no app at all:
the cheapest kind of screen test there is.
"""

import pytest

from apptest import AppTester, find_in, texts_in
from inventory.models import Summary
from inventory.ui.components import summary_card
from inventory.ui.screens import App


@pytest.fixture
async def app(state):
    """The real app, on the `state` fixture (3 items, in memory). Fresh for every test."""
    async with AppTester.start(component=App, args=(state,), views=True) as tester:
        yield tester


async def test_the_list_shows_the_totals_and_every_item(app):
    texts = app.texts()
    assert texts[:8] == ["3", "items", "11", "units", "$213.25", "value", "2", "low"]
    assert {"Arduino Uno", "Breadboard", "Safety glasses"} <= set(texts)


async def test_search_narrows_the_list(app):
    await app.enter_text("board", key="search")
    assert app.exists(text="Breadboard")
    assert not app.exists(text="Arduino Uno")


async def test_the_low_box_shows_only_low_items(app):
    await app.tap(tooltip="Show only low items")
    assert not app.exists(text="Arduino Uno")
    assert app.exists(text="Breadboard") and app.exists(text="Safety glasses")


async def test_tapping_an_item_opens_its_screen(app):
    await app.tap(text="Arduino Uno")
    assert app.route == "/items/ELC-101"
    assert app.exists(text="Starting stock")                  # its history


async def test_issuing_too_many_shows_the_error_and_changes_nothing(app, stocked):
    await app.tap(text="Arduino Uno")
    await app.tap(text="Issue")

    await app.enter_text("50", label="How many are going out?")
    await app.tap(text="Issue", within=app.dialog)

    assert app.dialog is not None, "the dialog stays open"
    assert app.error_under("How many are going out?") == "Only 8 in stock"
    assert stocked.item("ELC-101").quantity == 8


async def test_issuing_shows_a_snackbar_and_a_history_row(app):
    await app.tap(text="Arduino Uno")
    await app.tap(text="Issue")
    await app.enter_text("3", label="How many are going out?")
    await app.enter_text("Robotics club", label="Who or what for?")
    await app.tap(text="Issue", within=app.dialog)

    assert app.dialog is None
    assert app.snack == "Issued 3 × Arduino Uno"
    assert app.exists(text="Issued: Robotics club")
    assert app.exists(text="-3")


async def test_a_new_item_shows_every_problem_then_saves(app):
    await app.tap(tooltip="New item")
    await app.enter_text("tls502", label="SKU")
    await app.tap(text="Save", within=app.dialog)

    assert app.error_under("SKU") == "3 letters, a dash and 3 digits"
    assert app.error_under("Name") == "Give the item a name"

    await app.enter_text("TLS-502", label="SKU")
    await app.enter_text("Soldering iron", label="Name")
    await app.tap(text="Electronics", within=app.dialog)       # a category chip fills the field
    await app.tap(text="Save", within=app.dialog)

    assert app.dialog is None
    assert app.snack == "Added TLS-502 · Soldering iron"
    assert app.exists(text="Soldering iron")


async def test_an_item_with_stock_cant_be_deleted_until_it_is_counted_to_zero(app):
    await app.tap(text="Arduino Uno")
    await app.tap(tooltip="Delete")
    await app.tap(text="Delete", within=app.dialog)
    assert app.exists(containing="still has 8", within=app.dialog)

    await app.tap(text="Cancel", within=app.dialog)
    await app.tap(text="Count")
    await app.enter_text("0", label="How many are on the shelf?")
    await app.enter_text("Lent to the lab", label="Why is it different? (required)")
    await app.tap(text="Save count", within=app.dialog)
    await app.tap(tooltip="Delete")
    await app.tap(text="Delete", within=app.dialog)

    assert app.route == "/"
    assert app.snack == "Deleted ELC-101 · Arduino Uno"
    assert not app.exists(text="Arduino Uno")


async def test_back_returns_to_the_list_with_new_totals(app):
    await app.tap(text="Arduino Uno")
    await app.tap(text="Receive")
    await app.enter_text("10", label="How many arrived?")
    await app.tap(text="Receive", within=app.dialog)

    await app.back()

    assert app.route == "/"
    assert app.texts()[2] == "21"                              # units: 11 + 10


async def test_the_real_main_starts_on_memory_storage(monkeypatch):
    # The composition root itself: settings -> repository -> ... -> screens.
    monkeypatch.setenv("INVENTORY_STORAGE", "memory")
    from inventory_app import main

    async with AppTester.start(main) as app:
        assert app.page.title == "Inventory"
        assert app.exists(text="Arduino Uno")                  # the demo data
        assert app.texts()[0] == "11"                          # 11 sample items


def test_summary_card_is_a_plain_function(clock):
    # No app, no async: call the function, look inside what it returns.
    taps = []
    card = summary_card(Summary(items=3, units=11, value_cents=2000, low=2), low_only=False, on_low=taps.append)

    assert texts_in(card) == ["3", "items", "11", "units", "$20.00", "value", "2", "low"]

    find_in(card, tooltip="Show only low items").on_click(None)       # "tap" it by calling its handler
    assert taps == [True]
