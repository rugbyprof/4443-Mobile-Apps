"""
Example 03 - Components: the Declarative Style
==============================================
Module 01, Example 06 built the screen ONCE and then CHANGED controls by hand
(status.value = ..., log.controls.append(...)). That is the IMPERATIVE style.

Flet 1.x also has a DECLARATIVE style:
  * A COMPONENT is a function decorated with @ft.component that RETURNS the
    controls for the current state.
  * STATE lives in ft.use_state(). Calling the setter stores the new value
    and Flet RE-RUNS the component to get the new controls, then updates
    only what changed on screen. You never call page.update().

This file rebuilds that example in the declarative style, plus a reusable
component with its own state.

Run it:
    flet run examples/03_components.py
"""

import flet as ft

STATUS_COLORS = {"Ready": None, "Running": ft.Colors.GREEN, "Paused": ft.Colors.ORANGE}


# ---------------------------------------------------------------------------
# A component with PROPS (its parameters) and no state.
# Convention: component names use CapitalisedWords, like classes.
# ---------------------------------------------------------------------------
@ft.component
def StatusText(status: str):
    return ft.Text(status, size=32, weight=ft.FontWeight.BOLD, color=STATUS_COLORS[status])


# ---------------------------------------------------------------------------
# A component with its OWN state. Every place you use it gets a separate copy.
# ---------------------------------------------------------------------------
@ft.component
def Counter(label: str):
    count, set_count = ft.use_state(0)  # (current value, function to change it)

    return ft.Row(
        controls=[
            ft.Text(f"{label}: {count}", size=18, width=140),
            ft.IconButton(ft.Icons.REMOVE, on_click=lambda: set_count(count - 1)),
            ft.IconButton(ft.Icons.ADD, on_click=lambda: set_count(count + 1)),
        ]
    )


# ---------------------------------------------------------------------------
# The root component: the whole screen.
# ---------------------------------------------------------------------------
@ft.component
def App():
    status, set_status = ft.use_state("Ready")
    log, set_log = ft.use_state([])  # a list of strings - DATA, not controls

    def add_line():
        # Make a NEW list. Mutating the old one (log.append) would not tell
        # Flet anything changed, so the screen would not redraw.
        set_log(log + [f"{len(log) + 1}. a line was added"])

    return ft.Column(
        controls=[
            StatusText(status),  # use a component like a control
            ft.Row(
                wrap=True,
                controls=[
                    ft.Button("Start", icon=ft.Icons.PLAY_ARROW, on_click=lambda: set_status("Running")),
                    ft.Button("Pause", icon=ft.Icons.PAUSE, on_click=lambda: set_status("Paused")),
                    ft.Button("Reset", icon=ft.Icons.REPLAY, on_click=lambda: set_status("Ready")),
                ],
            ),
            ft.Divider(),
            ft.Row(
                controls=[
                    ft.Button("Add log line", icon=ft.Icons.ADD, on_click=add_line),
                    ft.OutlinedButton("Clear log", on_click=lambda: set_log([])),
                ]
            ),
            # The log is DESCRIBED from data on every run - no append/clear on
            # controls. It gets its OWN Column: Flet matches components to
            # their state by POSITION, so if these lines sat directly in this
            # list, adding/removing a line would shift the Counters below
            # and they would lose (or swap) their counts.
            ft.Column(spacing=2, controls=[ft.Text(line) for line in log]),
            ft.Divider(),
            ft.Text("Each Counter keeps its own state:", weight=ft.FontWeight.BOLD),
            Counter("Apples"),
            Counter("Oranges"),
        ]
    )


def main(page: ft.Page):
    page.title = "Components"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)  # hand the root component to Flet


if __name__ == "__main__":
    ft.run(main)
