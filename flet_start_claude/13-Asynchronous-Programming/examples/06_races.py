"""
Example 06 - Race Conditions
============================
(Start the server first: python server/live_api.py)

The event loop runs one thing at a time, so two handlers never run
"at the same moment". But each one can PAUSE at an await, and while it's
paused, others run. Anything you read BEFORE an await may be out of
date AFTER it. That's a RACE CONDITION, and each card shows one.

1. THE LOST UPDATE. "Someone came in" asks the server (1 s), then adds one:
       await ping()
       set_count(count + 1)          # `count` is what it was when you TAPPED
   Tap three times quickly: all three handlers read count = 0, and all
   three set it to 1. Two visitors are lost. The fix is the updater
   function from Module 10, which uses the value as it is NOW:
       set_count(lambda n: n + 1)

2. THE DOUBLE TAP. "Order a coffee" takes 1.2 s. An impatient double tap
   sends two orders, and the server makes two coffees. Disabling the
   button helps, but the second tap can arrive before the disabled
   button reaches the screen (on a slow phone, it does). The sure fix
   is a flag in a ref, checked and set BEFORE the first await:
       if ordering.current: return
       ordering.current = True
   (Real apps also send an "idempotency key", so the server can spot
   a repeat. Module 12 explained why POSTs are dangerous to repeat.)

3. THE PILE-UP. Tap "Refresh" five times quickly. What should happen?
       Let them all run        five requests, five answers, the last one wins
       Ignore while one runs   one request; the other taps do nothing (Example 04's Lock)
       Cancel the old one      each tap cancels the previous request: only the
                               latest is waited for (a sharper version of
                               Module 12's stale-answer guard)
   Watch the server's count: a request that was already SENT still
   reaches the server even if you cancel it. Cancelling stops the app
   waiting; it doesn't un-send anything.

Run it:
    flet run examples/06_races.py
"""

import asyncio

import flet as ft
import httpx
from live_client import BASE_URL, LiveError, get_json


async def ping() -> int:
    """The server counts every request it gets; this returns its count."""
    return (await get_json("/ping"))["pong"]


async def order_coffee() -> dict:
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=5) as http:
        response = await http.post("/orders", params={"item": "Coffee"})
        response.raise_for_status()
        return response.json()


async def server_orders() -> int:
    return len(await get_json("/orders"))


def card(title: str, controls) -> ft.Control:
    return ft.Card(content=ft.Container(padding=16, content=ft.Column(spacing=8, controls=[
        ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_MEDIUM), *controls])))


@ft.component
def LostUpdate():
    count, set_count = ft.use_state(0)
    fixed, set_fixed = ft.use_state(False)
    waiting, set_waiting = ft.use_state(0)

    async def came_in():
        set_waiting(lambda n: n + 1)
        await ping()                                   # meanwhile, other taps run
        if fixed:
            set_count(lambda n: n + 1)                 # the value NOW
        else:
            set_count(count + 1)                       # the value when this tap happened
        set_waiting(lambda n: n - 1)

    return card("1. The lost update", [
        ft.Row(controls=[
            ft.FilledTonalButton("Someone came in", icon=ft.Icons.PERSON_ADD, on_click=came_in),
            ft.Text(f"Visitors: {count}", theme_style=ft.TextThemeStyle.TITLE_LARGE),
        ]),
        ft.Switch(label="Fix: set_count(lambda n: n + 1)", value=fixed, on_change=lambda e: set_fixed(e.control.value)),
        ft.Text(f"{waiting} tap(s) waiting for the server" if waiting else "Tap three times quickly.",
                size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ft.TextButton("Reset", on_click=lambda e: set_count(0)),
    ])


@ft.component
def DoubleTap():
    guarded, set_guarded = ft.use_state(False)
    busy, set_busy = ft.use_state(False)
    on_server, set_on_server = ft.use_state(None)
    ordering = ft.use_ref(False)

    async def refresh_count():
        try:
            set_on_server(await server_orders())
        except LiveError:
            set_on_server(None)

    async def order():
        if guarded:
            if ordering.current:                       # checked before any await
                return
            ordering.current = True
        set_busy(True)
        try:
            await order_coffee()
        except httpx.HTTPError:
            pass
        finally:
            ordering.current = False
            set_busy(False)
            await refresh_count()

    async def clear():
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=5) as http:
            await http.delete("/orders")
        await refresh_count()

    ft.use_effect(refresh_count, [])
    return card("2. The double tap", [
        ft.Row(controls=[
            ft.FilledButton("Order a coffee", icon=ft.Icons.COFFEE, on_click=order, disabled=busy and guarded),
            ft.Text("…" if busy else ""),
        ]),
        ft.Switch(label="Fix: a flag in a ref, and disable the button", value=guarded,
                  on_change=lambda e: set_guarded(e.control.value)),
        ft.Row(controls=[
            ft.Text(f"The server has {on_server} order(s)" if on_server is not None else "Can't reach the server",
                    color=ft.Colors.ERROR if on_server and on_server > 1 else None),
            ft.TextButton("Clear", on_click=clear),
        ]),
        ft.Text("Double-tap the button. One coffee, or two?", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
    ])


@ft.component
def PileUp():
    mode, set_mode = ft.use_state("all")
    sent, set_sent = ft.use_state(0)
    answers, set_answers = ft.use_state(0)
    shown, set_shown = ft.use_state("—")
    running = ft.use_ref(None)                         # the task of the latest refresh

    async def fetch():
        set_sent(lambda n: n + 1)
        try:
            pong = await ping()
            set_answers(lambda n: n + 1)
            set_shown(f"the server's count was {pong}")
        except asyncio.CancelledError:
            raise
        except LiveError as e:
            set_shown(e.message)

    def tap():
        task = running.current
        if mode == "skip" and task and not task.done():
            return                                     # one is running: ignore this tap
        if mode == "cancel" and task and not task.done():
            task.cancel()                              # stop waiting for the old one
        running.current = asyncio.create_task(fetch())

    return card("3. The pile-up", [
        ft.SegmentedButton(
            selected=[mode], show_selected_icon=False,
            segments=[ft.Segment(value="all", label=ft.Text("All run")),
                      ft.Segment(value="skip", label=ft.Text("Ignore")),
                      ft.Segment(value="cancel", label=ft.Text("Cancel old"))],
            on_change=lambda e: set_mode(e.control.selected[0]),
        ),
        ft.Row(controls=[
            ft.FilledTonalButton("Refresh", icon=ft.Icons.REFRESH, on_click=lambda e: tap()),
            ft.TextButton("Reset", on_click=lambda e: (set_sent(0), set_answers(0), set_shown("—"))),
        ]),
        ft.Text(f"Requests sent: {sent} · answers used: {answers}"),
        ft.Text(f"Last answer: {shown}", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
    ])


@ft.component
def App():
    return ft.View(
        route="/",
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(title=ft.Text("Race conditions"), center_title=False),
        controls=[LostUpdate(), DoubleTap(), PileUp()],
    )


def main(page: ft.Page):
    page.title = "Race conditions"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_ORANGE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
