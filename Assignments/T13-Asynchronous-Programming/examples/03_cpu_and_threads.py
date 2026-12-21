"""
Example 03 - Heavy Work: In Steps, or in a Thread
=================================================
(No server needed.)

`await` helps while you're WAITING. It does nothing for WORK: code that
computes for two seconds has no `await` inside, so the event loop is
stuck for those two seconds, even in an `async def` handler. The heart
at the top stops, and taps pile up.

Three ways to count the primes below 1,000,000:

    On the loop     count_primes(N) right in the handler. The app freezes.

    In steps        count a slice, `await asyncio.sleep(0)`, count the next
                    slice... Each await lets the loop draw and handle taps.
                    You get a progress bar and a Cancel that really stops
                    the work, for very little extra time.

    In a thread     `await asyncio.to_thread(count_primes, N)`. The work runs
                    in another thread; the handler awaits it like a request.
                    No progress, and Cancel only stops WAITING: a thread
                    can't be stopped from outside, so it finishes anyway
                    (asyncio.shield keeps hold of it, so the app can say so).

The second card is the same problem from a different side: a LIBRARY
with no async version (sqlite3 in Module 14, a big file, an image
resize). Calling it blocks the loop; asyncio.to_thread doesn't.

Rule of thumb:
    waiting for the network or a timer      await it
    a blocking library call                 await asyncio.to_thread(...)
    your own long loop                      steps with await asyncio.sleep(0), or a thread

Run it:
    flet run examples/03_cpu_and_threads.py
"""

import asyncio
import time

import flet as ft
from live_ui import Heartbeat

N = 1_000_000
SLICE = 25_000


def is_prime(n: int) -> bool:
    return n > 1 and all(n % d for d in range(2, int(n ** 0.5) + 1))


def count_primes(below: int) -> int:
    """Pure computing: no waiting anywhere."""
    return sum(1 for n in range(2, below) if is_prime(n))


def slow_library_call() -> str:
    """Stands for a library that blocks: it has no `async` version."""
    time.sleep(2)
    return "the library's answer"


@ft.component
def PrimesCard():
    status, set_status = ft.use_state(f"Count the primes below {N:,}.")
    progress, set_progress = ft.use_state(None)     # None: no bar; 0..1: how far
    busy, set_busy = ft.use_state(False)
    task = ft.use_ref(None)

    def finish(how: str, started: float, count: int):
        set_status(f"{how}: {count:,} primes in {time.perf_counter() - started:.1f} s.")

    async def on_loop():
        set_status("On the loop: counting…")          # you won't see this
        started = time.perf_counter()
        finish("On the loop", started, count_primes(N))

    async def in_steps():
        set_busy(True)
        set_status("In steps: counting…")
        started, count = time.perf_counter(), 0
        try:
            for low in range(2, N, SLICE):
                count += sum(1 for n in range(low, min(low + SLICE, N)) if is_prime(n))
                set_progress(low / N)
                await asyncio.sleep(0)                # let the loop draw and handle taps
            finish("In steps", started, count)
        except asyncio.CancelledError:
            set_status(f"In steps: cancelled at {count:,} primes. The work really stopped.")
        finally:
            set_progress(None)
            set_busy(False)

    async def in_thread():
        set_busy(True)
        set_status("In a thread: counting…")
        started = time.perf_counter()
        work = asyncio.ensure_future(asyncio.to_thread(count_primes, N))
        try:
            # shield(): cancelling THIS task doesn't cancel `work`, so we can still see it finish
            finish("In a thread", started, await asyncio.shield(work))
        except asyncio.CancelledError:
            set_status("In a thread: stopped waiting. A thread can't be stopped, so it's still counting…")
            work.add_done_callback(lambda w: set_status(
                f"In a thread: …it finished anyway, {time.perf_counter() - started:.1f} s after it started, "
                "and its answer was thrown away."))
        finally:
            set_busy(False)

    def start(job):
        task.current = asyncio.create_task(job())

    def cancel():
        if task.current:
            task.current.cancel()

    return ft.Card(
        content=ft.Container(
            padding=16,
            content=ft.Column(
                spacing=10,
                controls=[
                    ft.Text("Heavy computing", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                    ft.Row(
                        wrap=True,
                        controls=[
                            ft.OutlinedButton("On the loop", icon=ft.Icons.BLOCK, disabled=busy, on_click=on_loop),
                            ft.FilledTonalButton("In steps", icon=ft.Icons.STAIRS, disabled=busy, on_click=lambda e: start(in_steps)),
                            ft.FilledTonalButton("In a thread", icon=ft.Icons.CALL_SPLIT, disabled=busy, on_click=lambda e: start(in_thread)),
                            ft.TextButton("Cancel", disabled=not busy, on_click=lambda e: cancel()),
                        ],
                    ),
                    ft.ProgressBar(value=progress, visible=progress is not None),
                    ft.Text(status, color=ft.Colors.ON_SURFACE_VARIANT),
                ],
            ),
        )
    )


@ft.component
def LibraryCard():
    status, set_status = ft.use_state("slow_library_call() blocks for 2 s.")

    async def directly():
        set_status("Directly: waiting…")              # you won't see this either
        started = time.perf_counter()
        answer = slow_library_call()
        set_status(f"Directly: {answer} after {time.perf_counter() - started:.1f} s. Did the heart stop?")

    async def threaded():
        set_status("asyncio.to_thread: waiting…")
        started = time.perf_counter()
        answer = await asyncio.to_thread(slow_library_call)
        set_status(f"asyncio.to_thread: {answer} after {time.perf_counter() - started:.1f} s. The heart kept beating.")

    return ft.Card(
        content=ft.Container(
            padding=16,
            content=ft.Column(
                spacing=10,
                controls=[
                    ft.Text("A library that blocks", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                    ft.Row(
                        wrap=True,
                        controls=[
                            ft.OutlinedButton("Call it directly", icon=ft.Icons.BLOCK, on_click=directly),
                            ft.FilledTonalButton("asyncio.to_thread", icon=ft.Icons.CALL_SPLIT, on_click=threaded),
                        ],
                    ),
                    ft.Text(status, color=ft.Colors.ON_SURFACE_VARIANT),
                ],
            ),
        )
    )


@ft.component
def App():
    return ft.View(
        route="/",
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(title=ft.Text("Heavy work"), center_title=False),
        controls=[
            ft.Container(padding=ft.Padding.symmetric(horizontal=4), content=Heartbeat()),
            PrimesCard(),
            LibraryCard(),
            ft.Text("While a button works, tap another, or watch the heart. A frozen app "
                    "can't even show its own “counting…” message.",
                    size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ],
    )


def main(page: ft.Page):
    page.title = "Heavy work"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.DEEP_ORANGE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
