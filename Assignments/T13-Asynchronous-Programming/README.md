<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T13-Asynchronous-Programming
name: T13-Asynchronous-Programming
title: Asynchronous Programming
description: Waiting versus working; the event loop, coroutines and tasks; running
  requests concurrently with gather; timeouts and cancellation; heavy work in steps
  or in a thread; async handlers and effects in Flet; polling with back-off that pauses
  when the app is hidden; streams with async for and a queue; race conditions and
  how to avoid them; custom hooks; build a live data dashboard.
category: Assignments
date_due:
  month: 3
  day: 31
  year: 2027
  hour: 2359
```

</details>

# Module 13: Asynchronous Programming

<center><img src="./images/progress-13.svg" width="600"></center>

**Practical application:** Live data dashboard (Campus pulse)

> **Time:** 5 hours
> **You need:** Module 05 (`use_state`, `use_effect`), Module 10 (refs, updater functions), Module 11 (SnackBars, `use_dialog`) and Module 12 (httpx, `await`, the four states, the stale-answer guard). Module 12 awaited one request at a time. Real apps wait for **many things at once**: several requests, a timer, a stream, the user. This module is about doing that well: fast, responsive, and without leaving work running that nobody needs.

---

## Learning objectives

By the end of this module you can:

1. Explain the difference between **waiting** and **working**, and what the **event loop** does while your code waits.
2. Use the vocabulary correctly: **coroutine**, `await`, **task**, `gather`, `create_task`, **cancel**.
3. Run several requests **concurrently**, and show each result as it arrives, even when one fails.
4. Put a **timeout** on anything that might hang, and **cancel** work that's no longer wanted, cleaning up in `finally`.
5. Keep an app responsive during **heavy work**: in steps, or with `asyncio.to_thread`.
6. Write a **polling loop** as an effect: one that backs off on failure, never overlaps, and pauses while the app is hidden.
7. Read a **stream** with `async for`, and batch fast updates with an `asyncio.Queue`.
8. Recognise and fix **race conditions**: lost updates, double taps, pile-ups and stale closures.
9. Write a **custom hook** that packages state and an effect for reuse.

---

## 1. Background

### 1.1 Waiting is not working

Look at what an app spends its time doing. Fetching the weather: 0.4 s of **waiting** for the network, a few microseconds of **working** (turning JSON into an object). A countdown: 59.99 s of waiting per minute. Most of an app's life is waiting.

While one thing waits, there's no reason the next thing can't start. That's what `async` and `await` are for. They let **one thread** wait for many things at once:

```text
                    ┌──────────── the event loop ────────────┐
   weather  ──────▶ │ start it · it awaits the network       │
   buses    ──────▶ │ start it · it awaits the network       │──▶ redraw, handle a tap,
   heartbeat ─────▶ │ tick · it awaits asyncio.sleep(0.1)    │    tick the heartbeat...
                    │ weather's answer arrived: carry on     │
                    └────────────────────────────────────────┘
```

The **event loop** runs one piece of code at a time. When that code reaches an `await` on something that waits (the network, a timer), it **pauses**, and the loop runs something else. When the answer comes back, the paused code carries on from where it stopped. Nothing runs truly at the same time. The loop **switches**, and only at an `await`.

Two consequences run through this whole module:

- **Waiting is cheap.** A hundred requests waiting at once cost almost nothing.
- **Working blocks everyone.** Code that computes for two seconds, or calls something that blocks (`time.sleep`, `requests.get`, `sqlite3`), has no `await` inside. For those two seconds nothing else runs: no redraws, no taps, no heartbeat. Section 1.5 deals with that.

### 1.2 Coroutines, tasks and `await`

| Term                       | What it is                                                                        |
| -------------------------- | --------------------------------------------------------------------------------- |
| `async def f()`            | A **coroutine function**. Calling `f()` doesn't run it: it makes a coroutine      |
| **coroutine**              | A paused-before-it-starts piece of work. It runs when awaited, or made into a task |
| `await x`                  | Run `x` (a coroutine, task or future) and pause here until it's done              |
| `asyncio.create_task(c)`   | Start `c` **now**, in the background; you get a **task** to await or cancel later |
| **task**                   | A coroutine the loop is running. `task.done()`, `task.cancel()`, `await task`      |
| `asyncio.gather(a, b, c)`  | Run them concurrently; wait for all; results in the order given                   |
| `asyncio.sleep(s)`         | Wait `s` seconds **without blocking** (unlike `time.sleep`)                       |

The first row trips everyone up once:

```python
coroutine = get_weather()        # nothing happens yet: no request was sent
weather = await coroutine        # now it runs
```

Forget the `await` and Python warns `coroutine 'get_weather' was never awaited`, and the work never happens. Example 01 step 1 shows it.

### 1.3 Concurrency: all at once

Four requests that take 0.4, 0.6, 0.8 and 1.0 s:

```python
# One by one: 2.8 s. Each request waits for the one before it, for no reason.
weather = await get_weather()
places = await get_occupancy()
lots = await get_parking()
buses = await get_buses()

# All at once: about 1.0 s, the slowest one.
weather, places, lots, buses = await asyncio.gather(
    get_weather(), get_occupancy(), get_parking(), get_buses())
```

**When one fails**, plain `gather` raises the first exception, and you lose the three answers that worked. (The other requests keep running, unwatched.) A dashboard wants each card on its own:

```python
results = await asyncio.gather(get_weather(), get_parking(), return_exceptions=True)
for r in results:
    if isinstance(r, Exception):
        ...                          # this card shows its error
    else:
        ...                          # this card shows its data
```

Two more ways to collect results:

- `asyncio.as_completed([...])` hands you each result **as it finishes**, so each card can appear the moment its data arrives.
- Several separate tasks (or several components, each with its own effect) do the same thing without collecting anything. Example 07 works this way.

> **Python 3.11+** adds `asyncio.TaskGroup` (`async with asyncio.TaskGroup() as tg: tg.create_task(...)`). It's the opposite policy: when one task fails, it **cancels the rest**. That's right when the results only make sense together. This course supports Python 3.10, so the examples use `gather`.

### 1.4 Timeouts and cancellation

Anything that waits on the outside world can hang. Give it a limit:

```python
try:
    machines = await asyncio.wait_for(fetch_hall(http, 3), timeout=3)
except asyncio.TimeoutError:         # the same as TimeoutError from Python 3.11
    ...                              # "Pine Hall didn't answer within 3 s"
```

`wait_for` doesn't just stop waiting: it **cancels** the work it gave up on. Cancelling is how you stop work that's no longer wanted, and you'll do it constantly: leaving a screen, pressing Stop, a newer search replacing an older one.

```python
task = asyncio.create_task(download())
...
task.cancel()                        # CancelledError is raised INSIDE download(), at its current await

async def download():
    try:
        ...
    except asyncio.CancelledError:
        ...                          # optional: note it, tidy up
        raise                        # always re-raise: whoever cancelled is waiting for it
    finally:
        ...                          # close the file, the connection: runs on cancel too
```

Three rules:

- Cancellation arrives **at an `await`**. Code with no `await` can't be cancelled until it reaches one.
- `CancelledError` is not an `Exception` (it's a `BaseException`), so `except Exception:` lets it through, on purpose. A bare `except:` would swallow it. Don't.
- `async with` blocks (httpx clients, streams) close themselves when cancelled. That's why they're everywhere in this module.
- In a Flet effect, a cancel often means **the component has gone**. Clean up connections and files in `except CancelledError` / `finally`, but don't set state there: there's nothing left to update, and closing the app prints `RuntimeError: An attempt to fetch destroyed session`.

### 1.5 Heavy work: in steps, or in a thread

`await` only helps while something is **waiting**. Code that **works** (a long loop, image processing, a big sort) or **blocks** (a library with no async version) freezes the loop, even inside an `async def`:

```python
async def on_click(e):
    count = count_primes(1_000_000)      # 1.5 s with no await: the app is frozen
```

| The problem                                       | The fix                                                           |
| ------------------------------------------------- | ----------------------------------------------------------------- |
| Waiting for the network or a timer                | `await` it (httpx `AsyncClient`, `asyncio.sleep`)                 |
| A library call that blocks (`sqlite3`, `requests`, reading a big file) | `await asyncio.to_thread(the_function, args...)` |
| Your own long loop                                | Do it **in steps**, with `await asyncio.sleep(0)` between steps; or `to_thread` |

**In steps** costs almost nothing extra, gives you a progress bar, and can be cancelled properly (the cancel arrives at the next `await asyncio.sleep(0)`).

**In a thread** is the least work for you. But a thread **can't be cancelled** from outside: cancelling the task only stops you waiting, and the thread runs to the end anyway. Example 03 shows both, and uses `asyncio.shield` to keep hold of an abandoned thread so it can report when it finishes.

> You'll meet `to_thread` again in Module 14: Python's `sqlite3` blocks.

### 1.6 Where async code lives in a Flet app

| Where                                | How                                                            | Cancelled when...                       |
| ------------------------------------ | -------------------------------------------------------------- | --------------------------------------- |
| An event handler                     | `async def on_click(e): ...` (Flet runs **each event as its own task**) | never, by Flet: it runs to the end |
| A background loop for a component    | `ft.use_effect(async_fn, [deps])`                              | a dependency changes, or the component leaves the screen |
| Work you start and may stop yourself | `task = asyncio.create_task(...)`, kept in a `use_ref`         | you call `task.cancel()`                |

The effect row is the one to remember. Flet's `use_effect` runs an `async` setup **as a task**. It cancels that task before running the effect again, and when the component unmounts. So a polling loop written as an effect can never outlive its screen:

```python
async def poll():
    while True:
        await refresh()
        await asyncio.sleep(every)

ft.use_effect(poll, [every])        # change `every`: the old loop is cancelled, a new one starts
```

A **plain** (non-async) handler runs directly on the loop, so anything slow inside it freezes the app. That's Module 12's frozen heartbeat. Use `async def` for any handler that waits.

### 1.7 Live data by polling

**Polling** means asking again every few seconds. It's simple, works through every proxy and firewall, and suits data that changes slowly (weather, occupancy, a timetable). Four details make a poller behave:

1. **Back off on failure.** When the server is struggling, asking every 2 s makes it worse. Double the wait after each failure in a row (2, 4, 8, 16 s…, with a cap), and go back to normal after a success. `backoff(failures, every, cap)` in `live_client.py` is one line.
2. **Never overlap.** A "Refresh now" tap while a poll is out sends a second request for the same thing. Guard the refresh with an `asyncio.Lock` (`if lock.locked(): return`).
3. **Pause while hidden.** Nobody's looking: save the battery, the data plan and the server. `await page.wait_until_visible()` returns at once while the app is visible, and waits while it's in the background. `page.app_visible` tells you which.
4. **Keep old data.** A failed update keeps the last good data, marked as old ("Couldn't update · showing 14:05"). Only a screen that never loaded shows just the error.

**Poll the data, tick the clock on the phone.** A bus timetable changes every few minutes, but its countdown changes every second. Fetch "the bus arrives at 14:09" every 30 s, and recompute "4 min" every second from the phone's clock. That needs no requests, and the screen moves smoothly.

### 1.8 Streams: `async for`

A **stream** is one request that stays open while the server sends things **as they happen**. The campus feed (`GET /feed`) sends one JSON object per line, for ever (a format called NDJSON). httpx reads it line by line:

```python
async with http.stream("GET", "/feed") as response:
    async for line in response.aiter_lines():
        item = json.loads(line)
```

`live_client.feed()` wraps that in an **async generator**: an `async def` that `yield`s. You read it with `async for`, and each time round the loop waits, letting the app run, until the next item arrives:

```python
async for item in feed(per_second=5):
    show(item)
```

To stop listening, **cancel** the task running the loop. The `async with` blocks inside close the connection, and the server sees the stream end.

**Too fast for the screen.** At 100 items a second, updating the screen for each one means 100 redraws a second, and nobody reads that fast. Put a **queue** between the reader and the screen:

```python
queue = asyncio.Queue()
# producer: just collects
async for item in feed():
    queue.put_nowait(item)
# consumer: five times a second, show everything that's waiting, in ONE update
while True:
    await asyncio.sleep(0.2)
    batch = [queue.get_nowait() for _ in range(queue.qsize())]
    if batch:
        show(batch)
```

| Polling                                   | Streaming                                          | Push (WebSockets, Module 17)              |
| ----------------------------------------- | -------------------------------------------------- | ----------------------------------------- |
| "Anything new?" every N seconds           | One open request; the server sends as things happen | Both sides send whenever they like        |
| Simple; works everywhere                  | Instant; one connection                            | Instant, two-way: chat, games, scoreboards |
| Slow-changing data                        | Feeds, logs, progress                              | Real-time, interactive                    |

### 1.9 Race conditions

The loop runs one thing at a time, so two handlers never run at the same instant. But each one can **pause at an `await`**, and others run meanwhile. Anything you read before an `await` may be out of date after it.

| Race                   | What happens                                                            | Fix                                                        |
| ---------------------- | ----------------------------------------------------------------------- | ---------------------------------------------------------- |
| **Lost update**        | `await ping(); set_count(count + 1)`: three quick taps all read `count = 0` | `set_count(lambda n: n + 1)`: the value **now** (Module 10) |
| **Double tap**         | Two taps send two orders before the button disables                     | A flag in a ref, checked and set **before** the first `await` |
| **Pile-up**            | Five refresh taps, five requests                                        | Ignore while one runs (a Lock), or cancel the old one      |
| **Stale answer**       | An old, slow answer lands after a newer one (Module 12)                 | Number the requests, or cancel the old one                 |
| **Stale closure**      | A long-running loop only ever sees the state from the render that started it | Keep what it needs in a **ref**, updated every render       |

The last one deserves a closer look, because it's the easiest to miss. An effect's loop runs for minutes. Its function was created during one render, so the variables it sees (`machines`, `watched`) are **that render's values, for ever**. The exercise's `App` keeps the latest values in refs (`latest.current = machines` on every render), so the loop always reads fresh ones.

It also shows a subtler race. Press Start on a machine while a poll is on its way. The poll's answer was prepared **before** you pressed Start, so it still says "free". Read `pending` in the exercise's `App` to see the fix.

### 1.10 Custom hooks

A **custom hook** is a plain function that calls hooks. Use it inside a component like any built-in hook. It packages state plus an effect, so every component that needs "the time, updated every second" or "this data, kept fresh" doesn't repeat the code:

```python
def use_clock(every=1):
    now, set_now = ft.use_state(datetime.now())

    async def tick():
        while True:
            await asyncio.sleep(every)
            set_now(datetime.now())

    ft.use_effect(tick, [every])
    return now

@ft.component
def Countdown(arrives_at):
    now = use_clock(1)               # this component re-renders each second; nothing else does
    return ft.Text(countdown_text(arrives_at, now))
```

The rules are those of any hook: call it at the top level of a component, always in the same order, never inside an `if`. Example 07's `use_live(fetch, every, paused, token)` is a bigger one: data, error, update time and a polling loop with back-off, in one line per card.

### 1.11 The server for this module

[`server/live_api.py`](server/live_api.py) is a FastAPI server whose data **changes while you watch**. Each endpoint takes a realistic while to answer (the weather is quick, the buses are slow). Start it in its own terminal and leave it running:

```bash
pip install -r requirements.txt
python server/live_api.py
```

Then open <http://127.0.0.1:8000/docs>.

| Option / parameter    | What it does                                                    |
| --------------------- | --------------------------------------------------------------- |
| `--port 8001`         | Another port. Then run the apps with `LIVE_API=http://127.0.0.1:8001` |
| `--host 0.0.0.0`      | Let your phone reach it (Module 12, section 1.12)               |
| `--latency 0`         | Answer at once (`2` = twice as slow)                            |
| `--fail-rate 0.3`     | Answer 30% of requests with "503 busy"                          |
| `?slow=3` on any URL  | Wait 3 more seconds before answering                            |
| `?fail=1` on any URL  | Answer "503 busy"                                               |

The last two let an app cause trouble on purpose without restarting the server. The examples' "Server trouble" switches use them.

### 1.12 New tools in this module

| Tool                                                                   | What it's for                                                  |
| ---------------------------------------------------------------------- | -------------------------------------------------------------- |
| `asyncio.gather(*coros, return_exceptions=True)`                       | Run concurrently; each result or its exception                 |
| `asyncio.as_completed(coros)`                                          | Each result as soon as it's ready                              |
| `asyncio.create_task(c)`, `task.cancel()`, `task.done()`               | Start work in the background; stop it                          |
| `asyncio.wait_for(c, timeout)`, `asyncio.TimeoutError`                 | Give up after a while (and cancel)                             |
| `asyncio.CancelledError`, `try/finally`                                | Clean up when cancelled; always re-raise                       |
| `asyncio.to_thread(f, *args)`                                          | Run a blocking or CPU-heavy function without freezing the app  |
| `await asyncio.sleep(0)`                                               | Let the loop breathe between steps of a long job               |
| `asyncio.shield(task)`                                                 | Stop waiting without cancelling the work itself               |
| `asyncio.Lock()`, `lock.locked()`, `async with lock:`                  | One at a time                                                  |
| `asyncio.Queue()`, `put_nowait`, `get_nowait`, `empty()`               | Hand items from a producer to a consumer                       |
| `async for`, async generators (`async def` + `yield`)                  | Read a stream item by item                                     |
| `http.stream("GET", url)`, `response.aiter_lines()`                    | httpx streaming                                                |
| `ft.use_effect(async_fn, [deps])`                                      | A background loop that's cancelled when deps change or the component goes |
| `page.app_visible`, `await page.wait_until_visible()`                  | Pause while the app is in the background                       |
| `page.on_app_lifecycle_state_change`, `e.state`                        | Hear "show", "hide", "resume"... yourself                      |
| Custom hooks (`use_clock`, `use_live`)                                 | Reuse state + effects                                          |
| `flet.canvas`: `cv.Canvas`, `cv.Path`, `ft.Paint`                      | Draw a sparkline                                               |

---

## 2. The examples

Start the server first, in its own terminal: `python server/live_api.py`. (Example 03 doesn't need it.)

| #   | File                                                                       | Topic                                                                   |
| --- | -------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| —   | [`server/live_api.py`](server/live_api.py)                                 | The server: live campus data, a stream, laundry machines                |
| —   | [`examples/live_client.py`](examples/live_client.py)                       | Data classes, `LiveError`, one function per endpoint, `feed()`, helpers (`python examples/live_client.py` checks them) |
| —   | [`examples/live_ui.py`](examples/live_ui.py)                               | `Heartbeat`, `use_clock`, `sparkline`, `dash_card`                      |
| 01  | [`examples/01_event_loop.py`](examples/01_event_loop.py)                   | A terminal tour: coroutines, gather, tasks, timeouts, cancelling, threads |
| 02  | [`examples/02_concurrent_loading.py`](examples/02_concurrent_loading.py)   | One by one vs all at once, drawn as a timeline; when one fails          |
| 03  | [`examples/03_cpu_and_threads.py`](examples/03_cpu_and_threads.py)         | Heavy work: on the loop, in steps, in a thread; a blocking library      |
| 04  | [`examples/04_polling.py`](examples/04_polling.py)                         | A polling effect: interval, back-off, no overlap, pause when hidden     |
| 05  | [`examples/05_streams.py`](examples/05_streams.py)                         | `async for` over a stream; batching with a Queue                        |
| 06  | [`examples/06_races.py`](examples/06_races.py)                             | Lost update, double tap, pile-up                                        |
| 07  | [`examples/07_campus_pulse.py`](examples/07_campus_pulse.py)               | **Campus pulse**: a live dashboard built on a custom hook               |

Example 01 is a plain script (`python examples/01_event_loop.py`); the others are apps (`flet run examples/02_concurrent_loading.py`).

---

### Example 01: The event loop, in the terminal

- Run it and read each step's output. The times on the left are the point.
- Steps 2 and 3: the same three fetches take 2.3 s one by one and 1.0 s with `gather`.
- Step 4: `time.sleep` inside `async def`. The ticker's dots **stop**, and the "concurrent" fetches take as long as one by one.
- Step 8: a download is cancelled mid-way. Find the three lines that prove `CancelledError` arrived at its `await` and `finally` still ran.
- Step 9: after the `gather` failed, "buses: answered" still prints. Why is that a problem?
- Step 10: the dots stop during `count_primes()`, and keep going during `to_thread`.

---

### Example 02: Loading a dashboard

- It loads **one by one** first. The timeline draws each request as a bar from when it was asked to when it was answered: a staircase, about 3 s in total.
- Choose **All at once** and press **Load**. The bars start together; the total is the longest bar.
- Switch on **Parking server down**. With **Each on its own**, three cards load and Parking shows its error. With **All or nothing**, the whole dashboard is an error.
- In **All or nothing** + **All at once**, look at the total (0.0 s: parking failed instantly) and at the other bars: they finish **after** the error. That's step 9 of Example 01, on screen.

---

### Example 03: Heavy work

- Press **On the loop**. The heart stops, and the "counting…" message never appears: the app couldn't redraw until the work was done.
- Press **In steps**: a progress bar, the heart keeps beating. Press **Cancel** halfway: the work really stops.
- Press **In a thread**, then **Cancel** quickly. The app stops waiting, but a moment later it reports that the thread "finished anyway": threads can't be stopped. Read how `asyncio.shield` makes that report possible.
- In the second card, compare **Call it directly** with **asyncio.to_thread** for a library that blocks.

---

### Example 04: Polling

- Watch the log: a poll every 5 s. Choose **2 s**: "Loop 1 was cancelled", then "Loop 2 started: every 2 s". Flet cancelled the old effect. (The new loop reports it: see the docstring for why the old one can't.)
- "Updated 3 s ago" counts up every second, but only that line re-renders: it's a tiny component with its own `use_clock`.
- Switch on **Server trouble**. The temperature greys out, the footer turns red, and the log shows the waits doubling: 4, 8, 16 s. Switch it off: back to normal.
- Tap ⟳ twice quickly: "skipped, a refresh is already running".
- Switch to another tab or app for ten seconds, then come back. The log says "Paused: the app is hidden", and the next poll only happens after you return.

---

### Example 05: Streams

- Press **Start**. Items arrive about twice a second. In the **server's** terminal: "a client started listening".
- Choose **100/s**. The server's terminal says the old stream closed and a new one started: changing a dependency cancelled the effect.
- Compare "lines received" with "screen updates" in **Every line** mode (the same) and **5× a second** (a few per second, however fast the lines come).
- Press **Stop**: "the stream closed after N lines".

---

### Example 06: Race conditions

- **Lost update.** Tap **Someone came in** three times quickly: Visitors 1. Switch on the fix, reset, repeat: 3.
- **Double tap.** Double-tap **Order a coffee**: the server has 2 orders. Clear, switch on the fix, double-tap again: 1.
- **Pile-up.** Tap **Refresh** five times quickly in each mode. Compare "requests sent", "answers used" and the server's count. In **Cancel old**, only one answer is used, but the server's count still went up by five. Why?

---

### Example 07: Campus pulse (practical application)

```text
  ┌──────────────────────────────┐
  │ Campus pulse            ⏸  ⟳ │   ⏸ stops everything; ⟳ refreshes every card now
  │ Live: each card keeps itself │
  │ ┌──────────────────────────┐ │
  │ │ ☀ Weather                │ │
  │ │ 15.8°C  Partly cloudy    │ │
  │ │ ╱╲_╱‾╲__╱╲_  last hour   │ │   sparkline on a Canvas
  │ │ Updated 7 s ago · 15 s   │ │   ticks on its own
  │ └──────────────────────────┘ │
  │ ┌──────────────────────────┐ │
  │ │ 🚌 Buses · Library stop  │ │
  │ │ (1) Downtown       7 min │ │   counts down every second,
  │ │     16:41 · 2 min late   │ │   fetched every 30 s
  │ │ Couldn't update: … ·     │ │   old data, marked as old
  │ │ showing 16:34:44         │ │
  │ └──────────────────────────┘ │
  │  Occupancy · Parking · Feed  │
  └──────────────────────────────┘
```

- Each card updates on its own schedule (weather 15 s, occupancy 10 s, buses 30 s, parking 20 s) and the feed streams. On a wide window the cards sit two to a row.
- Watch a bus countdown tick down every second, although the buses are fetched only every 30 s.
- Press ⏸: every footer says "Paused", the feed closes (check the server's terminal). Press ▶: everything fetches at once.
- **Stop the server.** Each card keeps its data, with a red "Couldn't update · showing …" footer; the feed says it's reconnecting. Start the server again: each card recovers by itself, as its back-off allows.
- Restart the server with `--fail-rate 0.3`: some cards fail now and then, and recover on the next try.
- Read `use_live`. It's the polling loop of Example 04, as a custom hook. Why does each card's first load happen "all at once" without a `gather` anywhere?

---

## 3. Common mistakes

| Symptom                                                         | Cause                                                              | Fix                                                                     |
| --------------------------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| `RuntimeWarning: coroutine ... was never awaited`; nothing happens | Called an `async def` without `await`                           | `await f()`, or `asyncio.create_task(f())`                              |
| The app freezes although the handler is `async def`             | `time.sleep`, a blocking library, or a long loop inside it         | `await asyncio.sleep`; `asyncio.to_thread`; steps with `await asyncio.sleep(0)` |
| A dashboard takes the sum of all the requests' times            | One `await` after another                                          | `asyncio.gather(...)`, or one task/effect per card                      |
| One failed request blanks the whole dashboard                   | Plain `gather` raised                                              | `return_exceptions=True`, or each card on its own                       |
| A screen you left keeps fetching (the server log shows it)      | A loop started with `create_task` and never cancelled              | Put the loop in `use_effect`, or cancel it in the effect's cleanup      |
| Stop is pressed but the work carries on                         | `except Exception` or a bare `except` swallowed `CancelledError`; or it's a thread | Re-raise `CancelledError`; work in steps instead of a thread |
| The app hangs for ever on one request                           | No timeout                                                         | `httpx` timeout, or `asyncio.wait_for(..., timeout)`                    |
| The server gets hammered while it's down                        | Polling at the normal rate after failures                          | Back off: `backoff(failures, every, cap)`                               |
| Two identical requests at once                                  | A manual refresh during a poll                                     | An `asyncio.Lock`; skip if `lock.locked()`                              |
| Three quick taps add one                                        | `set_x(x + 1)` after an `await`                                    | `set_x(lambda v: v + 1)`                                                |
| Two orders from a double tap                                    | Disabling the button is too slow                                   | A ref flag set before the first `await`                                 |
| A long-running loop uses old values                             | The loop's function belongs to an old render (stale closure)       | Read from refs updated every render; or put the values in the effect's deps |
| 100 screen updates a second; the app stutters                   | Updating the screen for every streamed item                        | Batch with a queue, a few times a second                                |
| The whole screen re-renders every second                        | The one-second clock is in the top component                       | Move the ticking text into its own small component (`use_clock`)        |
| A thread "can't be cancelled"                                   | It can't: cancel only stops waiting                                | Steps with `await` if it must be stoppable                              |
| `RuntimeError: An attempt to fetch destroyed session` when the app closes | A `set_...()` in an effect's `except CancelledError` or `finally` | Only clean up resources there; reset state when the effect next starts |
| `asyncio.TimeoutError` isn't caught on Python 3.10              | `except TimeoutError` (the same class only from 3.11)              | `except asyncio.TimeoutError`                                           |

---

## 4. Exercise: Laundry watch

**Goal:** which washers and dryers are free in each hall, right now, and a message when **your** load is done.

```text
  ┌──────────────────────────────┐        ┌──────────────────────────────┐
  │ Laundry watch              ⏸ │        │ ╭──────────────────────────╮ │
  │ Checked 4 s ago              │        │ │ Start W2 in Maple Hall?  │ │
  │ Maple Hall         2 of 6 free│       │ │ How many minutes?        │ │
  │ ┌───────┐┌───────┐┌───────┐  │        │ │ [ 1 ][ 30 ][ 45 ][ 60 ]  │ │
  │ │🧺 W1 🔔││🧺 W2  ││🧺 W3  │  │  ───▶  │ │ Someone else is using W2 │ │
  │ │12 min ││Free   ││Done   │  │        │ │         Cancel  [Start]  │ │
  │ └───────┘└───────┘└───────┘  │        │ ╰──────────────────────────╯ │
  │ Pine Hall          1 of 4 free│       │                              │
  │ Didn't answer: No answer     │        │                              │
  │ within 3 s · showing 16:42:20│        │                              │
  │ 🧺 W1 in Maple Hall is done! │        │                              │
  └──────────────────────────────┘        └──────────────────────────────┘
```

Start from [`exercise/laundry_watch.py`](exercise/laundry_watch.py), with the server running. The file **runs as it is**, with red TODO labels. The endpoints:

```text
GET  /laundry/halls                           the halls
GET  /laundry/halls/{id}/machines             one hall's machines
POST /laundry/machines/{id}/start?minutes=30  start a free machine (409 if not)
```

**Pine Hall** is slow, and every third answer takes about 6 s. Your app gives each hall 3 s, so you'll see Pine Hall time out now and then while the others carry on. That's the point.

### Part A: The async logic, without a screen

| TODO | What                                                                                          |
| ---- | --------------------------------------------------------------------------------------------- |
| A1   | `machine_from_json(data)`: a `Machine`, with `ends_at` a datetime or `None`                   |
| A2   | `status_text(machine, now)`: "Free", "Out of order", "Done", "Less than a minute", "12 min left" |
| A3   | `fetch_hall(http, hall_id)`: one hall's machines, washers first                               |
| A4   | `fetch_all(http, hall_ids, timeout)`: every hall **at once**, each with its own timeout       |
| A5   | `newly_finished(old, new, watched)`: watched machines that were running and now aren't        |
| A6   | `poll(fetch, on_result, every, sleep)`: the polling loop, with back-off when every hall fails |
| A7   | `start_machine(http, machine_id, minutes)`: POST, or raise `LaundryError`                     |

`get_halls()` is a worked example for A3 and A7.

```bash
python exercise/laundry_watch.py --test
```

The test brings its own pretend server, so it needs no network. It **times** A4: three halls that take 0.2 s each must finish in under 0.45 s together. A6 runs your loop with a fake `sleep` that records the waits, then cancels it. All 10 checks must **PASS** before Part B.

Once Part A passes, run the app: each hall says how many machines arrived (or why it didn't answer), before you've drawn a single tile.

### Part B: The app

```bash
flet run exercise/laundry_watch.py
```

| TODO | What                                                                                  | Skills                                                  |
| ---- | ------------------------------------------------------------------------------------- | ------------------------------------------------------- |
| B1   | `machine_tile`: a tappable tile, coloured by status, with a 🔔 when watched            | Containers and colour roles (Modules 03, 07)            |
| B2   | `hall_section`: name, "2 of 6 free", the hall's error (with old data), the tiles      | Keep old data, mark it as old (1.7)                     |
| B3   | `StatusLine`: "Checked 4 s ago", with its own one-second clock                        | An async effect; a component that ticks alone (Example 04) |
| B4   | `start_dialog`: how many minutes, the server's message, Start with a spinner          | `use_dialog` (Module 11)                                |
| B5   | `start_and_watch`: start the machine; a double tap must send **one** request          | A ref flag (Example 06), errors (Module 12)             |

`App` is provided. It loads the halls, runs your `poll()` in an effect with **one** httpx client for the loop's lifetime, and shows a SnackBar when `newly_finished()` reports a watched machine. Read it first, especially the comments on `latest`, `watching` and `pending`.

**To test the "done" message:** tap a free machine, choose **1** minute, and press Start. It's watched automatically. About a minute later: "🧺 W2 in Maple Hall is done!". Or tap any running machine to watch it.

**To test the 409:** open the dialog for a free machine, and before pressing Start, take it from another terminal (use the machine's id from `/laundry/halls/1/machines`):

```bash
curl -X POST "http://127.0.0.1:8000/laundry/machines/1/start?minutes=30"
```

### What to submit

1. `laundry_watch.py`
2. The output of `python exercise/laundry_watch.py --test` (10/10)
3. Three screenshots: all three halls with tiles; Pine Hall showing "Didn't answer … · showing …" with its old tiles; the "is done!" SnackBar
4. Short answers:
   - **a.** A4 gives each hall its own timeout. What would the user see if you used one `asyncio.wait_for` around the whole `gather` instead?
   - **b.** A6 backs off only when **every** hall fails. Why not whenever **any** hall fails?
   - **c.** `App` keeps `machines` and `watched` in refs (`latest`, `watching`) for `on_result`. What would go wrong if `on_result` used the state variables directly?
   - **d.** Read the comment on `pending` in `App`. Describe the race it prevents, step by step.

### Grading checklist

- [ ] `--test` passes 10/10
- [ ] Tiles show the label, an icon for washer/dryer, the status text, the right colour, and a 🔔 when watched
- [ ] Each hall shows "N of M free"; a hall that didn't answer keeps its old tiles and says so, in red, with the time
- [ ] A slow Pine Hall never delays the other halls
- [ ] The status line counts up every second without re-rendering the halls
- [ ] Starting a machine shows a spinner, then closes the dialog with a SnackBar; a 409 shows the server's message
- [ ] A fast double tap on Start sends one request
- [ ] A watched machine that finishes shows a SnackBar and loses its 🔔
- [ ] ⏸ stops polling (the server's log goes quiet); ▶ starts it again
- [ ] Written answers

**Stretch (optional):**
- **Remember what you watch** across restarts, with SharedPreferences (Module 07).
- **"Free soon" sorting:** in each hall, show free machines first, then by time left.
- **Pause when hidden:** add `await page.wait_until_visible()` to the loop (where?), and test it by switching tabs.
- **A summary card** at the top: the free washer and dryer nearest to finishing, across all halls.

---

## 5. Review questions

1. What's the difference between waiting and working? Which one does `await` help with, and why not the other?
2. `get_weather()` is an `async def`. What does `x = get_weather()` give you, and when does the request actually happen?
3. Four requests take 0.4, 0.6, 0.8 and 1.0 s. How long does loading take one by one, and with `gather`? Why?
4. What does `return_exceptions=True` change about `gather`? When would you want the opposite policy (TaskGroup)?
5. Where does `CancelledError` appear when you cancel a task? Why must you re-raise it, and why doesn't `except Exception` catch it?
6. A button counts primes for 2 seconds in an `async def` handler. What happens to the app, and what are two ways to fix it? Which one can be cancelled?
7. Why is a polling loop best written as an async `use_effect`? What happens to it when its dependencies change, or the screen goes away?
8. List four things a well-behaved poller does, and the reason for each.
9. A bus arrives at 14:09. Why fetch that every 30 s but redraw "4 min" every second? Where does each happen?
10. What's an async generator? How do you stop reading one, and what closes the connection?
11. A stream sends 100 items a second. Why not update the screen for each, and how does a queue help?
12. Explain the lost update in Example 06 step by step, and why `set_count(lambda n: n + 1)` fixes it.
13. Why isn't disabling a button enough to stop a double tap? What is?
14. What's a stale closure? How does the exercise's `App` avoid one in its polling loop?
15. What is a custom hook? Write the outline of `use_clock`.

---

## 6. Key terms

| Term                     | Meaning                                                                                       |
| ------------------------ | --------------------------------------------------------------------------------------------- |
| **Event loop**           | Runs one piece of code at a time, switching to another whenever the current one awaits        |
| **Coroutine**            | What calling an `async def` gives you: work that runs when awaited                            |
| **Task**                 | A coroutine the loop is running in the background; can be awaited or cancelled               |
| **Concurrency**          | Several things in progress at once, taking turns (not truly simultaneous)                     |
| **Blocking**             | Code that holds the loop without awaiting: `time.sleep`, a sync library, a long computation   |
| **CPU-bound / I/O-bound** | Limited by computing / by waiting for input and output (network, disk)                       |
| **Timeout**              | A limit on how long to wait                                                                   |
| **Cancellation**         | Stopping a task: `CancelledError` is raised at its current `await`                            |
| **Thread**               | Another line of execution; `to_thread` runs blocking code there; it can't be cancelled from outside |
| **Polling**              | Asking again every few seconds                                                                |
| **Back-off**             | Waiting longer after each failure in a row                                                    |
| **Stream**               | One open request that delivers items as they happen                                           |
| **Async generator**      | An `async def` that `yield`s; read with `async for`                                           |
| **NDJSON**               | Newline-delimited JSON: one JSON object per line                                              |
| **Producer / consumer**  | One task makes items, another uses them, with a queue between                                 |
| **Throttling / batching** | Doing something at most N times a second, collecting what arrived meanwhile                  |
| **Race condition**       | A bug that depends on the order in which concurrent things happen                             |
| **Lost update**          | Two updates both based on the same old value; one is lost                                     |
| **Stale closure**        | A function that still sees the variables from when it was created                             |
| **Custom hook**          | A function that calls hooks, packaging state and effects for reuse                            |
| **App lifecycle**        | Show, hide, pause, resume: whether the app is visible and in front                            |

---

## 7. Completion checklist

- [ ] Ran Example 01 and could explain every timing
- [ ] Saw the staircase and the "all at once" bars in Example 02, and the dashboard survive a failed source
- [ ] Froze the heart, then didn't, in Example 03; cancelled a thread and saw it finish anyway
- [ ] Watched the poller back off, skip an overlap, and pause while hidden in Example 04
- [ ] Compared lines received with screen updates in Example 05
- [ ] Caused and fixed all three races in Example 06
- [ ] Stopped and restarted the server under Example 07, and watched every card recover
- [ ] Exercise submitted

**Next:** [Module 14: Local Storage and SQLite](../T14-Local-Storage-and-SQLite/). Until now, everything an app knew was gone when it closed, or lived on a server. Next: keeping data on the device, in a real database, without freezing the app while it reads and writes. (Python's `sqlite3` blocks: remember `asyncio.to_thread`.)

## References

- [Python: Coroutines and tasks (`gather`, `create_task`, `wait_for`, `shield`, `to_thread`, cancellation)](https://docs.python.org/3/library/asyncio-task.html)
- [Python: Queues (`asyncio.Queue`)](https://docs.python.org/3/library/asyncio-queue.html)
- [Python: Synchronization primitives (`asyncio.Lock`)](https://docs.python.org/3/library/asyncio-sync.html)
- [Python: Developing with asyncio (common mistakes, debug mode)](https://docs.python.org/3/library/asyncio-dev.html)
- [Python: Exceptions (`CancelledError`, `TimeoutError`)](https://docs.python.org/3/library/asyncio-exceptions.html)
- [PEP 492: Coroutines with async and await syntax](https://peps.python.org/pep-0492/)
- [PEP 525: Asynchronous generators](https://peps.python.org/pep-0525/)
- [httpx: Async support (streaming responses)](https://www.python-httpx.org/async/)
- [httpx: Timeouts](https://www.python-httpx.org/advanced/timeouts/)
- [FastAPI: Custom responses (`StreamingResponse`)](https://fastapi.tiangolo.com/advanced/custom-response/)
- [FastAPI: Concurrency and async / await](https://fastapi.tiangolo.com/async/)
- [NDJSON specification](https://github.com/ndjson/ndjson-spec)
- [Flet: Async apps](https://docs.flet.dev/cookbook/async-apps/)
- [Flet: `Page` (`app_visible`, `wait_until_visible`, `on_app_lifecycle_state_change`)](https://docs.flet.dev/controls/page/)
- [Flet source: the `use_effect` hook](https://github.com/flet-dev/flet/blob/main/sdk/python/packages/flet/src/flet/components/hooks/use_effect.py)
- [Flet: `Canvas`](https://docs.flet.dev/controls/canvas/)
- [Flet: `ResponsiveRow`](https://docs.flet.dev/controls/responsiverow/)
