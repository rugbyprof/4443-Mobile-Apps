"""
Example 01 - The Event Loop, in the Terminal
============================================
Before any screens: how asyncio actually behaves. A plain Python script
(no Flet, no server). Run it and read each step's output:

    python examples/01_event_loop.py

THE BIG IDEA. Most of an app's time is spent WAITING: for the network,
a timer, the user. asyncio lets one thread wait for many things at once.
An `async def` function can PAUSE at each `await`, and while it's paused
the EVENT LOOP runs something else. Nothing runs truly at the same time:
the loop switches between tasks, but only at an `await`.

    await something          pause here until it's done; others may run meanwhile
    asyncio.gather(a, b, c)  run them concurrently, wait for all, results in order
    asyncio.create_task(c)   start it now, in the background; await it later (or cancel it)
    asyncio.wait_for(c, 2)   give up after 2 s (TimeoutError)
    task.cancel()            stop a task: CancelledError appears at its current await
    asyncio.to_thread(f, x)  run a plain (blocking or CPU-heavy) function in a thread

A "ticker" task prints a dot every 0.1 s in the background of some
steps. When the dots stop, the loop is stuck.
"""

import asyncio
import time

START = time.perf_counter()


def clock() -> str:
    return f"{time.perf_counter() - START:5.2f}s"


def step(title: str):
    print("\n" + "=" * 70 + f"\n{title}\n" + "=" * 70)


async def fetch(name: str, seconds: float) -> str:
    """Pretend to fetch something: it takes `seconds`, then returns a string."""
    print(f"  {clock()}  {name}: asked")
    await asyncio.sleep(seconds)               # waiting, NOT working: the loop is free
    print(f"  {clock()}  {name}: answered")
    return f"{name} data"


async def fetch_blocking(name: str, seconds: float) -> str:
    """WRONG: async def, but time.sleep() blocks the whole loop."""
    print(f"  {clock()}  {name}: asked")
    time.sleep(seconds)                        # nothing else can run during this
    print(f"  {clock()}  {name}: answered")
    return f"{name} data"


async def ticker():
    """Prints a dot every 0.1 s, for as long as the loop is free to run it."""
    try:
        while True:
            await asyncio.sleep(0.1)
            print(".", end="", flush=True)
    except asyncio.CancelledError:
        print()                                 # tidy the line, then let the cancel go on
        raise


def count_primes(below: int) -> int:
    """CPU work: no waiting at all, just computing."""
    return sum(1 for n in range(2, below) if all(n % d for d in range(2, int(n ** 0.5) + 1)))


async def timed(title, coroutine):
    started = time.perf_counter()
    result = await coroutine
    print(f"  → {title} took {time.perf_counter() - started:.1f} s, result: {result!r}")
    return result


async def main():
    global START

    # ------------------------------------------------------------------
    step("1. Calling an async function doesn't run it: it makes a COROUTINE")
    coroutine = fetch("weather", 0.5)
    print(f"  fetch('weather', 0.5) returned {coroutine!r}")
    print("  Nothing was asked yet. It runs when you AWAIT it:")
    START = time.perf_counter()
    print(f"  result = {await coroutine!r}")

    # ------------------------------------------------------------------
    step("2. One await after another: the waits ADD UP")
    START = time.perf_counter()

    async def one_by_one():
        return [await fetch("weather", 0.5), await fetch("buses", 1.0), await fetch("parking", 0.8)]

    await timed("three awaits in a row", one_by_one())
    print("  0.5 + 1.0 + 0.8 = 2.3 s. Each request waited for the one before it, for no reason.")

    # ------------------------------------------------------------------
    step("3. asyncio.gather: all three wait AT THE SAME TIME")
    START = time.perf_counter()
    await timed("gather", asyncio.gather(fetch("weather", 0.5), fetch("buses", 1.0), fetch("parking", 0.8)))
    print("  As long as the slowest one (1.0 s). All asked at once; results in the order you")
    print("  listed them, not the order they finished. That's how a dashboard should load.")

    # ------------------------------------------------------------------
    step("4. time.sleep() inside async def: everyone waits, and the ticker stops")
    START = time.perf_counter()
    tick = asyncio.create_task(ticker())
    await asyncio.sleep(0.35)                   # some dots first
    print()
    await timed("gather of BLOCKING fetches",
                asyncio.gather(fetch_blocking("weather", 0.5), fetch_blocking("buses", 1.0)))
    await asyncio.sleep(0.35)
    tick.cancel()
    await asyncio.gather(tick, return_exceptions=True)
    print("  1.5 s, not 1.0, and no dots while they ran: `async def` doesn't make code")
    print("  non-blocking. Only an `await` on something that waits lets others run.")
    print("  (Example 03 shows this in an app: the screen freezes.)")

    # ------------------------------------------------------------------
    step("5. create_task: start now, collect later")
    START = time.perf_counter()
    task = asyncio.create_task(fetch("history", 1.0))
    print(f"  {clock()}  task created; main carries on with other things...")
    await asyncio.sleep(0.4)
    print(f"  {clock()}  ...still doing other things. Is the task done? {task.done()}")
    result = await task
    print(f"  {clock()}  awaited the task: {result!r}")

    # ------------------------------------------------------------------
    step("6. as_completed: deal with each answer as soon as it arrives")
    START = time.perf_counter()
    for next_one in asyncio.as_completed([fetch("buses", 1.0), fetch("weather", 0.3), fetch("parking", 0.6)]):
        result = await next_one
        print(f"  {clock()}  got {result!r}: show it now")
    print("  Each card can appear the moment its own data arrives.")

    # ------------------------------------------------------------------
    step("7. Timeouts: asyncio.wait_for gives up, and cancels what it gave up on")
    START = time.perf_counter()
    try:
        await asyncio.wait_for(fetch("slow server", 5), timeout=1)
    except asyncio.TimeoutError:                # the same as TimeoutError from Python 3.11
        print(f"  {clock()}  TimeoutError: no answer within 1 s. (Its 'answered' line never prints.)")
    print("  Python 3.11+ also has:   async with asyncio.timeout(1): ...")

    # ------------------------------------------------------------------
    step("8. Cancelling: CancelledError appears at the task's await; finally still runs")
    START = time.perf_counter()

    async def download():
        print(f"  {clock()}  download: started")
        try:
            for part in range(1, 11):
                await asyncio.sleep(0.2)
                print(f"  {clock()}  download: part {part}/10")
            return "done"
        except asyncio.CancelledError:
            print(f"  {clock()}  download: cancelled at its await!")
            raise                                # ALWAYS re-raise: the canceller is waiting for it
        finally:
            print(f"  {clock()}  download: finally: close the file, the connection...")

    task = asyncio.create_task(download())
    await asyncio.sleep(0.7)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        print(f"  {clock()}  main: the task is cancelled: {task.cancelled()}")
    print("  Leaving a screen, pressing Stop, a newer search: all of these should CANCEL work,")
    print("  not just ignore it. `except Exception` doesn't catch CancelledError, on purpose.")

    # ------------------------------------------------------------------
    step("9. When one of a gather fails")
    START = time.perf_counter()

    async def broken(seconds):
        await asyncio.sleep(seconds)
        raise ConnectionError("parking server is down")

    try:
        await asyncio.gather(fetch("weather", 0.3), broken(0.5), fetch("buses", 1.0))
    except ConnectionError as error:
        print(f"  {clock()}  gather raised: {error}. Weather's answer is lost with it.")
    await asyncio.sleep(0.6)                    # buses still answers: gather didn't stop it
    print("  ↑ 'buses: answered' still appeared: the others kept running, unwatched.")
    START = time.perf_counter()
    results = await asyncio.gather(fetch("weather", 0.3), broken(0.5), fetch("buses", 1.0), return_exceptions=True)
    for name, r in zip(["weather", "parking", "buses"], results):
        print(f"  {name:8} → {'ERROR: ' + str(r) if isinstance(r, Exception) else r}")
    print("  return_exceptions=True: each result OR its exception. A dashboard shows the")
    print("  cards that worked, and an error on the one that didn't (Example 02).")
    print("  (Python 3.11+ TaskGroup does the opposite: one fails, it cancels the rest.)")

    # ------------------------------------------------------------------
    step("10. CPU work: no await inside, so it blocks; asyncio.to_thread doesn't")
    START = time.perf_counter()
    tick = asyncio.create_task(ticker())
    await asyncio.sleep(0.35)
    print(f"\n  {clock()}  count_primes() right here, on the loop:")
    started = time.perf_counter()
    n = count_primes(1_000_000)
    print(f"  {clock()}  {n} primes in {time.perf_counter() - started:.1f} s. Did you see any dots meanwhile?")
    await asyncio.sleep(0.35)
    print(f"\n  {clock()}  the same, with await asyncio.to_thread(count_primes, 1_000_000):")
    started = time.perf_counter()
    n = await asyncio.to_thread(count_primes, 1_000_000)
    print(f"\n  {clock()}  {n} primes in {time.perf_counter() - started:.1f} s, and the dots kept coming.")
    tick.cancel()
    await asyncio.gather(tick, return_exceptions=True)
    print("  Waiting → await. Blocking library or heavy computing → asyncio.to_thread.")

    print("\nDone. Next: the same ideas in apps, starting with Example 02.")


if __name__ == "__main__":
    asyncio.run(main())
