"""
08_logging.py - The Inventory App, Telling You What It's Doing
==============================================================
print() is fine for a quick look, but you delete it again and it can't
be turned up or down. `logging` stays in the code and is quiet until you
ask. The inventory package already logs (Module 18 added these lines):

    inventory/service.py   log.info   every change to the stock, every refusal
    inventory/state.py     log.debug  every command the screens run

Each module makes its own logger with  log = logging.getLogger(__name__),
so a line says WHERE it came from ("inventory.service"). This file
decides what gets shown and where. Only the app's entry point should do
that: a library just logs.

Try it (from the module folder):

    flet run examples/08_logging.py                          app INFO, Flet WARNING
    LOG_LEVEL=DEBUG flet run examples/08_logging.py          + the view model's lines
    LOG_FILE=inventory.log flet run examples/08_logging.py   also into a file
    flet run -v examples/08_logging.py                       + Flet's own logging (-vv: all of it)

Then issue too many Arduinos, receive some, delete something. Watch the
terminal you started it from:

    10:41:07 INFO    inventory.service  refused: issue 50 of ELC-101, only 8 in stock
    10:41:12 INFO    inventory.service  issue ELC-101 -3 -> 5 (Robotics club)

If an event handler raises, Flet logs it at ERROR, with the traceback, on
its "flet" logger: it shows up here even at the default levels.
"""

import logging
import os

import flet as ft

from inventory.config import load_config
from inventory_app import build_state
from inventory.ui.screens import App

# Flet's own loggers (Flet 1.1). `flet run -v` asks for more by setting FLET_LOG_LEVEL.
FLET_LOGGERS = ("flet", "flet_components", "flet_controls", "flet_object_patch", "flet_transport")


def configure_logging() -> None:
    level = os.getenv("LOG_LEVEL", "INFO").upper()
    handlers: list[logging.Handler] = [logging.StreamHandler()]          # the terminal (stderr)
    if log_file := os.getenv("LOG_FILE"):
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))

    logging.basicConfig(
        level=logging.WARNING,                     # everyone else's libraries: only problems
        format="%(asctime)s %(levelname)-7s %(name)s  %(message)s",
        datefmt="%H:%M:%S",
        handlers=handlers,
        force=True,                                # replace any setup done before us
    )
    logging.getLogger("inventory").setLevel(level)       # ours: inventory.service, inventory.state...
    flet_level = os.getenv("FLET_LOG_LEVEL", "WARNING").upper()
    for name in FLET_LOGGERS:
        logging.getLogger(name).setLevel(flet_level)

    logging.getLogger("inventory.app").info("logging: app %s, Flet %s", level, flet_level)


def main(page: ft.Page):
    page.title = "Inventory (logging)"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE_GREY)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App, build_state(load_config()))


if __name__ == "__main__":
    configure_logging()
    ft.run(main)
