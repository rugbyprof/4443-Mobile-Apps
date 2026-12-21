"""
Example 02 - PubSub: talking between the sessions of ONE app
============================================================
(No server needed for this one.)

When Flet serves an app to a browser, EVERY TAB IS A SESSION: its own
page, its own components, its own state. They all run in the same Python
process, so Flet can pass messages between them. That's page.pubsub:

    page.pubsub.subscribe_topic("chat/general", on_message)       # listen
    page.pubsub.send_all_on_topic("chat/general", Said("Ana", "hi"))   # tell everyone, me too
    page.pubsub.send_others_on_topic("chat/general", Typing("Ana"))    # tell everyone but me
    page.pubsub.unsubscribe_topic("chat/general")                  # stop listening

A TOPIC is just a string. Pick a naming scheme ("chat/<room>") and
switching rooms means unsubscribing from one topic and subscribing to
another, which is exactly what the effect below does when `room` changes.

Things to notice:
  * Your own messages come back to you through send_ALL. The screen has
    ONE way to add a message (the handler), whoever wrote it.
  * "is typing…" uses send_OTHERS: you don't need to be told you're typing.
  * Open a third tab LATE. It sees nothing from before it arrived. PubSub
    delivers messages; it doesn't keep them. Nobody holds "the chat":
    each tab has its own copy of what it happened to hear.
  * The messages are Python objects (frozen dataclasses), handed over
    inside one process. They never leave this Python program, so PubSub
    can't reach another computer running its own copy of the app. For
    that you need a server everyone connects to (Examples 03-06).

Run it in the browser and open TWO tabs side by side:
    flet run --web examples/02_pubsub_chat.py
"""

import asyncio
import random
import time
from dataclasses import dataclass, field

import flet as ft

ROOMS = ["general", "homework", "random"]
NAMES = ["Ana", "Ben", "Chen", "Dara", "Eli", "Fatima", "Gus", "Hana"]
TYPING_SHOWS_FOR = 3          # seconds


# The messages. Frozen, because every tab gets the SAME object.
@dataclass(frozen=True)
class Said:
    author: str
    text: str
    at: float = field(default_factory=time.time)


@dataclass(frozen=True)
class Joined:
    author: str


@dataclass(frozen=True)
class Left:
    author: str


@dataclass(frozen=True)
class Typing:
    author: str


def topic_for(room: str) -> str:
    return f"chat/{room}"


def message_row(message, me: str) -> ft.Control:
    if isinstance(message, (Joined, Left)):
        verb = "joined" if isinstance(message, Joined) else "left"
        return ft.Text(f"{message.author} {verb}", size=12, italic=True,
                       color=ft.Colors.ON_SURFACE_VARIANT, text_align=ft.TextAlign.CENTER)
    mine = message.author == me
    return ft.Row(
        alignment=ft.MainAxisAlignment.END if mine else ft.MainAxisAlignment.START,
        controls=[
            ft.Container(
                bgcolor=ft.Colors.PRIMARY_CONTAINER if mine else ft.Colors.SURFACE_CONTAINER_HIGHEST,
                border_radius=12,
                padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                content=ft.Column(
                    spacing=2,
                    tight=True,
                    controls=[
                        ft.Text(f"{message.author} · {time.strftime('%H:%M:%S', time.localtime(message.at))}",
                                size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text(message.text, selectable=True),
                    ],
                ),
            )
        ],
    )


@ft.component
def App():
    page = ft.context.page
    me, set_me = ft.use_state(lambda: f"{random.choice(NAMES)}-{random.randint(10, 99)}")
    room, set_room = ft.use_state("general")
    messages, set_messages = ft.use_state([])
    typing, set_typing = ft.use_state({})             # author -> when we last heard "typing"
    draft, set_draft = ft.use_state("")
    heard = ft.use_ref(0)                              # messages received, for the counter
    last_typing_sent = ft.use_ref(0.0)
    me_ref = ft.use_ref(me)
    me_ref.current = me

    # --- listen to the current room's topic -------------------------------
    def on_message(topic, message):
        # Runs once for every message on the topic. Keep it a plain `def`:
        # Flet runs it on a worker thread, and state setters are safe to call
        # from there (they hand the change to THIS tab's session). In Flet
        # 1.1.4 an `async def` handler runs as if it belonged to the SENDER's
        # tab, so its update goes to the wrong screen.
        heard.current += 1
        if isinstance(message, Typing):
            set_typing(lambda old: {**old, message.author: time.monotonic()})
            return
        if isinstance(message, Said):                  # they've stopped typing: they sent it
            set_typing(lambda old: {k: v for k, v in old.items() if k != message.author})
        set_messages(lambda old: (old + [message])[-100:])

    def join_room():
        topic = topic_for(room)
        set_messages([])
        set_typing({})
        page.pubsub.subscribe_topic(topic, on_message)
        page.pubsub.send_others_on_topic(topic, Joined(me_ref.current))

        def leave_room():                              # runs when `room` changes, or the tab closes
            page.pubsub.send_others_on_topic(topic, Left(me_ref.current))
            page.pubsub.unsubscribe_topic(topic)

        return leave_room

    ft.use_effect(join_room, [room])

    # --- forget "typing" after a few seconds ------------------------------
    async def expire_typing():
        if not typing:
            return                                     # nobody typing: no loop needed
        while True:                                    # cancelled when `typing` becomes empty
            await asyncio.sleep(0.5)
            now = time.monotonic()
            set_typing(lambda old: {k: v for k, v in old.items() if now - v < TYPING_SHOWS_FOR})

    ft.use_effect(expire_typing, [bool(typing)])

    # --- sending ------------------------------------------------------------
    def send(e=None):
        text = draft.strip()
        if not text:
            return
        page.pubsub.send_all_on_topic(topic_for(room), Said(me, text))   # all: I get it back too
        set_draft("")

    def changed(e):
        set_draft(e.control.value)
        now = time.monotonic()
        if e.control.value and now - last_typing_sent.current > 1.5:  # not on EVERY key press
            last_typing_sent.current = now
            page.pubsub.send_others_on_topic(topic_for(room), Typing(me))

    typing_names = sorted(typing)
    typing_text = ""
    if typing_names:
        typing_text = (f"{typing_names[0]} is typing…" if len(typing_names) == 1
                       else f"{', '.join(typing_names)} are typing…")

    return ft.View(
        route="/",
        padding=0,
        appbar=ft.AppBar(title=ft.Text("PubSub chat"), bgcolor=ft.Colors.SURFACE_CONTAINER),
        controls=[
            ft.Container(
                padding=ft.Padding.only(left=16, right=16, top=12),
                content=ft.Column(
                    spacing=10,
                    controls=[
                        ft.TextField(label="Your name", value=me, dense=True,
                                     on_blur=lambda e: set_me(e.control.value.strip() or me)),
                        ft.SegmentedButton(
                            selected=[room],
                            on_change=lambda e: set_room(e.control.selected[0]),
                            segments=[ft.Segment(value=r, label=ft.Text(f"#{r}")) for r in ROOMS],
                        ),
                        ft.Text(f"Topic: {topic_for(room)!r} · messages heard in this tab: {heard.current}",
                                size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    ],
                ),
            ),
            ft.Divider(height=1),
            ft.ListView(
                expand=True,
                auto_scroll=True,
                spacing=8,
                padding=ft.Padding.symmetric(horizontal=16, vertical=8),
                controls=[message_row(m, me) for m in messages] or [
                    ft.Text("Nothing yet. Open another tab and say hello.", color=ft.Colors.ON_SURFACE_VARIANT)
                ],
            ),
            ft.Container(
                padding=ft.Padding.only(left=16, right=16),
                height=20,
                content=ft.Text(typing_text, size=12, italic=True, color=ft.Colors.ON_SURFACE_VARIANT),
            ),
            ft.Container(
                padding=ft.Padding.only(left=16, right=8, bottom=12),
                content=ft.Row(
                    controls=[
                        ft.TextField(hint_text=f"Message #{room}", value=draft, expand=True, dense=True,
                                     on_change=changed, on_submit=send),
                        ft.IconButton(ft.Icons.SEND, on_click=send, disabled=not draft.strip(), tooltip="Send"),
                    ]
                ),
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "PubSub chat"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
