"""
Example 03 - Polling vs push
============================
(Start the server first: python server/live_server.py)

One shared counter on the server, shown twice:

  POLLING (left/top)   asks GET /counter/LOBBY every few seconds (Module 13)
  PUSH (right/bottom)  keeps a WebSocket open; the server sends each change

Open the app in TWO tabs and press "+1" in one. The push number changes
in both tabs at once. The polling number catches up at its next ask, and
the card says how late it was. Most of its asks find nothing new: that's
the price of polling. Ask more often, and it's less late but wastes more.

Push needs a connection that stays open, and something on the server
that knows who's listening. In return: changes arrive in milliseconds,
and nothing is sent when nothing happens.

The push card uses live_link.Link through the use_link hook (room_ui.py).

Run it (open two tabs):
    flet run --web examples/03_polling_vs_push.py
"""

import asyncio
import time

import flet as ft
import httpx
from live_link import SERVER
from room_ui import StatusChip, use_link

ROOM = "LOBBY"
HTTP_SERVER = SERVER.replace("ws://", "http://").replace("wss://", "https://")
EVERY = {"5 s": 5.0, "1 s": 1.0, "0.2 s": 0.2}


def big_number(value) -> ft.Control:
    return ft.Text("–" if value is None else str(value), size=56, weight=ft.FontWeight.BOLD,
                   text_align=ft.TextAlign.CENTER)


def card(title: str, icon, body: list, trailing=None) -> ft.Control:
    return ft.Card(
        content=ft.Container(
            padding=16,
            content=ft.Column(
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Row(controls=[ft.Icon(icon, color=ft.Colors.PRIMARY),
                                     ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_MEDIUM, expand=True),
                                     *([trailing] if trailing else [])]),
                    *body,
                ],
            ),
        )
    )


@ft.component
def App():
    # --- push ------------------------------------------------------------------
    pushed, set_pushed = ft.use_state(None)          # {"value", "version"}
    changed_at = ft.use_ref({})                       # version -> when the PUSH heard about it

    def on_push(message):
        if message.get("type") == "state":
            changed_at.current[message["version"]] = time.monotonic()
            set_pushed({"value": message["value"], "version": message["version"]})

    status, link = use_link(f"{SERVER}/counter/{ROOM}", on_push)

    async def add_one(e):
        await link.send({"type": "add", "by": 1})

    # --- polling ---------------------------------------------------------------
    every_label, set_every_label = ft.use_state("1 s")
    polled, set_polled = ft.use_state(None)
    poll_error, set_poll_error = ft.use_state("")
    counts, set_counts = ft.use_state({"asks": 0, "useful": 0, "late": None, "server_answers": 0})

    async def poll_forever():
        seen_version = None
        set_poll_error("")
        async with httpx.AsyncClient(base_url=HTTP_SERVER, timeout=5) as client:
            while True:
                try:
                    data = (await client.get(f"/counter/{ROOM}")).json()
                except httpx.HTTPError:
                    set_poll_error("No answer from the server")
                    await asyncio.sleep(EVERY[every_label])
                    continue
                set_poll_error("")
                useful = data["version"] != seen_version
                late = None
                if useful and seen_version is not None and data["version"] in changed_at.current:
                    late = time.monotonic() - changed_at.current[data["version"]]
                seen_version = data["version"]
                set_polled(data["value"])
                set_counts(lambda c: {"asks": c["asks"] + 1, "useful": c["useful"] + useful,
                                      "late": late if late is not None else c["late"],
                                      "server_answers": data["requests"]})
                await asyncio.sleep(EVERY[every_label])

    ft.use_effect(poll_forever, [every_label])

    wasted = counts["asks"] - counts["useful"]
    late_text = "Press +1 in another tab" if counts["late"] is None else \
        f"Saw the last change {counts['late']:.2f} s after it happened"

    return ft.View(
        route="/",
        scroll=ft.ScrollMode.AUTO,
        appbar=ft.AppBar(title=ft.Text("Polling vs push"), bgcolor=ft.Colors.SURFACE_CONTAINER),
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.PLUS_ONE, tooltip="+1",
                                                       on_click=add_one, disabled=not status.live),
        controls=[
            ft.Text(f"Room {ROOM} on {SERVER}. Open a second tab and press +1 there.",
                    color=ft.Colors.ON_SURFACE_VARIANT),
            ft.ResponsiveRow(
                controls=[
                    ft.Container(col={"xs": 12, "md": 6}, content=card(
                        "Polling", ft.Icons.REPLAY,
                        [
                            big_number(polled),
                            ft.SegmentedButton(
                                selected=[every_label],
                                on_change=lambda e: set_every_label(e.control.selected[0]),
                                segments=[ft.Segment(value=k, label=ft.Text(f"every {k}")) for k in EVERY],
                            ),
                            ft.Text(late_text),
                            ft.Text(f"This tab asked {counts['asks']} times; {wasted} found nothing new.",
                                    color=ft.Colors.ON_SURFACE_VARIANT),
                            ft.Text(f"All tabs together: {counts['server_answers']} GET requests.",
                                    color=ft.Colors.ON_SURFACE_VARIANT),
                            *([ft.Text(poll_error, color=ft.Colors.ERROR)] if poll_error else []),
                        ],
                    )),
                    ft.Container(col={"xs": 12, "md": 6}, content=card(
                        "Push (WebSocket)", ft.Icons.BOLT,
                        [
                            big_number(pushed and pushed["value"]),
                            ft.Text("Changes arrive the moment they happen.") if status.live else
                            ft.Text("Not connected.", color=ft.Colors.ERROR),
                            ft.Text("Messages only when something changes, plus a small ping "
                                    "every few seconds to measure the delay.", color=ft.Colors.ON_SURFACE_VARIANT),
                        ],
                        trailing=StatusChip(status, on_retry=link.retry_now if link else None, show_error=False),
                    )),
                ],
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "Polling vs push"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
