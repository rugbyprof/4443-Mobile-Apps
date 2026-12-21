"""
Example 03 - Environment Info
=============================
A diagnostic screen. It reports where the Python code is running and where
the interface is being displayed. Keep this file handy: when something does
not work, running it is the fastest way to see what Flet thinks is going on.

Try it in several places and compare the output:
    flet run examples/03_environment_info.py
    flet run --web examples/03_environment_info.py
    flet run --android examples/03_environment_info.py

Then resize the window (or rotate the phone) and watch the size update.
"""

import platform
import sys

import flet as ft


def info_row(label: str, value: str) -> ft.Row:
    """One 'label: value' line. A small helper so main() stays readable."""
    return ft.Row(
        [
            ft.Text(f"{label}:", weight=ft.FontWeight.BOLD, width=140),
            ft.Text(value, selectable=True, expand=True),
        ]
    )


def main(page: ft.Page):
    page.title = "Environment Info"
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

    # --- Facts about the *Python side* (your computer) -----------------------
    python_version = sys.version.split()[0]
    python_path = sys.executable  # tells you WHICH Python (venv or system?)
    flet_version = ft.__version__
    computer_os = f"{platform.system()} {platform.release()}"

    # --- Facts about the *client side* (where the UI is drawn) ---------------
    client_platform = page.platform.value if page.platform else "unknown"
    running_in_browser = "yes" if page.web else "no"

    # A Text we will change whenever the page is resized.
    size_text = ft.Text(selectable=True, expand=True)

    def show_size(width, height):
        if width and height:
            size_text.value = f"{width:.0f} x {height:.0f}"
        else:
            size_text.value = "not reported yet"

    def on_resize(e: ft.PageResizeEvent):
        show_size(e.width, e.height)
        page.update()  # send the change to the screen (Module 01 explains when this is needed)

    page.on_resize = on_resize
    show_size(page.width, page.height)

    in_venv = sys.prefix != sys.base_prefix

    page.add(
        ft.Text("Python side", size=22, weight=ft.FontWeight.BOLD),
        info_row("Python", python_version),
        info_row("Interpreter", python_path),
        info_row("Virtual env", "active" if in_venv else "NOT active"),
        info_row("Flet", flet_version),
        info_row("Computer OS", computer_os),
        ft.Divider(),
        ft.Text("Client side", size=22, weight=ft.FontWeight.BOLD),
        info_row("Client platform", client_platform),
        info_row("In a browser", running_in_browser),
        ft.Row(
            [ft.Text("Screen size:", weight=ft.FontWeight.BOLD, width=140), size_text]
        ),
    )

    # Also print to the terminal, so you see it even if the UI fails to load.
    print(f"Python {python_version} at {python_path}")
    print(f"Flet {flet_version}; client platform={client_platform}; web={page.web}")


if __name__ == "__main__":
    ft.run(main)
