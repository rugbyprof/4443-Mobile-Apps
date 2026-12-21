"""
Tests to run BEFORE every build (python -m pytest, from this folder).

A build takes minutes and a phone to try; these take a second. They
check the release itself, not the inventory rules (Module 18 did those):

    the project is complete:  version, build number, entry point, icon
    the built app will start: the real main() on memory storage
    it can't-start politely:  a broken setting gives a screen, not a crash
    it leaves a trail:        stock changes go into the log file

tests/ is outside src/, so none of this goes into the app.
"""

import logging
import re
import struct
import sys
from pathlib import Path

import pytest

from apptest import AppTester

try:
    import tomllib                                  # Python 3.11+
except ImportError:                                 # Python 3.10: flet-cli installs tomli
    import tomli as tomllib

PROJECT = Path(__file__).resolve().parent.parent
PYPROJECT = tomllib.loads((PROJECT / "pyproject.toml").read_text(encoding="utf-8"))


# --- The project --------------------------------------------------------------------------

def test_the_version_is_major_minor_patch():
    assert re.fullmatch(r"\d+\.\d+\.\d+", PYPROJECT["project"]["version"])


def test_the_build_number_is_a_positive_whole_number():
    build = PYPROJECT["tool"]["flet"]["build_number"]
    assert isinstance(build, int) and build >= 1


def test_flet_is_pinned():
    assert "flet==1.1.4" in PYPROJECT["project"]["dependencies"]


def test_the_entry_point_and_icon_are_in_the_app_folder():
    app = PROJECT / PYPROJECT["tool"]["flet"]["app"]["path"]
    assert (app / "main.py").is_file()
    icon = (app / "assets" / "icon.png").read_bytes()
    width, height = struct.unpack(">II", icon[16:24])            # a PNG's size is in its header
    assert icon[:8] == b"\x89PNG\r\n\x1a\n" and width == height >= 1024


# --- The app starts -----------------------------------------------------------------------

@pytest.fixture
def env(monkeypatch, tmp_path):
    """What a fresh install looks like: an empty data folder."""
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    monkeypatch.delenv("INVENTORY_STORAGE", raising=False)
    yield tmp_path
    root = logging.getLogger()                       # setup_logging added a file handler: remove it
    for handler in [h for h in root.handlers if getattr(h, "release_log", False)]:
        root.removeHandler(handler)
        handler.close()


@pytest.fixture
def main():
    import main as module                            # src/main.py
    return module.main


async def test_a_fresh_install_starts_with_the_sample_items_in_sqlite(env, main):
    async with AppTester.start(main) as app:
        assert app.page.title == "Inventory"
        assert app.exists(text="Arduino Uno")
    assert (env / "inventory.db").is_file()          # in the data folder, where a phone keeps it


async def test_the_about_sheet_shows_the_version_and_the_log(env, main):
    async with AppTester.start(main) as app:
        await app.tap(tooltip="About")
        assert app.exists(text="About Inventory", within=app.dialog)
        await app.tap(text="Show log", within=app.dialog)
        assert app.exists(containing="added the sample items", within=app.dialog)


async def test_stock_changes_are_logged(env, main):
    async with AppTester.start(main) as app:
        await app.tap(text="Arduino Uno")
        await app.tap(text="Issue")
        await app.enter_text("2", label="How many are going out?")
        await app.tap(text="Issue", within=app.dialog)
    log = (env / "app.log").read_text(encoding="utf-8")
    assert "issue ELC-101 -2" in log


async def test_a_broken_setting_gets_a_screen_not_a_crash(env, main, monkeypatch):
    monkeypatch.setenv("INVENTORY_STORAGE", "cloud")
    async with AppTester.start(main) as app:
        assert app.exists(text="Inventory can't start")
        assert app.exists(containing="INVENTORY_STORAGE must be one of")
    assert "can't start" in (env / "app.log").read_text(encoding="utf-8")
