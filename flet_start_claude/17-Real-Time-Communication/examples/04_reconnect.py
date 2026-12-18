"""
Example 04 - Connections break: show it, reconnect, catch up
============================================================
(Start the server first: python server/live_server.py)

On a phone, a connection that stays open for an hour WILL break: a lift,
a tunnel, Wi-Fi to 4G, the app sent to the background. A live app needs
three things:

  1. SAY SO. The chip at the top always tells the truth: Live, Connecting,
     or Reconnecting in N s. While offline the buttons are disabled: a
     click that silently does nothing is worse than a grey button.
  2. RECONNECT BY ITSELF, waiting a little longer after each failure
     (retry_delay in live_link.py: 0.5 s, 1 s, 2 s ... up to 10 s, with
     some randomness). "Try now" skips the wait.
  3. CATCH UP. On every connection the server's "welcome" carries the
     WHOLE room, so whatever was missed is simply in it. The log shows
     how many versions went by while you were away.

Try it, with two tabs open:
  * "Go offline for 8 s" in one tab, then press +1 a few times in the
    other. (The button closes the connection like a tunnel would.)
  * Stop the server (Ctrl+C) for 10 seconds and start it again. (The
    room starts empty again: everything lived in the server's memory.)
  * Restart the server with --drop 15 to cut connections every ~15 s.

Run it:
    flet run --web examples/04_reconnect.py
"""

import random
import time

import flet as ft
from room_ui import StatusChip, new_player_id, presence_dot, use_room

ROOM = "RECONNECT"


@ft.component
def App():
    me = ft.use_ref(new_player_id).current           # use_ref CALLS a function: one id per session
    name = ft.use_ref(lambda: random.choice(["Ana", "Ben", "Chen", "Dara", "Eli"])).current
    log, set_log = ft.use_state([])                   # newest first
    last_version = ft.use_ref(None)                   # the version we had when the connection broke

    def write(text, colour=None):
        stamp = time.strftime("%H:%M:%S")
        set_log(lambda old: [(stamp, text, colour)] + old[:30])

    def on_message(message):
        if message["type"] == "welcome":
            version = message["state"]["version"]
            write("Connected", ft.Colors.GREEN)
            if last_version.current is None:
                write(f"Welcome: the whole room, version {version}")
            elif version >= last_version.current:
                missed = version - last_version.current
                write(f"Welcome back: version {version}. Missed {missed} change{'s' * (missed != 1)}, "
                      "and the welcome had them all.", ft.Colors.PRIMARY)
            else:
                write(f"Welcome: version {version}, LOWER than before ({last_version.current}). "
                      "The server restarted and forgot everything.", ft.Colors.TERTIARY)
        elif message["type"] == "state":
            last_version.current = message["state"]["version"]
            if message["cause"]:
                write(message["cause"]["text"])

    room = use_room("score", ROOM, me, name, on_message=on_message)

    # Log going offline (not every ping: those only change the latency).
    def phase_changed():
        if room.state is not None:
            last_version.current = room.state["version"]
        if room.status.phase == "waiting":
            write(f"Offline: {room.status.error} Next try in "
                  f"{max(0.0, room.status.retry_at - time.monotonic()):.1f} s", ft.Colors.ERROR)

    ft.use_effect(phase_changed, [room.status.phase, room.status.failures])

    async def add(points):
        if await room.request({"type": "add", "player": me, "points": points}) is None:
            write("Not sent: offline", ft.Colors.ERROR)

    players = room.state["players"] if room.state else []
    live = room.status.live

    return ft.View(
        route="/",
        appbar=ft.AppBar(title=ft.Text("Reconnecting"), bgcolor=ft.Colors.SURFACE_CONTAINER),
        controls=[
            ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    ft.Text(f"{name} · room {ROOM}", color=ft.Colors.ON_SURFACE_VARIANT, expand=True),
                    StatusChip(room.status, on_retry=room.retry_now, show_error=False),
                ],
            ),
            ft.Row(
                wrap=True,
                controls=[
                    ft.FilledButton("+1 for me", icon=ft.Icons.ADD, on_click=lambda e: add(1), disabled=not live),
                    ft.OutlinedButton("Go offline for 8 s", icon=ft.Icons.POWER_OFF, on_click=lambda e: room.drop(8),
                                      disabled=not live),
                ],
            ),
            ft.Container(
                opacity=1 if live else 0.45,            # offline: what you see may be out of date
                content=ft.Column(
                    spacing=4,
                    controls=[
                        ft.Row(controls=[presence_dot(p["online"]), ft.Text(p["name"], expand=True),
                                         ft.Text(str(p["score"]), weight=ft.FontWeight.BOLD)])
                        for p in players
                    ] or [ft.Text("Joining…", color=ft.Colors.ON_SURFACE_VARIANT)],
                ),
            ),
            *([ft.Text("Offline: these scores may be out of date.", size=12, color=ft.Colors.ERROR)]
              if room.state and not live else []),
            ft.Divider(),
            ft.Text("What happened", theme_style=ft.TextThemeStyle.TITLE_SMALL),
            ft.ListView(
                expand=True,
                spacing=4,
                controls=[
                    ft.Row(vertical_alignment=ft.CrossAxisAlignment.START, controls=[
                        ft.Text(stamp, size=12, color=ft.Colors.ON_SURFACE_VARIANT, width=62),
                        ft.Text(text, size=13, color=colour, expand=True),
                    ])
                    for stamp, text, colour in log
                ],
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "Reconnecting"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
