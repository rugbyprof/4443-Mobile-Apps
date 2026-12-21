"""
room_ui.py - Hooks and small pieces of UI for live rooms
========================================================
Used by Examples 03-06 and the exercise.

    status, link = use_link(url, on_message)    a Link (live_link.py) that lives as long as the component
    room = use_room("score", code, player, name)  the room's state, kept up to date by the server
    await room.request({...})                    send a request; room.pending holds it until answered
    StatusChip(status, on_retry)                 "Live · 23 ms" / "Reconnecting in 4 s  [Try now]"
    presence_dot(online)                         a small green (or grey) dot
    new_player_id()                              a random id for this session
"""

import asyncio
import uuid
from dataclasses import dataclass, field

import flet as ft
from live_link import Link, Status, is_newer, room_url


def new_player_id() -> str:
    return uuid.uuid4().hex[:8]


def use_link(url: str | None, on_message):
    """A CUSTOM HOOK that keeps one Link running while the component is on screen.

        status, link = use_link(url, on_message)
        ...
        await link.send({...})

    The Link runs inside an async effect that depends on [url]: change the
    url (another room) and Flet cancels the old effect, which closes the old
    connection, and starts a new one. Leave the screen and it closes too.
    `url=None` means "not connected" (on a sign-in screen, say).

    on_message may change on every render (it usually uses the newest
    state), so the Link calls it through a ref that always holds the
    newest one."""
    status, set_status = ft.use_state(Status())
    latest = ft.use_ref(None)       # not use_ref(on_message): use_ref CALLS a function you give it
    latest.current = on_message
    link = ft.use_ref(None)

    async def run():
        if url is None:
            return
        set_status(Status())                          # reset at the START, never in a finally (Module 13)
        link.current = Link(url, lambda message: latest.current(message), set_status)
        await link.current.run()                      # runs until Flet cancels this effect

    ft.use_effect(run, [url])
    return status, link.current


@dataclass
class RoomHandle:
    """What use_room() gives back. `state` is None until the first message arrives."""
    state: dict | None
    status: Status
    you: str
    request: callable                                 # await room.request({...}) -> req number, or None if offline
    retry_now: callable
    drop: callable
    pending: dict = field(default_factory=dict)       # req -> message: sent, but no answer yet
    error: dict | None = None                         # {"message", "req", "n"}: the server said no
    lost: dict | None = None                          # {"count", "n"}: requests a reconnect swallowed


def use_room(kind: str, code: str | None, player: str, name: str, on_message=None, lag: float = 0) -> RoomHandle:
    """Join a room on the live server and keep its state up to date.

    The SERVER holds the room. This hook keeps the newest copy it was sent
    (and refuses an older "state", see is_newer; a "welcome" always wins,
    because version numbers start again when the server restarts). Every "welcome" and "state"
    message carries the WHOLE state, so a client that was offline for a
    minute just takes the next one and is up to date: nothing to replay,
    nothing to merge.

    REQUESTS. room.request({"type": "add", ...}) gives the message a number
    (`req`) and keeps it in room.pending until the server answers:
      * a "state" whose cause has by == you and req == that number: done
      * an "error" with that req: refused (room.error says why)
      * a new "welcome" (we reconnected): it may never have arrived, so it's
        dropped, and room.lost counts it
    The screen can draw room.pending as a guess (Example 05: optimistic).

    `lag` waits that many seconds before each send: a slow network, for demos.
    `on_message(message)` (optional) also sees every message."""
    state, set_state = ft.use_state(None)
    pending, set_pending = ft.use_state({})
    error, set_error = ft.use_state(None)
    lost, set_lost = ft.use_state(None)
    counter = ft.use_ref(0)                           # numbers requests, errors and losses

    def forget(req):
        set_pending(lambda p: {k: v for k, v in p.items() if k != req})

    def handle(message):
        kind_ = message.get("type")
        if kind_ == "welcome":                        # a new connection: ALWAYS take it, even if its
            set_state(message["state"])               # version is lower (the server restarted)
        elif kind_ == "state":
            incoming = message["state"]
            set_state(lambda current: incoming if is_newer(incoming, current) else current)
        if kind_ == "welcome" and pending:            # a fresh connection: unanswered requests are gone
            counter.current += 1
            set_lost({"count": len(pending), "n": counter.current})
            set_pending({})
        cause = message.get("cause") or {}
        if kind_ == "state" and cause.get("by") == player and cause.get("req") is not None:
            forget(cause["req"])                      # the server did it
        if kind_ == "error":
            counter.current += 1                      # a new "n", so the same text shows again
            set_error({"message": message.get("message", "Something went wrong"),
                       "req": message.get("req"), "n": counter.current})
            forget(message.get("req"))
        if on_message:
            on_message(message)

    url = room_url(kind, code, player, name) if code else None
    status, link = use_link(url, handle)

    async def request(message: dict) -> int | None:
        counter.current += 1
        req = counter.current
        message = {**message, "req": req}
        set_pending(lambda p: {**p, req: message})
        if lag:
            await asyncio.sleep(lag)
        if not (link and await link.send(message)):
            forget(req)                               # offline: nothing was sent
            return None
        return req

    async def drop(offline_for: float = 0):
        if link:
            await link.drop(offline_for)

    return RoomHandle(state, status, player, request, lambda: link and link.retry_now(), drop,
                      pending, error, lost)


PHASE_LOOK = {
    "live": (ft.Icons.WIFI, ft.Colors.GREEN),
    "connecting": (ft.Icons.SYNC, ft.Colors.AMBER),
    "waiting": (ft.Icons.WIFI_OFF, ft.Colors.ERROR),
}


@ft.component
def StatusChip(status: Status, on_retry=None, show_error: bool = True):
    """The connection, in a few words. While waiting to reconnect, it counts
    down once a second (only this little component re-renders)."""
    _, set_tick = ft.use_state(0)

    async def countdown():
        if status.phase != "waiting":
            return
        while True:
            await asyncio.sleep(0.5)
            set_tick(lambda n: n + 1)

    ft.use_effect(countdown, [status])
    icon, colour = PHASE_LOOK[status.phase]
    return ft.Column(
        spacing=2,
        tight=True,
        alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.END,
        controls=[
            ft.Row(
                spacing=6,
                tight=True,
                controls=[
                    ft.Icon(icon, color=colour, size=16),
                    ft.Text(status.text(), size=13, color=colour, weight=ft.FontWeight.W_500),
                    *([ft.TextButton("Try now", on_click=lambda e: on_retry())]
                      if on_retry and status.phase == "waiting" else []),
                ],
            ),
            *([ft.Text(status.error, size=11, color=ft.Colors.ON_SURFACE_VARIANT, text_align=ft.TextAlign.END)]
              if show_error and status.error and not status.live else []),
        ],
    )


def presence_dot(online: bool) -> ft.Control:
    return ft.Container(
        width=10, height=10, border_radius=5,
        bgcolor=ft.Colors.GREEN if online else ft.Colors.OUTLINE_VARIANT,
        tooltip="online" if online else "offline",
    )
