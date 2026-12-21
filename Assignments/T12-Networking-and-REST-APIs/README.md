<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T12-Networking-and-REST-APIs
name: T12-Networking-and-REST-APIs
title: Networking and REST APIs
description: Clients and servers; HTTP methods, status codes, headers and JSON; a
  FastAPI server to talk to; httpx and why a Flet app must await its requests; loading,
  error, empty and done states; search with debounce and a stale-answer guard; two
  kinds of failure, timeouts and retries; create, update and delete, waiting or optimistic;
  the server has the final say; reaching your laptop from a phone; build a FastAPI
  client.
category: Assignments
date_due:
  month: 3
  day: 29
  year: 2027
  hour: 2359
```

</details>

# Module 12: Networking and REST APIs

<center><img src="./images/progress-12.svg" width="600"></center>

**Practical application:** FastAPI client (Club events)

> **Time:** 5 hours
> **You need:** Module 05 (`use_state`, `use_effect`), Module 06 (forms), Module 07 (SharedPreferences), Module 10 (refs, lists, frozen dataclasses) and Module 11 (dialogs, sheets, SnackBars, banners). Until now, every app kept its data in its own memory. In this module the data lives on a **server**, and the app has to ask for it, wait for it, and cope when it doesn't come.

---

## Learning objectives

By the end of this module you can:

1. Explain what a **request** and a **response** are, and read one: method, URL, headers, body, status code.
2. Use the right **HTTP method** for reading, creating, changing and deleting, and say what the common **status codes** mean.
3. Run a **FastAPI** server and explore it with its `/docs` page.
4. Fetch data with **httpx** and explain why a Flet app must use `httpx.AsyncClient` and `await`.
5. Design the four states of every screen that fetches: **loading, error, empty, done**.
6. Search as the user types with a **debounce** and a **stale-answer guard**.
7. Tell the two kinds of failure apart (**an error status** vs **no answer at all**), and turn both into one message for people.
8. Choose a **timeout**, and **retry** only what is safe to repeat.
9. Create, update and delete, either **waiting for the server** or **optimistically**, and show the server's field errors under the right fields.
10. Point an app on a phone at a server on your laptop.

---

## 1. Background

### 1.1 Clients and servers

Most apps on your phone are **clients**: the data they show (messages, timetables, prices) lives on a **server** somewhere else, shared by everyone. The app sends a **request** over the network, and the server sends back a **response**.

```text
   your app (client)                                  server
  ┌──────────────────┐   GET /events?when=upcoming   ┌──────────────┐
  │                  │ ────────────────────────────▶ │              │
  │   Club events    │                               │  campus_api  │
  │                  │ ◀──────────────────────────── │   (FastAPI)  │
  └──────────────────┘   200 OK  [{"id": 1, ...}]    └──────────────┘
```

A **REST API** is a server that organises its data as **resources**, each with a URL, and uses the HTTP **methods** to act on them. You don't need any theory beyond that: a URL names the thing, a method says what to do to it.

This module brings its own server, [`server/campus_api.py`](server/campus_api.py), so nothing depends on a website that might change or go down. Start it in **its own terminal** and leave it running while you work:

```bash
pip install -r requirements.txt          # adds httpx, fastapi and uvicorn
python server/campus_api.py
```

Then open <http://127.0.0.1:8000/docs>. FastAPI draws a page listing every endpoint, with a **Try it out** button for each. Use it whenever you wonder what the server really sends back. The server's terminal logs every request it gets, too.

| Option            | What it does                                                    |
| ----------------- | --------------------------------------------------------------- |
| `--port 8001`     | Another port, if 8000 is taken                                  |
| `--host 0.0.0.0`  | Let other devices (your phone) reach it: see 1.12               |
| `--delay 1.5`     | Wait 1.5 s before every answer: a slow network                  |
| `--fail-rate 0.3` | Answer 30% of requests with "503 busy": a flaky one             |

The data lives in memory, so restarting the server resets it. That's on purpose: storing data is Module 14.

### 1.2 Requests and responses

A **request** is a method, a URL, some headers and maybe a body. A **response** is a status code, some headers and maybe a body.

```text
POST /events HTTP/1.1                        HTTP/1.1 201 Created
Host: 127.0.0.1:8000                         content-type: application/json
X-API-Key: club-secret
content-type: application/json               {"id": 10, "title": "Board games",
                                              "starts_at": "2026-12-18T18:00:00",
{"title": "Board games",                      "location": "Library", "capacity": 12,
 "starts_at": "2026-12-18T18:00",             "going": 0}
 "location": "Library", "capacity": 12}
```

| Method   | Means                     | Example                  | Safe to repeat? |
| -------- | ------------------------- | ------------------------ | --------------- |
| `GET`    | Read                      | `GET /events/3`          | Yes             |
| `POST`   | Create (or "do this")     | `POST /events`           | **No**: twice makes two |
| `PATCH`  | Change some fields        | `PATCH /events/3`        | Usually         |
| `PUT`    | Replace the whole thing   | (not used here)          | Yes             |
| `DELETE` | Delete                    | `DELETE /events/3`       | Yes: gone is gone |

"Safe to repeat" has a name: **idempotent**. Doing it twice leaves the server the same as doing it once. It matters when you retry (1.9).

| Status | Name                 | In this module                                         |
| ------ | -------------------- | ------------------------------------------------------ |
| 200    | OK                   | Here's what you asked for                              |
| 201    | Created              | Made it; the body is the new thing, with its id        |
| 204    | No Content           | Done (a DELETE); there's no body                       |
| 400    | Bad Request          | The request itself makes no sense                      |
| 401    | Unauthorized         | Missing or wrong API key                               |
| 404    | Not Found            | No such event (maybe it was deleted)                   |
| 409    | Conflict             | Clashes with the current state: the event is full; the room is taken |
| 422    | Unprocessable        | The data is wrong: the body says which fields          |
| 429    | Too Many Requests    | Slow down                                              |
| 500    | Internal Server Error | A bug on the server                                   |
| 503    | Service Unavailable  | Busy or down for a moment                              |

The first digit is the rule: **2xx** worked, **4xx** the request was wrong (don't just send it again), **5xx** the server had trouble (later might work).

### 1.3 JSON, and dates as strings

The bodies are **JSON**: text that looks like Python dicts and lists. `response.json()` turns it into Python objects. JSON has strings, numbers, `true`/`false`, `null`, lists and objects, and **no dates**. A date travels as a string, usually ISO 8601, and you convert it at the edge:

```python
data = response.json()                                # {"starts_at": "2026-12-18T18:00:00", ...}
starts = datetime.fromisoformat(data["starts_at"])    # a real datetime
body = {"starts_at": starts.isoformat(timespec="minutes")}   # back to a string to send
```

Do the converting **in one place**, as soon as the data arrives, into a frozen dataclass (Module 10). The rest of the app works with `Event` objects and never sees a raw dict. That's [`campus_client.py`](examples/campus_client.py)'s `event_from_json()`.

### 1.4 Query parameters, headers and an API key

**Query parameters** come after `?` in the URL, and narrow down a read: `GET /events?q=pizza&when=upcoming`. Let httpx build them, so spaces and `&` are escaped for you:

```python
await http.get("/events", params={"q": "pizza & code", "when": "upcoming"})
```

**Headers** carry information about the request. This server wants one for anything that changes events: `X-API-Key: club-secret`. Without it, the answer is **401**.

```python
headers = {"X-API-Key": api_key}
```

An API key in an app you **ship** is not a secret: anyone can unzip the app and read it. Real apps sign users in and get a token that belongs to that user. Here the key is a **setting** the organiser types in (Example 06), never a line of code.

### 1.5 httpx, and why every request is awaited

[httpx](https://www.python-httpx.org/) sends requests. It has two styles:

```python
# Synchronous: fine in a script (Example 01)
response = httpx.get("http://127.0.0.1:8000/events")

# Asynchronous: what a Flet app must use
async with httpx.AsyncClient(base_url=BASE_URL, timeout=5) as http:
    response = await http.get("/events")
```

Why? Flet runs a plain (non-async) handler **directly on the event loop**, the same loop that keeps the app alive. While `httpx.get()` waits for the network, nothing else can happen: no redraws, no taps, no animations. Example 02 shows it: press **Blocking** and the heartbeat stops for three seconds, and even the "waiting…" text never appears, because the screen can't redraw until the handler returns.

With `await`, the handler **pauses** while it waits, and the loop gets on with everything else. Rule for the rest of the course: **every request in a Flet app is awaited**, in an `async def` handler or an async `use_effect`.

One more thing follows from this. Flet runs **each event as its own task**, so if the user taps twice, two handlers can be waiting at once, and their answers can come back **in either order**. Section 1.7 deals with that.

### 1.6 Four states: loading, error, empty, done

When a screen first draws, the data isn't there yet, and it may never come. Every screen that fetches has four states, and you design **all four**:

| State       | Show                                                      |
| ----------- | --------------------------------------------------------- |
| **loading** | A spinner, and a word about what's coming                 |
| **error**   | What went wrong, in plain words, and a **Retry** button   |
| **empty**   | It worked, but there's nothing: say so ("No events match “xyz”") |
| **done**    | The data                                                  |

```python
status, set_status = ft.use_state("loading")

async def load():
    set_status("loading")
    try:
        set_events(await api.events())
        set_status("done")
    except ApiError as error:
        set_error(error.message)
        set_status("error")

ft.use_effect(load, [])          # once, when the screen appears
```

After the first load, don't blank the screen to refresh. Keep the old data and show a thin `ProgressBar` while the new data comes (Example 06).

### 1.7 Searching as you type: debounce and stale answers

Sending the search box to the server on every keystroke raises two problems.

1. **Too many requests.** "hack night" is ten keystrokes. A **debounce** waits until typing pauses (0.3 s is typical) and sends only then.
2. **Answers out of order.** "h" is sent, then "ha". If "h" is slow and "ha" is fast, "h" arrives **last** and replaces the right results with the wrong ones. The box says "ha"; the list shows results for "h".

One fix solves both: number each search in a **ref**, and give up whenever a newer one has started.

```python
latest = ft.use_ref(0)

async def search(q):
    latest.current += 1
    mine = latest.current
    await asyncio.sleep(0.3)                 # debounce
    if mine != latest.current:
        return                               # typed more: give up
    result = await api.events(q=q)
    if mine != latest.current:
        return                               # a newer search started: ignore this answer
    set_events(result)
```

A ref, not state: it changes without a re-render, and every waiting handler sees the new value at once (Module 10's infinite-scroll guard). The same guard protects any load that can be started again before it finishes: switching rooms or days in the exercise, for instance.

**Server or phone?** If there are a few hundred items, fetch them all once and filter on the phone: instant, and it works offline (Example 06). If there are thousands, or the data is private per user, search on the server (Example 03).

### 1.8 When things go wrong: two kinds of failure

On a phone the network fails all the time: a lift, a tunnel, campus Wi-Fi that wants you to log in first. There are two kinds of failure, and httpx reports them differently:

| Kind                         | How httpx tells you                                   | Examples                         |
| ---------------------------- | ----------------------------------------------------- | -------------------------------- |
| **The server answered**, with an error status | A normal response: `response.is_error`, `response.status_code` | 401, 404, 409, 422, 500, 503 |
| **No answer at all**         | An **exception**: `httpx.ConnectError`, `httpx.TimeoutException` (both are `httpx.HTTPError`) | Server down, wrong address, offline, too slow |

And a third, sneakier one: an answer that isn't what you expected, such as the Wi-Fi's HTML login page where you expected JSON. `response.json()` raises `ValueError`.

`campus_client.py` turns **all** of these into one exception, `ApiError`, with a `message` for people, the `status` (or `None` when there was no answer), and `fields` for a 422. The app needs one `except` per request:

```python
try:
    await api.rsvp(event.id)
except ApiError as error:
    show(error.message)            # "Sorry, this event is full"
```

Use the server's own words when it sends them (`{"detail": "Sorry, this event is full"}`), and plain words when it doesn't. "Can't reach the server at http://127.0.0.1:8000. Is it running?" helps; "ConnectError: [Errno 61]" doesn't.

**Where to show it** depends on what went wrong (Module 11's "quietest message that works"):

| What went wrong               | Show it                                              |
| ----------------------------- | ---------------------------------------------------- |
| One field is wrong (422)      | Under that field                                     |
| "That didn't work" (409, 404) | A SnackBar, in the server's words                    |
| "Nothing works" (no server)   | In place of the content, with Retry; or, if there is old data, a Banner above it |

### 1.9 Timeouts and retries

A request with no **timeout** can wait for ever. httpx waits 5 s by default; pick a number on purpose. Too short, and slow-but-fine answers fail; too long, and people stare at a spinner.

```python
httpx.AsyncClient(base_url=BASE_URL, timeout=5)
```

**Retrying** helps with no answer, 503 and 429, and only for requests that are **safe to repeat**. If a POST's answer is lost, a retry may create the thing **twice**. `retrying()` in `campus_client.py` tries up to three times, waiting longer each time (0.5 s, then 1 s): **exponential backoff**, so a struggling server isn't hammered.

```python
events = await retrying(lambda: api.events(when="all"))     # a read: fine to retry
await api.create_event(...)                                   # a write: never automatically
```

### 1.10 Changing data: wait, or guess?

Two ways to update the screen after a POST, PATCH or DELETE:

| Wait for the server ("pessimistic")                       | Guess, then check ("optimistic")                         |
| --------------------------------------------------------- | -------------------------------------------------------- |
| The button spins; the dialog stays open until the answer  | The screen changes **at once**; the request goes after   |
| Success: close, and show the **server's** version (it has the real id) | Failure: put it back, and say why           |
| Failure: keep what the user typed, show the error         |                                                          |
| Forms, bookings, payments: failure is likely or matters   | Likes, ticks, "I'm going": success is likely and easy to undo |

An optimistic change needs a **rollback**: remember the old value before you change it. With updater functions (Module 10) the rollback doesn't undo anything else that changed meanwhile.

**PATCH only what changed.** Compare the edited draft with the original and send just the differences. Less to send, and you don't overwrite a field someone else changed.

### 1.11 The server has the final say

Check in the app only what's needed to press Save (a title, a name). The server checks everything, because other apps talk to it too, and it knows things the app doesn't (how many people are already going). A 422 answer says which fields are wrong:

```json
{"detail": [{"loc": ["body", "capacity"], "msg": "12 people are already going"},
            {"loc": ["body", "starts_at"], "msg": "That's in the past"}]}
```

`campus_client` turns that into `error.fields = {"capacity": "12 people are already going", "starts_at": "That's in the past"}`, and the form shows each one under its field. A **409** is different: the data was fine, but it clashes with the current state ("Overlaps Ada's booking, 09:00-11:00"). Show the message, and **reload**: someone else got there first, so the screen is out of date.

### 1.12 From a phone: reaching your laptop

`127.0.0.1` means "this machine". On your laptop that's the laptop; on a phone it's **the phone**. To test on a real device:

1. Start the server so other devices can reach it: `python server/campus_api.py --host 0.0.0.0`
2. Find your laptop's address on the Wi-Fi: **macOS** `ipconfig getifaddr en0`; **Windows** `ipconfig` (IPv4 Address); **Linux** `hostname -I`. Say it's `192.168.1.20`.
3. Point the app at `http://192.168.1.20:8000`: in Example 06's ⚙ Settings, or with `CAMPUS_API=http://192.168.1.20:8000` before `flet run`.

| Where the app runs           | Server address                                         |
| ---------------------------- | ------------------------------------------------------ |
| Desktop or browser, same laptop | `http://127.0.0.1:8000`                             |
| Android emulator             | `http://10.0.2.2:8000` (the emulator's name for your laptop) |
| iOS simulator                | `http://127.0.0.1:8000` (it shares the Mac's network)  |
| A real phone, same Wi-Fi     | `http://<laptop's IP>:8000`, server started with `--host 0.0.0.0` |

If the phone can't connect: both devices on the **same** network (campus Wi-Fi often blocks device-to-device traffic: a phone hotspot works), and the laptop's firewall allows Python. Test by opening `http://192.168.1.20:8000/docs` in the phone's browser first.

Two things you **won't** run into here, and one you will later:
- **CORS** errors are a browser rule for JavaScript. In a Flet app, the requests are made by Python, so there are none, even in `flet run --web`.
- **Plain `http://`** works on your desk. Android and iOS block unencrypted HTTP in **built** apps unless you allow it; real servers use `https://`. That's Module 19 (Deployment).

### 1.13 New tools in this module

| Tool                                                                      | What it's for                                                   |
| ------------------------------------------------------------------------- | --------------------------------------------------------------- |
| `python server/campus_api.py`, `/docs`                                    | The module's server, and its try-it-out page                    |
| `httpx.get(url, params=, headers=, json=, timeout=)`                      | A request, synchronously (scripts only)                         |
| `async with httpx.AsyncClient(base_url=, timeout=) as http`               | A client for awaited requests (apps)                            |
| `await http.get / post / patch / delete(path, params=, json=, headers=)`  | Send one                                                        |
| `response.status_code`, `.is_error`, `.json()`, `.headers`, `.text`       | Read the answer                                                 |
| `response.raise_for_status()`                                             | Raise `httpx.HTTPStatusError` for 4xx and 5xx                   |
| `httpx.HTTPError`, `ConnectError`, `TimeoutException`                     | No answer at all                                                |
| `httpx.MockTransport(handler)`                                            | A pretend server, for tests                                     |
| `datetime.fromisoformat(s)`, `dt.isoformat(timespec="minutes")`           | Dates in and out of JSON                                        |
| `ft.use_ref(0)` as a counter                                              | The stale-answer guard                                          |
| `asyncio.sleep(0.3)` before a request                                     | Debounce                                                        |
| `ft.use_effect(async_fn, [deps])`                                         | Load when the screen appears, and again when `deps` change      |
| `ft.Chip(label=, leading=, selected=, on_select=)`                        | One choice of several, as a chip (the exercise)                 |
| FastAPI: `@app.get`, `HTTPException(status_code=, detail=)`               | How the server is written (read it; you won't write one yet)    |

---

## 2. The examples

Start the server first, in its own terminal, and keep it running: `python server/campus_api.py`. The examples look for it at `http://127.0.0.1:8000`; set `CAMPUS_API` to use another address.

| #   | File                                                                         | Topic                                                                      |
| --- | ---------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| —   | [`server/campus_api.py`](server/campus_api.py)                               | The server: club events, study rooms, and some misbehaving demo endpoints  |
| —   | [`examples/campus_client.py`](examples/campus_client.py)                     | `Event`, `ApiError`, `CampusClient`, `retrying()` (`python examples/campus_client.py` checks them) |
| 01  | [`examples/01_http_basics.py`](examples/01_http_basics.py)                   | A terminal script: methods, status codes, JSON, params, the API key, errors |
| 02  | [`examples/02_loading_states.py`](examples/02_loading_states.py)             | Why async (the frozen heartbeat); loading, error, empty and done           |
| 03  | [`examples/03_search_and_detail.py`](examples/03_search_and_detail.py)       | Server search, debounce, the stale-answer bug and its fix; a detail sheet  |
| 04  | [`examples/04_errors_and_timeouts.py`](examples/04_errors_and_timeouts.py)   | Every kind of failure, its message, and where to show it; retrying        |
| 05  | [`examples/05_create_update_delete.py`](examples/05_create_update_delete.py) | POST, PATCH, DELETE; waiting vs optimistic; the server's field errors      |
| 06  | [`examples/06_club_events.py`](examples/06_club_events.py)                   | **Club events**: a complete client, with settings and offline mode         |

Examples 02-06 are apps (`flet run examples/02_loading_states.py`); 01 is a plain script (`python examples/01_http_basics.py`).

---

### campus_client.py: one place for the API

Read this before the apps. It has three layers, each with one job:

```text
httpx            sends a request, gets a response (status, headers, body)
CampusClient     knows the API: which URL, method and body; JSON → Event; failures → ApiError
your app         shows Events, and error.message when something fails
```

The apps never see httpx, JSON or status codes. If the API changes, only this file does. Run it with `python examples/campus_client.py`: its self-test uses `httpx.MockTransport`, a pretend server, so it needs no network. The exercise's tests work the same way.

---

### Example 01: HTTP in the terminal

- Run it and read each step. Watch the **server's** terminal at the same time: every request appears there.
- Step 3 asks for event 999: **404**. httpx doesn't raise for that. It's a perfectly good response that happens to say "not found". `raise_for_status()` turns it into an exception if you want one.
- Step 4 tries to create an event **without** the key (401), then with it (201). Note the new event's `id`: the server chose it.
- Step 5 sends bad data twice. Both answers are 422, in the same shape: a list of problems, each with the field it's about.
- Stop the server and run it again: it tells you how to start it and stops. That's `ConnectError`.
- Open <http://127.0.0.1:8000/docs> and send the same requests with **Try it out**.

---

### Example 02: Loading, error, empty, done

- Press **Blocking**. The heart stops beating for three seconds, and the "waiting…" text never appears. Press **Async**: the heart keeps going. That's 1.5 on screen.
- Switch on **Slow network (adds 2 s)** and press ⟳: the loading state. Switch on **Server down (wrong address)**: the error state, in plain words, with Retry. Switch on **Search for nonsense (no results)**: the empty state.
- Find the four branches in `App`. Which state would the user see if you forgot the `except`?

---

### Example 03: Search and a detail sheet

- Type `pizza`: one request, 0.3 s after you stop typing. The server's log shows it.
- Switch on **Short searches are slow** and switch **off** **Ignore stale answers**. Clear the box and type `ha` quickly. The status line turns red: "4 results for “h”", under a box that says "ha". Switch the guard back on and try again: fixed.
- Use **Upcoming / Past / All**: a second query parameter.
- Tap an event: the sheet fetches it again by id, so it's fresh. In another terminal, delete that event (`curl -X DELETE -H "X-API-Key: club-secret" http://127.0.0.1:8000/events/4`), then press ⟳ in the sheet: "This event no longer exists."

---

### Example 04: When things go wrong

- Tap each case. The card shows the status, `error.message`, any `fields`, how long it took, and **where** an app should show it.
- Compare **404**, **Server down** and **Too slow**. One has a status; two don't. Which ones would a retry fix?
- **Not JSON** returns a web page. Without the check in `_json()`, `response.json()` would crash the handler.
- **Retry (flaky server)**: the log shows 503, 503, then 200, with the waits growing. Read `retrying()` and `worth_retrying()`.

---

### Example 05: Create, update, delete

- Press **+**. Leave the title empty: Save stays disabled (the app checks that much). Fill it in, set a capacity of **0**, and save: the server's 422 message appears **under** Capacity.
- Switch on **Slow network** and save a good event: the button spins and the fields lock until the answer. That's "waiting".
- Press ♡ on **Pizza and Pull Requests** (it's full). The count goes to 41/40 at once, then back to 40/40, with the server's reason. That's "optimistic" with a rollback.
- Switch off **Send API key** and try to save or delete: **401**, shown in the form.
- Edit **Intro to Flet workshop** (12 going) and set the capacity to 5: "12 people are already going", under Capacity. Change only the location and save: "Saved 1 change". PATCH sent one field.

---

### Example 06: Club events (practical application)

```text
  ┌──────────────────────────────┐        ┌──────────────────────────────┐
  │ Club events            ⟳  ⚙ │        │ ⚠ Offline · showing events   │
  │ [🔍 Search                 ] │        │   from 14:05. Can't reach…   │
  │ [Upcoming][Going (1)][ Past ]│        │           Settings    Retry  │
  │ ┌──────────────────────────┐ │        │ ┌──────────────────────────┐ │
  │ │ Intro to Flet workshop ✓ │ │        │ │ Intro to Flet workshop ✓ │ │
  │ │ Tomorrow 18:00 · Bolin…  │ │  ───▶  │ │ Tomorrow 18:00 · Bolin…  │ │
  │ │ ████████░░░░░░   18 left │ │        │ │ ████████░░░░░░   18 left │ │
  │ └──────────────────────────┘ │        │ └──────────────────────────┘ │
  │ ┌──────────────────────────┐ │        │                              │
  │ │ Pizza and Pull Requests  │ │        │                              │
  │ │ Sat 19 Dec, 17:30 · …    │ │        │                              │
  │ │ ██████████████████  Full │ │        │                              │
  │ └──────────────────────────┘ │        │                              │
  │                          (+) │        │                              │
  └──────────────────────────────┘        └──────────────────────────────┘
```

- Tap an event: a sheet with fresh details and **I'm going**. Press it, close the sheet, and look at **Going**. Restart the app: it remembers which ones were yours (SharedPreferences), because the server only counts.
- Open ⚙ **Settings**, press **Test connection**, then type the key `club-secret` and save. A **+** appears, and Edit and Delete appear in the sheet.
- **Stop the server** and press ⟳. The events stay, with an **Offline** banner and the time they're from. Start the server and press **Retry**.
- Restart the server with `--delay 1.5` and press ⟳: the list stays, with a thin bar under the app bar. Only the **first** load shows a full spinner.
- Read the "DECISIONS WORTH NOTICING" in the docstring. Why does loading use `retrying()` but creating doesn't?
- If you have a phone with the Flet app, follow 1.12 and point Settings at your laptop.

---

## 3. Common mistakes

| Symptom                                                              | Cause                                                                  | Fix                                                                         |
| -------------------------------------------------------------------- | ---------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| The whole app freezes while it loads                                 | `httpx.get()` (or `requests`) in a handler                             | `httpx.AsyncClient` and `await`, in an `async def` handler                  |
| `RuntimeWarning: coroutine ... was never awaited`; nothing happens   | Called `http.get(...)` without `await`                                 | `await http.get(...)`                                                       |
| `ConnectError` on the first request                                  | The server isn't running, or the address/port is wrong                 | Start it in its own terminal; check `CAMPUS_API`                            |
| Works on the laptop, not on the phone                                | `127.0.0.1` is the phone itself                                        | Laptop's IP, server with `--host 0.0.0.0` (1.12); `10.0.2.2` on the Android emulator |
| A 404 or 500 is treated as success                                   | httpx doesn't raise for error statuses                                 | Check `response.is_error` (or `raise_for_status()`)                         |
| The app crashes on `response.json()`                                 | The answer was HTML (a Wi-Fi login page) or empty (204)                | Check the status first; catch `ValueError`                                  |
| The search shows results for an older query                          | Answers arrived out of order                                           | The stale-answer guard (1.7)                                                |
| Every keystroke sends a request                                      | No debounce                                                            | `await asyncio.sleep(0.3)`, then check you're still the latest              |
| `TypeError: Object of type datetime is not JSON serializable`        | A `datetime` in the `json=` body                                       | `.isoformat(timespec="minutes")`                                            |
| Dates compare wrongly, or `'str' object has no attribute 'date'`     | Left the date as the string from JSON                                  | Convert in `..._from_json()`, once                                          |
| An event is created twice                                            | A POST was retried after its answer was lost                           | Retry reads and idempotent requests only                                    |
| After an optimistic change fails, the screen still shows it          | No rollback                                                            | Keep the old value; restore it in `except`                                  |
| The rollback undoes another change made meanwhile                    | Rolled back by setting a saved copy of the whole list                  | Updater functions that touch only that item                                 |
| A 422's message is shown as a raw list                               | The 422 body is a list, not a string                                   | Map it to fields (`campus_client.error_from_response`)                      |
| The spinner never stops after an error                               | `set_loading(False)` was skipped by the exception                      | `finally:` or set it in every branch                                        |
| The screen goes blank on every refresh                               | Refresh switched back to the "loading" state                           | Keep the data; show a thin `ProgressBar`                                    |
| The API key is in the source code                                    | Convenience                                                            | A setting the user types (Example 06); real apps sign users in              |

---

## 4. Exercise: Study rooms

**Goal:** book a study room from your phone. The rooms and bookings live on the same server as the examples.

```text
  ┌──────────────────────────────┐        ┌──────────────────────────────┐
  │ Study rooms                ⟳ │        │ ╭──────────────────────────╮ │
  │ (Quiet room A·4)(Quiet B·4)  │        │ │ Quiet room A · Thu 17    │ │
  │ (Group room·10)(Media room·6)│        │ │ Dec, 16:00               │ │
  │ [Today][Tomorrow][Sat][Sun]  │        │ │ [Your name: Eve        ] │ │
  │ 08:00  Free             Book │        │ │ How long?                │ │
  │ 09:00  Ada                 ✕ │  ───▶  │ │ [ 1 h ][ 2 h ][ 3 h ]    │ │
  │        09:00-11:00           │        │ │ Overlaps Sam's booking,  │ │
  │ 11:00  Free             Book │        │ │ 17:00-18:00              │ │
  │ 14:00  Ben                 ✕ │        │ │          Cancel   [Book] │ │
  │        14:00-15:00           │        │ ╰──────────────────────────╯ │
  │ 16:00  Free             Book │        │                              │
  │ Booked Quiet room A, 16:00-17:00 │    │                              │
  └──────────────────────────────┘        └──────────────────────────────┘
```

Start from [`exercise/room_booking.py`](exercise/room_booking.py), with the server running. The file **runs as it is**, with red TODO labels. The server's study-room endpoints:

```text
GET    /rooms                               the rooms
GET    /rooms/{id}/bookings?day=2026-12-17  one room's bookings that day
POST   /bookings                            book   -> 201, 409 if it overlaps, 422 if the data is wrong
DELETE /bookings/{id}                       cancel -> 204
```

Try each one at <http://127.0.0.1:8000/docs> before you write code for it.

### Part A: Talking to the server, without a screen

| TODO | What                                                                                       |
| ---- | ------------------------------------------------------------------------------------------ |
| A1   | `booking_from_json(data)`: a `Booking`, with a real `date` and whole hours                  |
| A2   | `booking_json(room_id, day, start, hours, who)`: the POST body ("09:00", trimmed name)     |
| A3   | `free_starts(bookings, hours)`: the hours a booking of that length could start             |
| A4   | `error_from(response)`: a `BookingError` with the server's message, or field errors        |
| A5   | `get_rooms(http)`: `GET /rooms`                                                            |
| A6   | `get_bookings(http, room_id, day)`: `GET /rooms/{id}/bookings?day=`, sorted by start        |
| A7   | `book(http, room_id, day, start, hours, who)`: `POST /bookings`, or raise `BookingError`   |

`cancel_booking()` is a worked example for A5-A7: read it first.

```bash
python exercise/room_booking.py --test
```

The test brings its own pretend server (`httpx.MockTransport`), so it doesn't need yours. All 10 checks must **PASS** before Part B.

### Part B: The app

```bash
flet run exercise/room_booking.py
```

| TODO | What                                                                               | Skills                                                    |
| ---- | ---------------------------------------------------------------------------------- | --------------------------------------------------------- |
| B1   | `room_chips`: one `Chip` per room; the selected one highlighted                    | `ft.Chip`, the loop-variable lambda (Module 05)           |
| B2   | `slot_row`: a free hour with **Book**, or a booking with ✕                         | `ListTile`, colour roles (Module 07)                      |
| B3   | `booking_dialog`: name, length (lengths that don't fit are disabled), message      | `use_dialog`, `SegmentedButton` (Module 11, Example 05)   |
| B4   | `save_booking`: wait for the server; 422 under the name, 409 as a message + reload | Waiting (Example 05), errors (Example 04)                 |
| B5   | `cancel_optimistically`: remove at once; put it back if the server says no         | Optimistic + rollback (Example 05)                        |

`App` is provided. It loads the rooms, reloads the day when the room or day changes (with the stale-answer guard), and decides when the dialog shows. Your B functions decide what things look like and what happens when they're pressed. Read `App` first.

**To test the clash (409):** open the dialog for an hour, and before pressing Book, take that hour from another terminal:

```bash
curl -X POST http://127.0.0.1:8000/bookings -H "content-type: application/json" \
     -d '{"room_id": 1, "day": "2026-12-17", "start": "16:00", "end": "17:00", "who": "Sam"}'
```

(Use today's date.) Then press Book: the server's message appears, and the timetable behind the dialog updates.

### What to submit

1. `room_booking.py`
2. The output of `python exercise/room_booking.py --test` (10/10)
3. Three screenshots: the timetable with some bookings; the dialog showing a 409 message; the dialog showing a 422 error under the name (try a name longer than 30 characters)
4. Short answers:
   - **a.** Booking waits for the server, but cancelling is optimistic. Why is that the right way round?
   - **b.** In B4, why do you reload after a 409, but not after a 422?
   - **c.** Stop the server and press ✕ on a booking. What does the user see, step by step? Which line of B5 makes the booking come back?

### Grading checklist

- [ ] `--test` passes 10/10
- [ ] The chips show every room with its seats; tapping one loads that room
- [ ] Free hours show **Book** (disabled for hours that have gone); bookings show the name, times and ✕, and stand out
- [ ] The dialog disables lengths that would overlap or run past 20:00; Book is disabled while the name is blank or while saving
- [ ] A good booking closes the dialog, appears in the timetable and shows a SnackBar
- [ ] A 422 shows under the name; a 409 shows the server's message and refreshes the timetable
- [ ] No server: a plain message, and nothing crashes
- [ ] ✕ removes the booking at once; if the server says no, it comes back in the right place with a SnackBar
- [ ] Written answers

**Stretch (optional):**
- **My bookings:** remember the ids you booked (SharedPreferences) and show ✕ only on those.
- **Offline banner:** keep the last timetable when a reload fails, with a Banner and Retry (Example 06).
- **Undo:** after cancelling, a SnackBar with Undo that books it again. Is that the same booking? What if someone else took the hour meanwhile?
- **A new endpoint:** add `GET /rooms/{id}/free?day=&hours=` to the server, so it computes `free_starts` instead of the app. What are the trade-offs?

---

## 5. Review questions

1. Name the parts of a request and of a response. Which part says whether it worked?
2. Which HTTP method would you use to: list events; cancel your RSVP; rename an event; create a booking? Which of these is safe to retry, and why?
3. What do 401, 404, 409 and 422 mean? For each, what should the app do?
4. Why can't a Flet handler call `httpx.get()`? What exactly stops while it waits?
5. Describe the four states of a screen that fetches, and what each one shows.
6. Explain the stale-answer bug in a search box. Why does the fix use a ref and not state?
7. A request fails. How can you tell whether the server answered? Give two examples of each kind of failure.
8. Why should an app retry a GET but not a POST? What is exponential backoff for?
9. Compare waiting for the server with an optimistic update. Give one good use of each, and say what an optimistic update must be able to do if it fails.
10. The form checks that the title isn't blank. Why must the server check it again?
11. Your app works on your laptop but says "Can't reach the server" on your phone. List three things to check.
12. Example 06 fetches every event once and filters on the phone; Example 03 asks the server to search. When is each the better choice?

---

## 6. Key terms

| Term                    | Meaning                                                                                  |
| ----------------------- | ---------------------------------------------------------------------------------------- |
| **Client / server**     | The app that asks / the program that answers, usually on another machine                 |
| **Request / response**  | What the client sends (method, URL, headers, body) / what comes back (status, headers, body) |
| **REST API**            | A server that names its data with URLs and acts on it with HTTP methods                 |
| **Endpoint**            | One method + URL the server answers, such as `GET /events/{id}`                         |
| **HTTP method**         | What to do: GET read, POST create, PATCH change, DELETE delete                          |
| **Status code**         | How it went: 2xx worked, 4xx the request was wrong, 5xx the server had trouble          |
| **JSON**                | The text format of the bodies: objects, lists, strings, numbers, true/false, null       |
| **Query parameter**     | `?q=pizza&when=upcoming`: narrows down a read                                           |
| **Header**              | Extra information about a request or response, such as `X-API-Key`                     |
| **API key**             | A value that lets a client do more; not a secret once it's inside a shipped app         |
| **Idempotent**          | Doing it twice leaves the server as doing it once (GET, PUT, DELETE)                    |
| **Timeout**             | How long to wait for an answer before giving up                                         |
| **Retry with backoff**  | Trying again, waiting longer each time                                                  |
| **Debounce**            | Waiting until the user pauses before acting                                             |
| **Stale answer**        | A response to an older request that arrives after a newer one                           |
| **Pessimistic update**  | Change the screen after the server agrees                                               |
| **Optimistic update**   | Change the screen first; undo it if the server says no                                  |
| **Rollback**            | Putting things back after an optimistic change fails                                    |
| **FastAPI / uvicorn**   | A Python framework for writing APIs / the program that runs it                          |
| **Mock transport**      | A pretend server inside the test, so tests need no network                              |

---

## 7. Completion checklist

- [ ] Started the server and tried an endpoint at `/docs`
- [ ] Ran Example 01 and read every step, with the server's log alongside
- [ ] Froze the heartbeat with **Blocking** in Example 02
- [ ] Caused and fixed the stale-answer bug in Example 03
- [ ] Tapped every case in Example 04, and could say which ones a retry would fix
- [ ] Watched an optimistic ♡ roll back in Example 05
- [ ] Used Example 06 offline, and with an API key
- [ ] (If you have a phone) reached the server from it
- [ ] Exercise submitted

**Next:** [Module 13: Asynchronous Programming](../T13-Asynchronous-Programming/). This module awaited one request at a time. Next: running several at once, things that update on their own (a clock, a feed, a live chart), and cancelling work that's no longer needed.

## References

- [httpx: QuickStart](https://www.python-httpx.org/quickstart/)
- [httpx: Async support](https://www.python-httpx.org/async/)
- [httpx: Timeouts](https://www.python-httpx.org/advanced/timeouts/)
- [httpx: Exceptions](https://www.python-httpx.org/exceptions/)
- [httpx: Transports (`MockTransport`)](https://www.python-httpx.org/advanced/transports/)
- [FastAPI: First steps](https://fastapi.tiangolo.com/tutorial/first-steps/)
- [FastAPI: Path parameters](https://fastapi.tiangolo.com/tutorial/path-params/) and [Query parameters](https://fastapi.tiangolo.com/tutorial/query-params/)
- [FastAPI: Request body](https://fastapi.tiangolo.com/tutorial/body/)
- [FastAPI: Handling errors](https://fastapi.tiangolo.com/tutorial/handling-errors/)
- [FastAPI: Response status code](https://fastapi.tiangolo.com/tutorial/response-status-code/)
- [Uvicorn](https://uvicorn.dev/)
- [MDN: An overview of HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview)
- [MDN: HTTP request methods](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Methods)
- [MDN: HTTP response status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status)
- [MDN: Idempotent](https://developer.mozilla.org/en-US/docs/Glossary/Idempotent)
- [MDN: Working with JSON](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Scripting/JSON)
- [Python: `json`](https://docs.python.org/3/library/json.html) and [`datetime.fromisoformat`](https://docs.python.org/3/library/datetime.html#datetime.datetime.fromisoformat)
- [Python: `asyncio`](https://docs.python.org/3/library/asyncio.html)
- [Flet: Async apps](https://docs.flet.dev/cookbook/async-apps/)
- [Flet: `SharedPreferences`](https://docs.flet.dev/services/sharedpreferences/)
- [Flet: `Chip`](https://docs.flet.dev/controls/chip/)
- [Android: Network security configuration (cleartext HTTP)](https://developer.android.com/privacy-and-security/security-config)
- [Android emulator networking (10.0.2.2)](https://developer.android.com/studio/run/emulator-networking)
