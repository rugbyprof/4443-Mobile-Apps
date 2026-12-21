"""
Example 05 - On/Off Controls: Switch, Checkbox, Chip
====================================================
Each of these holds a bool in .value (Chip: .selected).

Rule of thumb:
  * Switch   - a setting that takes effect IMMEDIATELY ("Wi-Fi on")
  * Checkbox - a choice confirmed LATER, or one of a list ("I agree", "Extra cheese")
  * Chip     - compact on/off tags, good for filters ("Vegetarian", "Open now")

Run it:
    flet run examples/05_toggles.py
"""

import flet as ft


def main(page: ft.Page):
    page.title = "Toggles"
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

    readout = ft.Text(font_family="monospace")

    # ---- Switches: a master switch that enables/disables the others --------
    notifications = ft.Switch(label="Notifications", value=True)
    sound = ft.Checkbox(label="Sound", value=True)
    vibrate = ft.Checkbox(label="Vibrate", value=False)
    # adaptive=True: looks like an iOS switch on iPhone/Mac, Material elsewhere
    dark_mode = ft.Switch(label="Dark mode (adaptive)", value=False, adaptive=True)

    # ---- Tristate checkbox: True, False, or None ("some") --------------------
    select_all = ft.Checkbox(label="Select all (tristate)", tristate=True, value=None)

    # ---- Filter chips: tapping one flips its .selected ----------------------
    chips = [
        ft.Chip(label="Vegetarian", leading=ft.Icon(ft.Icons.ECO)),
        ft.Chip(label="Open now", leading=ft.Icon(ft.Icons.SCHEDULE)),
        ft.Chip(label="Under $10", leading=ft.Icon(ft.Icons.ATTACH_MONEY)),
    ]

    def refresh(e=None):
        # A control's `disabled` property greys it out and ignores taps.
        sound.disabled = not notifications.value
        vibrate.disabled = not notifications.value

        page.theme_mode = ft.ThemeMode.DARK if dark_mode.value else ft.ThemeMode.LIGHT

        filters = [c.label for c in chips if c.selected]
        readout.value = (
            f"notifications.value = {notifications.value}\n"
            f"sound.value         = {sound.value}  (disabled={sound.disabled})\n"
            f"vibrate.value       = {vibrate.value}  (disabled={vibrate.disabled})\n"
            f"dark_mode.value     = {dark_mode.value}\n"
            f"select_all.value    = {select_all.value}\n"
            f"selected chips      = {filters}"
        )
        page.update()

    for control in (notifications, sound, vibrate, dark_mode, select_all):
        control.on_change = refresh
    for chip in chips:
        chip.on_select = refresh

    refresh()

    page.add(
        ft.Text("Settings", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        notifications,
        ft.Container(padding=ft.Padding.only(left=24), content=ft.Column([sound, vibrate])),
        dark_mode,
        ft.Divider(),
        ft.Text("Tristate checkbox", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        select_all,
        ft.Divider(),
        ft.Text("Filter chips", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.Row(wrap=True, controls=chips),
        ft.Divider(),
        ft.Text("Current values", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        readout,
    )


if __name__ == "__main__":
    ft.run(main)
