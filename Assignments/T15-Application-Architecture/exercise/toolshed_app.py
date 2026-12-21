"""
Module 15 Exercise - Tool Shed
==============================
A club lends tools to its members: a drill for a week, a ladder for a
weekend. This file is the COMPOSITION ROOT, the one place that knows
which pieces the app is made of. Everything else is in the toolshed
package next to it; read toolshed/__init__.py first.

Part A (the layers below the screen): A1-A7 are in the toolshed package,
A8 is build() below. Check them with:

    python exercise/check_toolshed.py

Part B (the screens): B1-B4 in toolshed/ui.py. Run the app with:

    flet run exercise/toolshed_app.py
    TOOLSHED_STORAGE=memory flet run exercise/toolshed_app.py      nothing saved
    TOOLSHED_DEMO_CLOCK=0 flet run exercise/toolshed_app.py        the real time only
"""

from __future__ import annotations

import flet as ft

from toolshed.clock import DemoClock
from toolshed.config import load_config
from toolshed.json_repository import JsonFileRepository
from toolshed.repository import MemoryRepository
from toolshed.sample import seed
from toolshed.service import ShedService
from toolshed.state import ShedState
from toolshed.ui import App


def build(environ=None) -> ShedState:
    """TODO A8: plug the layers together from the settings, and return the view model.

        config = load_config(environ)
        the repository:  MemoryRepository() if config.storage is "memory",
                         else JsonFileRepository(config.path)
        the clock:       a DemoClock if config.demo_clock, else none (the real time)
        the service:     ShedService(repo, clock=...)   the demo clock's .now, or leave the default
        sample data:     if config.demo_data and the shed has no tools: seed(repo, service.now())
        return           ShedState(service, demo_clock=the DemoClock or None)

    No Flet page is needed, so the checks can call it with a plain dict.
    """
    raise NotImplementedError("TODO A8: build()")


def main(page: ft.Page):
    page.title = "Tool shed"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.ORANGE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    try:
        state = build()
    except NotImplementedError as e:
        page.add(ft.Text(f"Finish Part A first ({e}).\nCheck it with: python exercise/check_toolshed.py",
                         color=ft.Colors.ERROR))
        return
    page.render_views(App, state)


if __name__ == "__main__":
    ft.run(main)
