"""
Example 06 - Updating the Screen
================================
After main() builds the screen, the app changes by MODIFYING the tree:

  * change a PROPERTY of an existing control  (status.value = "Running")
  * change the STRUCTURE of the tree           (log.controls.append(...))

Then the change has to reach the client. Three ways:
  page.update()     - send all pending changes on the page
  control.update()  - send changes for just that control (and its children)
  auto-update       - Flet 1.x sends pending changes automatically when an
                      event handler finishes (and when main() finishes)

Run it:
    flet run examples/06_updating_the_screen.py
"""

import flet as ft


def main(page: ft.Page):
    page.title = "Updating the Screen"
    page.padding = 20

    # Controls we will change later need a NAME (a variable) so handlers
    # can reach them.
    status = ft.Text("Ready", size=32, weight=ft.FontWeight.BOLD)
    log = ft.Column(spacing=2)
    log_count = 0

    # ---- 1. Change a property, then page.update() --------------------------
    def start(e):
        status.value = "Running"
        status.color = ft.Colors.GREEN
        page.update()

    # ---- 2. Change a property, then update only that control ---------------
    def pause(e):
        status.value = "Paused"
        status.color = ft.Colors.ORANGE
        status.update()  # cheaper: sends only this control

    # ---- 3. No update() call: Flet auto-updates when the handler returns ---
    def reset():  # handlers may take no argument if they don't need `e`
        status.value = "Ready"
        status.color = None

    # ---- 4. Change the STRUCTURE: add a new control to the tree ------------
    def add_line(e):
        nonlocal log_count
        log_count += 1
        # e.control is the control that fired the event (the button)
        log.controls.append(ft.Text(f"{log_count}. '{e.control.content}' was clicked"))
        page.update()

    # ---- 5. Remove controls from the tree ----------------------------------
    def clear_log(e):
        log.controls.clear()
        page.update()

    page.add(
        status,
        ft.Row(
            wrap=True,
            controls=[
                # Pass the FUNCTION (start), do not CALL it (start()).
                ft.Button("Start", icon=ft.Icons.PLAY_ARROW, on_click=start),
                ft.Button("Pause", icon=ft.Icons.PAUSE, on_click=pause),
                ft.Button("Reset", icon=ft.Icons.REPLAY, on_click=reset),
            ],
        ),
        ft.Divider(),
        ft.Row(
            controls=[
                ft.Button("Add log line", icon=ft.Icons.ADD, on_click=add_line),
                ft.OutlinedButton("Clear log", on_click=clear_log),
            ]
        ),
        log,
    )


if __name__ == "__main__":
    ft.run(main)
