"""
Example 05 - Streams: async for, and a Queue
============================================
(Start the server first: python server/live_api.py)

Polling asks "anything new?" again and again. A STREAM is one request
that stays open, and the server sends each thing as it happens. The
campus feed is one: GET /feed sends one JSON object per line, for ever.

live_client.feed() is an ASYNC GENERATOR, and you read it with
`async for`. Each time round the loop, it waits (letting the app run)
until the next line arrives:

    async for item in feed(per_second=20):
        show(item)

To stop listening, cancel the task that runs the loop. CancelledError
appears at its `await`, the `async with` blocks inside feed() close the
connection, and the server's terminal prints "the stream closed".
Here the loop is an effect that depends on [running, rate, batched]:
press Stop, or change a setting, and Flet cancels it for you.

TOO FAST FOR THE SCREEN. At 100 lines a second, redrawing for every line
means 100 screen updates a second: wasted work on a phone, and nobody
can read that fast. Switch "Update the screen" to "5 times a second":

    reader:   async for item in feed(): queue.put_nowait(item)     # just collects
    painter:  every 0.2 s, take everything waiting in the queue,
              and update the screen ONCE with the whole batch

That's the PRODUCER / CONSUMER pattern, with an asyncio.Queue between
them. Compare "lines received" with "screen updates".

Run it:
    flet run examples/05_streams.py
"""

import asyncio
import time

import flet as ft
from live_client import LiveError, feed
from live_ui import Heartbeat, dash_card

RATES = {"2/s": 2, "20/s": 20, "100/s": 100}
ICONS = {"door": ft.Icons.DOOR_FRONT_DOOR_OUTLINED, "bus": ft.Icons.DIRECTIONS_BUS_OUTLINED,
         "library": ft.Icons.LOCAL_LIBRARY_OUTLINED, "printer": ft.Icons.PRINT_OUTLINED,
         "wifi": ft.Icons.WIFI, "gym": ft.Icons.FITNESS_CENTER}
KEEP = 30


@ft.component
def App():
    running, set_running = ft.use_state(False)
    rate_label, set_rate_label = ft.use_state("2/s")
    batched, set_batched = ft.use_state(False)

    items, set_items = ft.use_state([])          # newest first
    error, set_error = ft.use_state("")
    stats = ft.use_ref({"received": 0, "updates": 0, "since": 0.0})
    rate = RATES[rate_label]

    def show(new_items):
        """ONE screen update, for one item or a whole batch (oldest first)."""
        stats.current["updates"] += 1
        set_items(lambda current: [*reversed(new_items), *current][:KEEP])

    async def listen():
        if not running:
            return
        stats.current.update(received=0, updates=0, since=time.perf_counter())
        set_error("")
        queue = asyncio.Queue()

        async def painter():                    # the consumer
            while True:
                await asyncio.sleep(0.2)
                batch = []
                while not queue.empty():
                    batch.append(queue.get_nowait())
                if batch:
                    show(batch)

        painting = asyncio.create_task(painter()) if batched else None
        try:
            async for item in feed(per_second=rate):    # the producer
                stats.current["received"] += 1
                if batched:
                    queue.put_nowait(item)
                else:
                    show([item])
        except LiveError as e:
            set_error(e.message)
            set_running(False)
        finally:                                # also runs when Flet cancels this effect
            if painting:
                painting.cancel()

    ft.use_effect(listen, [running, rate, batched])

    s = stats.current
    seconds = max(time.perf_counter() - s["since"], 0.001) if s["since"] else 0
    numbers = (f"{s['received']} lines received · {s['updates']} screen updates"
               + (f" · {s['received'] / seconds:.0f} lines/s" if seconds else ""))

    return ft.View(
        route="/",
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(title=ft.Text("Campus feed"), center_title=False),
        controls=[
            Heartbeat(),
            ft.Row(controls=[
                ft.FilledButton("Stop" if running else "Start", icon=ft.Icons.STOP if running else ft.Icons.PLAY_ARROW,
                                on_click=lambda e: set_running(not running)),
                ft.SegmentedButton(
                    selected=[rate_label], show_selected_icon=False,
                    segments=[ft.Segment(value=k, label=ft.Text(k)) for k in RATES],
                    on_change=lambda e: set_rate_label(e.control.selected[0]),
                ),
            ]),
            ft.Row(controls=[
                ft.Text("Update the screen"),
                ft.SegmentedButton(
                    selected=["batch" if batched else "each"], show_selected_icon=False,
                    segments=[ft.Segment(value="each", label=ft.Text("Every line")),
                              ft.Segment(value="batch", label=ft.Text("5× a second"))],
                    on_change=lambda e: set_batched(e.control.selected[0] == "batch"),
                ),
            ], wrap=True),
            ft.Text(numbers, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(error, color=ft.Colors.ERROR, visible=bool(error)),
            dash_card(
                "Live" if running else "Stopped", ft.Icons.SENSORS if running else ft.Icons.SENSORS_OFF,
                ft.Column(spacing=0, controls=[
                    ft.ListTile(dense=True, content_padding=0, leading=ft.Icon(ICONS.get(item.kind, ft.Icons.INFO_OUTLINE)),
                                title=ft.Text(item.text, size=13), trailing=ft.Text(f"{item.at:%H:%M:%S}", size=11))
                    for item in items[:8]
                ] or [ft.Text("Press Start.", color=ft.Colors.ON_SURFACE_VARIANT)]),
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "Campus feed"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_ORANGE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
