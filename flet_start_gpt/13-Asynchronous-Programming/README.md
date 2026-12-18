<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L13
name: L13
title: Asynchronous Programming
description: Coroutines, concurrent HTTP requests, polling, cancellation and stale responses.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 13 — Asynchronous Programming

<!-- progress:start -->
<p align="center"><img src="./images/progress-13.svg" width="600" alt="Tutorial series progress"></p>
<!-- progress:end -->

**Estimated time:** 120–150 minutes. **Prerequisites:** Lessons 00–12.

## 1. Setup

From this lesson directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows PowerShell activation: `.venv\Scripts\Activate.ps1`.

The Lesson 12 backend is included, with an additional asynchronous `/slow/{sensor}` endpoint. Stop the old server before starting this one:

```bash
python -m uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000/docs`. In a second activated terminal run the examples. Set `LAB_API_URL` if Python executes on a different host. See Lesson 12 for LAN configuration. The backend is unauthenticated and uses simulated data; do not expose it publicly.

## 2. Waiting is not computing

A network request spends much of its lifetime waiting for another computer. A coroutine can suspend while waiting and allow other coroutines to execute. This is cooperative multitasking, not necessarily parallel execution.

| Concept | Meaning |
|---|---|
| Synchronous | Caller waits for completion before continuing |
| Asynchronous | Work can suspend and resume later |
| Concurrent | Multiple operations make progress over overlapping intervals |
| Parallel | Operations execute simultaneously on separate execution resources |
| Coroutine | Suspendable computation produced by calling an async function |
| Task | Scheduled coroutine with a lifecycle |

![Cooperative event loop](images/event-loop.svg)

Calling an async function produces a coroutine object; it does not automatically execute the body. `await` runs or waits for an awaitable. Suspension occurs when the awaited operation actually needs to wait.

```python
import asyncio

async def greet():
    await asyncio.sleep(1)
    return "Hello"

async def main():
    message = await greet()
    print(message)

asyncio.run(main())
```

Use `asyncio.run()` at the entry point of a standalone script, not inside an already running Flet event loop.

## 3. Measure three execution strategies

![Timing comparison](images/timing.svg)

```bash
python examples/01_timing.py
```

The script compares three one-second jobs:

```python
# Blocking
for name in "ABC":
    time.sleep(1)

# Sequential asynchronous
for name in "ABC":
    await job(name)

# Concurrent asynchronous
results = await asyncio.gather(*(job(n) for n in "ABC"))
```

Expected approximate durations: 3, 3, and 1 seconds respectively. Actual times vary. Sequential await yields to other tasks but does not overlap these three jobs. `gather` returns results in input order, not completion order.

**Experiment:** change the delay for one job to two seconds. Predict both durations before running. Why is concurrent time approximately the maximum rather than the sum?

Async does not accelerate CPU-intensive loops. A blocking call inside an async handler can block the event loop. For blocking I/O on native Python, consider `asyncio.to_thread`; CPU-intensive Python work may need processes or native code. Thread availability varies by platform, especially browser-based Python.

## 4. Async Flet handlers

```bash
flet run examples/02_responsive.py
```

Press Wait, then Count repeatedly while waiting. The count should remain responsive.

```python
async def wait(e):
    slow.disabled = True
    status.value = "Waiting..."
    page.update()
    try:
        await asyncio.sleep(3)
        status.value = "Finished"
    finally:
        slow.disabled = False
        page.update()
```

Flet supports synchronous and asynchronous handlers. Synchronous handlers may execute in worker threads; do not assume every synchronous handler freezes the GUI. The danger demonstrated here is blocking the async event loop. Disable duplicate actions before the first await, and restore controls in finally.

**Experiment:** temporarily replace `await asyncio.sleep(3)` with `time.sleep(3)` (import time). Compare Count behavior, then restore the original code.

## 5. Concurrent HTTP requests

The new endpoint simulates I/O latency using `await asyncio.sleep(delay)`. The default delay is one second, with a permitted range of zero to five seconds. Sensor names are temperature, humidity and light. Readings are fixed for repeatable experiments.

```bash
python examples/03_http.py
```

```python
async with httpx.AsyncClient(base_url=BASE_URL, timeout=6) as client:
    response = await client.get("/slow/temperature")
    response.raise_for_status()
    print(response.json())
```

Reuse a client across related requests so connections can be pooled. The async context manager closes the client. HTTPX timeouts apply to network phases, not necessarily the total elapsed time; use `asyncio.wait_for` or `asyncio.timeout` for a separate overall deadline.

The shared helper in `examples/async_api.py` performs three independent requests:

```python
async def snapshot(client):
    results = await asyncio.gather(
        *(reading(client, s) for s in SENSORS),
        return_exceptions=True
    )
    return dict(zip(SENSORS, results))
```

With `return_exceptions=True`, individual failures become result entries. Inspect each entry before using it. Cancellation of the parent gather still propagates to unfinished children. Without this option, gather propagates the first exception by default; other tasks are not automatically cancelled just because one fails.

The sample uses no automatic retries. Lesson 12's warning still applies: a timeout does not prove a write failed. Do not blindly repeat a checkout POST.

## 6. Background polling and cancellation

![Polling cycle](images/polling.svg)

```bash
flet run examples/05_polling.py
```

Start launches a background coroutine using `page.run_task(poll, generation)`. Stop cancels the returned future. Repeated Start presses do not intentionally launch additional polling loops. Each iteration fetches all three readings concurrently, updates successful values, marks failed values stale, and waits two seconds before the next iteration. This is a fixed delay after completion, not a fixed-rate two-second schedule.

![Cancellation lifecycle](images/cancellation.svg)

```python
async def poll(token):
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=6) as client:
        while token == generation:
            results = await snapshot(client)
            if token != generation:
                return
            # Render successful values and mark failures.
            await asyncio.sleep(2)
```

Cancellation is cooperative: it is delivered at an await point. Let `CancelledError` propagate after cleanup. The context manager closes the HTTP client. The example cancels on disconnect and uses a generation counter to prevent late updates from a stopped task. A reconnect does not automatically restart polling.

**Experiments:** Start twice, Stop during a request, restart, stop the backend during polling, restart the backend. Observe whether the last successful readings remain visible. Test on desktop before trying a physical device.

## 7. Race conditions and stale responses

![Latest request wins](images/stale.svg)

A search for `l` might finish after a newer search for `lab`. If both callbacks render unconditionally, the old result overwrites the new one.

```bash
python examples/04_latest.py
```

```python
token = latest.begin()
results = await search(query)
if latest.current(token):
    render(results)
```

The generation number identifies the latest request. It does not cancel network traffic; cancellation and debouncing can reduce wasted work. Async code can have race conditions even on one thread because execution interleaves at await points. For shared invariants spanning awaits, consider `asyncio.Lock`; for server inventory, enforce constraints on the server. Never hold a blocking threading lock across an await.

## 8. Test the logic without a GUI

```bash
python -m unittest discover -s tests -v
```

The tests use `IsolatedAsyncioTestCase`, HTTPX ASGITransport and MockTransport. No live server is required. The concurrency test uses an event barrier rather than fragile timing thresholds. Tests cover endpoint validation, existing CRUD availability, partial failure, overlapping requests, cancellation and stale tokens.

## 9. Mini-lab: Asynchronous Equipment Checkout

Extend Lesson 12's equipment application. Use the existing equipment backend from your previous assignment, or adapt the supplied device backend. The starter file provides a polling state skeleton, not a finished solution.

Requirements:

- Replace synchronous inventory GET requests with AsyncClient.
- Provide Start, Stop and manual Refresh controls.
- Maintain at most one active polling loop; coordinate manual refresh with polling.
- Preserve the last successful inventory on failure and label it stale.
- Keep search and navigation responsive during network delays.
- Reject outdated results using generation tokens or an equivalent policy.
- Cancel polling when leaving the relevant screen or disconnecting.
- Disable duplicate checkout submissions and reconcile ambiguous write failures.
- Write at least five tests, including partial failure or transport failure, cancellation and stale results.

Acceptance matrix:

| Scenario | Expected behavior |
|---|---|
| Start twice | No duplicate polling loop |
| Stop during request | No late render after Stop |
| Backend unavailable | Error shown, old inventory retained |
| Backend recovers | Next successful refresh clears stale status |
| Search changes during fetch | Older response cannot replace newer results |
| Checkout timeout | No automatic duplicate write |
| Leave screen | Polling cancelled |

Submit source, instructions, measured sequential/concurrent timings, and screenshots showing loading, success and failure. Explain where Python executes and which URL it uses.

## 10. Common mistakes

| Mistake | Correction |
|---|---|
| Calling async function without awaiting | Await or schedule it |
| time.sleep in async handler | Use asyncio.sleep |
| Await each independent request in a loop | Consider gather |
| Start polling on every render | Track task lifecycle |
| Ignore exceptions returned by gather | Inspect each result |
| Catch cancellation and continue forever | Clean up and propagate |
| Treat old readings as current | Label stale data |
| Retry all writes automatically | Reconcile ambiguous outcomes |

## 11. Review questions

1. Why can asynchronous execution improve responsiveness without reducing sequential elapsed time?
2. What happens when a coroutine reaches a pending awaitable?
3. How does gather order its results?
4. Why is cancellation not a guarantee that a remote write was rolled back?
5. How can a single-threaded event loop exhibit a race condition?
6. When is a thread or process a better choice than a coroutine?
7. Why does the polling loop wait after each request batch?

## References

- [Python asyncio](https://docs.python.org/3/library/asyncio.html)
- [HTTPX async support](https://www.python-httpx.org/async/)
- [Flet async apps](https://docs.flet.dev/cookbook/async-apps/)
- [FastAPI concurrency](https://fastapi.tiangolo.com/async/)

Next: Lesson 14 — Persistence. Replace temporary server-side records with durable storage.
