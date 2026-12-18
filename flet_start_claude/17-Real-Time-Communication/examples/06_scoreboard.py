"""
Example 06 - PRACTICAL: Multiplayer scoreboard
==============================================
(Start the server first: python server/live_server.py)

A scoreboard for a board game, a quiz night or a pickup game: everyone
opens the app, types the same ROOM CODE, and sees the same scores, live.
Anyone can give anyone points; the server keeps the score.

Everything from this module, in one app:

  * use_room (room_ui.py) keeps the room up to date over a WebSocket,
    and reconnects by itself with back-off (live_link.py).    (Ex. 03-04)
  * The status chip always says Live, Connecting or Reconnecting in N s.
    Offline, the board fades and the buttons switch off.         (Ex. 04)
  * Points show AT ONCE as a guess (italic), and the server's answer
    takes over; a refusal undoes the guess and says why.         (Ex. 05)
  * Requests say what you MEAN ("add 1"), so two people pressing at
    the same moment both count.                                   (Ex. 05)
  * The server sends the WHOLE room each time: a phone that was in a
    tunnel catches up with its next message.                     (Ex. 04)
  * Presence: a green dot for everyone connected right now.
  * Your name is remembered (SharedPreferences, Module 07), and so is
    this device's id: leave, come back with the same name tomorrow, and
    you're the same player, with your score.
  * The list does NOT re-sort itself as scores change. (See Board.)

Run it (open two or three tabs, same room code):
    flet run --web examples/06_scoreboard.py
On your phone (Module 00): flet run --android / --ios examples/06_scoreboard.py.
The Python code runs on your computer either way, so the server can stay
on 127.0.0.1. (A BUILT app is different; see the README.)
"""

import asyncio
import random
import re
import time

import flet as ft
from live_link import SERVER
from room_ui import StatusChip, new_player_id, presence_dot, use_room

CODE_LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"     # no 0/O, 1/I/L: easy to read out loud
PREFS_NAME, PREFS_DEVICE = "scoreboard.name", "scoreboard.device"
MEDALS = {1: ft.Colors.AMBER, 2: ft.Colors.BLUE_GREY_300, 3: ft.Colors.BROWN_300}


def new_room_code() -> str:
    return "".join(random.choice(CODE_LETTERS) for _ in range(4))


def clean_code(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", text.upper())


def player_id_for(device: str, name: str) -> str:
    """The same device + the same name = the same player, even after a reload.
    Two tabs with different names are two players."""
    return f"{device}-{re.sub(r'[^a-z0-9]', '', name.lower())[:12] or 'player'}"


def ago(then: float, now: float) -> str:
    seconds = max(0, int(now - then))
    if seconds < 10:
        return "just now"
    if seconds < 60:
        return f"{seconds} s ago"
    return f"{seconds // 60} min ago"


def ranks(players: list) -> dict:
    """Player id -> place. Equal scores share a place: 10, 7, 7, 3 -> 1, 2, 2, 4."""
    return {p["id"]: 1 + sum(other["score"] > p["score"] for other in players) for p in players}


def waiting_points(pending: dict, player_id: str) -> int:
    return sum(m["points"] for m in pending.values() if m.get("type") == "add" and m.get("player") == player_id)


# --------------------------------------------------------------------------
# Joining
# --------------------------------------------------------------------------


@ft.component
def JoinScreen(saved_name: str, on_join):
    name, set_name = ft.use_state(saved_name)
    code, set_code = ft.use_state("")
    tried, set_tried = ft.use_state(False)

    name_error = "Type your name" if not name.strip() else ("20 characters at most" if len(name) > 20 else None)
    code_error = "3 to 8 letters or digits" if not 3 <= len(code) <= 8 else None

    async def join(e=None):
        set_tried(True)
        if name_error is None and code_error is None:
            await on_join(name.strip(), code)

    return ft.View(
        route="/",
        appbar=ft.AppBar(title=ft.Text("Scoreboard"), bgcolor=ft.Colors.SURFACE_CONTAINER),
        controls=[
            ft.Container(
                padding=ft.Padding.only(top=12),
                content=ft.Column(
                    spacing=16,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Icon(ft.Icons.SCOREBOARD_OUTLINED, size=56, color=ft.Colors.PRIMARY),
                        ft.Text("Everyone types the same room code and sees the same scores.",
                                text_align=ft.TextAlign.CENTER, color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.TextField(label="Your name", value=name, autofocus=not saved_name, max_length=20,
                                     on_change=lambda e: set_name(e.control.value),
                                     error=name_error if tried else None),
                        ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.START,
                            controls=[
                                ft.TextField(label="Room code", value=code, expand=True, autofocus=bool(saved_name),
                                             capitalization=ft.TextCapitalization.CHARACTERS,
                                             on_change=lambda e: set_code(clean_code(e.control.value)),
                                             on_submit=join, error=code_error if tried else None),
                                ft.OutlinedButton("New room", icon=ft.Icons.CASINO_OUTLINED, height=48,
                                                  on_click=lambda e: set_code(new_room_code())),
                            ],
                        ),
                        ft.FilledButton("Join", icon=ft.Icons.LOGIN, on_click=join, height=48),
                        ft.Text(f"Server: {SERVER}", size=12, color=ft.Colors.ON_SURFACE_VARIANT,
                                text_align=ft.TextAlign.CENTER),
                    ],
                ),
            )
        ],
    )


# --------------------------------------------------------------------------
# The board
# --------------------------------------------------------------------------


def player_card(p: dict, place: int, waiting: int, is_you: bool, live: bool, on_add) -> ft.Control:
    guessed = waiting != 0
    medal = MEDALS.get(place) if p["score"] > 0 else None
    return ft.Card(
        content=ft.Container(
            padding=ft.Padding.only(left=12, right=12, top=10, bottom=6),
            content=ft.Column(
                spacing=4,
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text(f"{place}", width=18, color=ft.Colors.ON_SURFACE_VARIANT,
                                    weight=ft.FontWeight.BOLD),
                            ft.Stack(
                                width=40, height=40,
                                controls=[
                                    ft.CircleAvatar(content=ft.Text(p["name"][:1].upper()), bgcolor=p["colour"],
                                                    color=ft.Colors.WHITE, radius=20),
                                    ft.Container(right=0, bottom=0, content=presence_dot(p["online"]),
                                                 border=ft.Border.all(2, ft.Colors.SURFACE), border_radius=7),
                                ],
                            ),
                            ft.Column(
                                spacing=0, expand=True,
                                controls=[
                                    ft.Text(p["name"], theme_style=ft.TextThemeStyle.TITLE_MEDIUM,
                                            max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                                    ft.Text(("you · " if is_you else "") + ("online" if p["online"] else "offline"),
                                            size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                                ],
                            ),
                            *([ft.Icon(ft.Icons.EMOJI_EVENTS, color=medal, size=22)] if medal else []),
                            ft.Text(str(p["score"] + waiting), size=30, width=64, text_align=ft.TextAlign.RIGHT,
                                    italic=guessed, weight=ft.FontWeight.W_400 if guessed else ft.FontWeight.BOLD,
                                    color=ft.Colors.PRIMARY if guessed else None,
                                    tooltip="Sending…" if guessed else None),
                        ]
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.END,
                        spacing=0,
                        controls=[
                            ft.TextButton("−1", on_click=lambda e: on_add(p["id"], -1), disabled=not live),
                            ft.TextButton("+1", on_click=lambda e: on_add(p["id"], 1), disabled=not live),
                            ft.TextButton("+5", on_click=lambda e: on_add(p["id"], 5), disabled=not live),
                        ],
                    ),
                ],
            ),
        )
    )


def use_ticker(every: float) -> int:
    """Re-render every `every` seconds (for "2 min ago" texts)."""
    tick, set_tick = ft.use_state(0)

    async def run():
        while True:
            await asyncio.sleep(every)
            set_tick(lambda n: n + 1)

    ft.use_effect(run, [every])
    return tick


@ft.component
def Board(name: str, code: str, player: str, on_leave):
    page = ft.context.page
    room = use_room("score", code, player, name)
    use_ticker(10)
    clipboard = ft.use_ref(lambda: ft.Clipboard()).current

    def say(text: str):
        page.show_dialog(ft.SnackBar(ft.Text(text), behavior=ft.SnackBarBehavior.FLOATING))

    def show_error():                                 # the server refused a request
        if room.error:
            say(f"{room.error['message']}. Undone.")

    def show_lost():                                  # a reconnect swallowed requests
        if room.lost:
            say(f"Reconnected. {room.lost['count']} change(s) may not have arrived: check the scores.")

    ft.use_effect(show_error, [room.error])
    ft.use_effect(show_lost, [room.lost])

    async def add(target: str, points: int):
        await room.request({"type": "add", "player": target, "points": points})

    def ask_reset(e):
        async def reset(e):
            page.pop_dialog()
            await room.request({"type": "reset"})

        page.show_dialog(ft.AlertDialog(
            title=ft.Text("Reset every score to 0?"),
            content=ft.Text("Everyone in the room sees it at once, and it can't be undone."),
            actions=[ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog()),
                     ft.FilledButton("Reset", on_click=reset)],
        ))

    async def copy_code(e):
        try:
            await clipboard.set(code)
            say(f"Copied {code}. Send it to your friends.")
        except Exception:                             # refused (some browsers, no focus...)
            say(f"The room code is {code}")

    live = room.status.live
    # Players stay in the order they joined; the place number and medal show
    # who's winning. A list that re-sorts itself while you aim at a button
    # makes you tap the wrong person (we did, while testing this).
    players = room.state["players"] if room.state else []
    places = ranks(players)
    online = sum(p["online"] for p in players)
    now = time.time()

    if room.state is None:
        body = [ft.Container(
            padding=40, alignment=ft.Alignment.CENTER,
            content=ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.ProgressRing(),
                ft.Text(room.status.text()),
                ft.Text(room.status.error, size=12, color=ft.Colors.ON_SURFACE_VARIANT,
                        text_align=ft.TextAlign.CENTER),
            ]),
        )]
    else:
        body = [
            ft.Container(
                opacity=1 if live else 0.5,
                content=ft.Column(spacing=4, controls=[
                    player_card(p, places[p["id"]], waiting_points(room.pending, p["id"]), p["id"] == player,
                                live, add)
                    for p in players
                ]),
            ),
            ft.Text("Activity", theme_style=ft.TextThemeStyle.TITLE_SMALL),
            *[
                ft.Row(controls=[
                    ft.Text(entry["text"], size=13, expand=True),
                    ft.Text(ago(entry["at"], now), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ])
                for entry in room.state["log"]
            ],
            *([] if room.state["log"] else [ft.Text("Nothing yet. Give someone a point!",
                                                    color=ft.Colors.ON_SURFACE_VARIANT)]),
        ]

    return ft.View(
        route="/",
        scroll=ft.ScrollMode.AUTO,
        appbar=ft.AppBar(
            leading=ft.IconButton(ft.Icons.LOGOUT, tooltip="Leave the room", on_click=lambda e: on_leave()),
            title=ft.Text(f"Room {code}"),
            bgcolor=ft.Colors.SURFACE_CONTAINER,
            actions=[
                ft.IconButton(ft.Icons.COPY, tooltip="Copy the room code", on_click=copy_code),
                ft.IconButton(ft.Icons.RESTART_ALT, tooltip="Reset scores", on_click=ask_reset, disabled=not live),
            ],
        ),
        controls=[
            ft.Row(controls=[
                ft.Text(f"{online} online · {len(players)} player{'s' * (len(players) != 1)}",
                        color=ft.Colors.ON_SURFACE_VARIANT, expand=True),
                StatusChip(room.status, on_retry=room.retry_now, show_error=False),
            ]),
            *([ft.Text(f"Offline: {room.status.error} Scores may be out of date.", size=12,
                       color=ft.Colors.ERROR)] if room.state and not live else []),
            *body,
        ],
    )


# --------------------------------------------------------------------------
# The app
# --------------------------------------------------------------------------


@ft.component
def App(saved_name: str, device: str, prefs):
    joined, set_joined = ft.use_state(None)            # None, or (name, code)
    last_name, set_last_name = ft.use_state(saved_name)

    async def join(name: str, code: str):
        set_joined((name, code))
        set_last_name(name)
        await prefs.set(PREFS_NAME, name)

    if joined is None:
        return JoinScreen(last_name, join)
    name, code = joined
    return Board(name, code, player_id_for(device, name), lambda: set_joined(None), key=f"{code}/{name}")


async def main(page: ft.Page):
    page.title = "Scoreboard"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.RED)
    prefs = ft.SharedPreferences()
    saved_name = await prefs.get(PREFS_NAME) or ""
    device = await prefs.get(PREFS_DEVICE)
    if not device:
        device = new_player_id()
        await prefs.set(PREFS_DEVICE, device)
    page.render_views(App, saved_name, device, prefs)


if __name__ == "__main__":
    ft.run(main)
