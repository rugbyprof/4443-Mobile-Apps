"""
screen.py - How big is the screen? (shared by this module's examples)
=====================================================================
A component re-renders when its state or an observable it reads changes.
The screen size is neither, so on its own a component never hears about
a resize. This file fixes that the same way Module 07 tracked dark mode:
an observable object that main() keeps up to date.

    from screen import watch_screen

    def main(page):
        screen = watch_screen(page)      # an observable Screen
        page.render(App, screen)

    @ft.component
    def App(screen):
        if screen.size_class == "compact": ...   # re-renders on resize

SIZE CLASSES are named width ranges (Material Design / Android):

    compact     under 600    phones held upright
    medium      600 - 839    big phones sideways, small tablets, split screen
    expanded    840 - 1199   tablets sideways, small laptop windows
    large       1200 and up  desktops, big tablets

All widths are LOGICAL pixels (see Example 01).

The size-class rules are plain Python, so you can test them:
    python examples/screen.py
"""

from dataclasses import dataclass

import flet as ft

# (lowest width, name), smallest first
SIZE_CLASSES = [(0, "compact"), (600, "medium"), (840, "expanded"), (1200, "large")]


def size_class(width: float) -> str:
    """The name of the range `width` falls in."""
    name = SIZE_CLASSES[0][1]
    for lowest, label in SIZE_CLASSES:
        if width >= lowest:
            name = label
    return name


@ft.observable
@dataclass
class Screen:
    width: float = 393
    height: float = 852
    portrait: bool = True
    pixel_ratio: float = 1.0
    safe_top: float = 0      # space taken by a notch / status bar
    safe_bottom: float = 0   # space taken by a gesture bar

    @property
    def size_class(self) -> str:
        return size_class(self.width)

    @property
    def compact(self) -> bool:
        return self.size_class == "compact"


def watch_screen(page: ft.Page) -> Screen:
    """Make a Screen for `page` and keep it up to date."""
    screen = Screen()

    def read_media():
        media = page.media
        if media:
            screen.portrait = media.orientation == ft.Orientation.PORTRAIT
            screen.pixel_ratio = media.device_pixel_ratio
            screen.safe_top = media.padding.top
            screen.safe_bottom = media.padding.bottom

    def resized(e: ft.PageResizeEvent):
        screen.width, screen.height = e.width, e.height

    if page.width and page.height:
        screen.width, screen.height = page.width, page.height
    read_media()
    page.on_resize = resized
    page.on_media_change = lambda e: read_media()
    return screen


if __name__ == "__main__":
    checks = [(0, "compact"), (393, "compact"), (599, "compact"), (600, "medium"),
              (839, "medium"), (840, "expanded"), (1199, "expanded"), (1200, "large"), (2560, "large")]
    passed = 0
    for width, expected in checks:
        ok = size_class(width) == expected
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'}  size_class({width}) == {expected!r}")
    print(f"\n{passed}/{len(checks)} checks passed")
