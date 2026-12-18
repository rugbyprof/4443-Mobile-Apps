"""
Example 04 - SnackBars, Banners and Badges
==========================================
Not every message deserves a dialog. Pick the quietest one that works:

    Tooltip     a label for an icon, on hover or long-press
    Badge       "there are N new things", on an icon
    SnackBar    "that worked": a short note at the bottom, gone in a
                few seconds, at most ONE action (often Undo)
    Banner      "something is wrong until you act": stays at the top
                until the condition is fixed or dismissed
    Dialog      "decide now": blocks everything (Examples 01-03)

SnackBar
    page.show_dialog(ft.SnackBar(ft.Text("Saved")))
    action="Undo", on_action=...     one short verb
    duration=...                     milliseconds (default 4000)
    behavior=FLOATING                floats above the bottom, with margins
    show_close_icon=True             a ✕ to close it early
  Only ONE SnackBar shows at a time: showing a new one replaces the one
  on screen. Try "Three in a row": you only see the last. So never put
  the only copy of something important in a SnackBar.

Banner
  A Banner is a dialog control too: show it with page.show_dialog, or
  (here) with use_dialog while the app is offline. It pushes the page
  down instead of covering it, and stays until you close it.

Run it:
    flet run examples/04_snackbars_and_banners.py
"""

import asyncio

import flet as ft


@ft.component
def App():
    page = ft.context.page
    offline, set_offline = ft.use_state(False)
    banner_hidden, set_banner_hidden = ft.use_state(False)
    retrying, set_retrying = ft.use_state(False)
    pending, set_pending = ft.use_state(0)       # changes saved while offline
    unread, set_unread = ft.use_state(3)
    archived, set_archived = ft.use_state(False)

    def snack(text, **kwargs):
        page.show_dialog(ft.SnackBar(ft.Text(text), **kwargs))

    # ---- SnackBars --------------------------------------------------------
    def save():
        if offline:
            set_pending(lambda n: n + 1)
            snack("Saved on this device. It will sync when you're back online.")
        else:
            snack("Saved")

    def archive():
        set_archived(True)
        snack("Task archived", action="Undo", on_action=lambda e: (set_archived(False), snack("Restored")))

    def three():
        for word in ("one", "two", "three"):
            snack(f"SnackBar {word}")

    # ---- the Banner: shown while offline, unless dismissed ------------------
    async def retry():
        set_retrying(True)
        await asyncio.sleep(1.5)           # pretend to reconnect
        set_retrying(False)
        set_offline(False)
        if pending:
            snack(f"Back online. {pending} change{'s' if pending != 1 else ''} synced.")
            set_pending(0)
        else:
            snack("Back online.")

    def go_offline(value):
        set_offline(value)
        set_banner_hidden(False)

    ft.use_dialog(
        ft.Banner(
            leading=ft.Icon(ft.Icons.SYNC if retrying else ft.Icons.CLOUD_OFF),
            content=ft.Text(
                "Reconnecting…" if retrying
                else f"You're offline. {pending} change{'s' if pending != 1 else ''} waiting to sync." if pending
                else "You're offline. Changes will sync when you reconnect."
            ),
            actions=[
                ft.TextButton("Dismiss", on_click=lambda: set_banner_hidden(True)),
                ft.TextButton("Retry", disabled=retrying, on_click=retry),
            ],
            on_dismiss=lambda e: set_banner_hidden(True),
        )
        if offline and not banner_hidden
        else None
    )

    def bell():
        icon = ft.Icon(ft.Icons.NOTIFICATIONS_OUTLINED, badge=ft.Badge(label=str(unread), label_visible=unread > 0) if unread else None)
        return ft.IconButton(icon=icon, tooltip=f"{unread} unread" if unread else "No new notifications", on_click=read_all)

    def read_all():
        if unread:
            snack(f"Marked {unread} notification{'s' if unread != 1 else ''} as read")
        set_unread(0)

    def section(title, *controls):
        return ft.Column(
            spacing=8,
            controls=[ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_SMALL, color=ft.Colors.PRIMARY), *controls],
        )

    return ft.View(
        route="/",
        scroll=ft.ScrollMode.AUTO,
        spacing=24,
        appbar=ft.AppBar(
            title=ft.Text("Feedback"),
            center_title=False,
            actions=[bell(), ft.Container(width=8)],
        ),
        controls=[
            section(
                "SnackBars",
                ft.Row(
                    wrap=True,
                    controls=[
                        ft.FilledTonalButton("Save", icon=ft.Icons.SAVE_OUTLINED, on_click=save),
                        ft.FilledTonalButton("Archive", icon=ft.Icons.ARCHIVE_OUTLINED, on_click=archive, disabled=archived),
                        ft.FilledTonalButton(
                            "Floating, with ✕",
                            on_click=lambda: snack("I float, and you can close me", behavior=ft.SnackBarBehavior.FLOATING, show_close_icon=True),
                        ),
                        ft.FilledTonalButton("Ten seconds", on_click=lambda: snack("I stay for ten seconds", duration=10_000, show_close_icon=True)),
                        ft.FilledTonalButton("Three in a row", on_click=three),
                    ],
                ),
                ft.Text("Archived" if archived else "Not archived", color=ft.Colors.ON_SURFACE_VARIANT),
            ),
            section(
                "Banner",
                ft.Switch(label="Offline", value=offline, on_change=lambda e: go_offline(e.control.value)),
                ft.Text("Go offline, then press Save a few times, then Retry.", color=ft.Colors.ON_SURFACE_VARIANT),
                ft.TextButton("Show the banner again", visible=offline and banner_hidden, on_click=lambda: set_banner_hidden(False)),
            ),
            section(
                "Badge and tooltips",
                ft.Row(
                    controls=[
                        ft.FilledTonalButton("Something happened", icon=ft.Icons.ADD_ALERT_OUTLINED, on_click=lambda: set_unread(unread + 1)),
                        ft.IconButton(ft.Icons.HELP_OUTLINE, tooltip="Tooltips label icons. Hover, or long-press on a phone."),
                    ]
                ),
                ft.Text("The bell in the app bar shows the count. Tap it to mark them read.", color=ft.Colors.ON_SURFACE_VARIANT),
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "SnackBars, banners and badges"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_PURPLE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
