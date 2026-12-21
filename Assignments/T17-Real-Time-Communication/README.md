<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T17-Real-Time-Communication
name: T17-Real-Time-Communication
title: Real-Time Communication
description: Request and response vs real time (polling, streams, WebSockets); WebSockets
  with the websockets library and FastAPI; Flet PubSub between the sessions of one
  app, with topics; a server in charge, rooms, whole-state messages, version numbers
  and presence; connection status, reconnecting with back-off and jitter, catching
  up; request numbers and confirmations; optimistic updates and rollback; sending
  intent to avoid conflicts; build a multiplayer scoreboard.
category: Assignments
date_due:
  month: 5
  day: 3
  year: 2027
  hour: 2359
```

</details>

# Module 17: Real-Time Communication

<center><img src="./images/progress-17.svg" width="600"></center>

**Practical application:** a multiplayer scoreboard

> **Time:** 5 hours
> **You need:** Module 05 (`use_state`, `use_effect`, `use_ref`, custom hooks), Module 07 (colour roles, SharedPreferences), Module 11 (SnackBars, dialogs), Module 12 (a FastAPI server, JSON, errors as sentences) and Module 13 (async handlers, effects that are cancelled, streams, back-off). In Module 12 the app **asked** and the server **answered**. In this module the server **tells** you, the moment something changes, and several people share one live screen: a chat, a scoreboard, a class poll.

---

## Learning objectives

By the end of this module you can:

1. Explain the ways an app can hear about changes (asking again, a stream, a WebSocket) and choose between them.
2. Open a WebSocket from Python, send and receive JSON messages, and design messages with a `type`.
3. Use Flet's **PubSub** to pass messages between the sessions (tabs, devices) of one running app, with topics.
4. Explain why the **server is in charge**: clients send requests, the server changes the state and tells everyone.
5. Keep a room's state on screen from whole-state messages, and use **version numbers** to refuse an older one.
6. Show the connection's status at all times, reconnect by itself with **back-off and jitter**, and catch up after being away.
7. Number requests, match answers to them, and say what happens to requests a broken connection swallowed.
8. Show a change **optimistically**, and undo it cleanly when the server says no.
9. Design requests so that two people acting at once don't overwrite each other.

---

## 1. Background

### 1.1 Asking, listening, talking

In Module 12 every exchange started with the app: **request**, then **response**, then silence. That's fine for "load my events". It's not fine for a scoreboard four people are changing at once: how would your phone know that Ben just scored?

| Way                      | How it works                                                             | Good for                                       | Cost                                                   |
| ------------------------ | ------------------------------------------------------------------------ | ---------------------------------------------- | ------------------------------------------------------ |
| **Polling** (Module 13)  | Ask "anything new?" every few seconds                                    | Data that changes slowly; simple servers       | Late by up to one interval; most asks find nothing     |
| **A stream** (Module 13) | One HTTP request that stays open; the server writes a line per event     | One-way feeds: news, prices, logs              | Server to client only                                  |
| **WebSocket**            | One connection that stays open; **either side** sends a message any time | Chat, games, shared boards, live polls         | A connection per client for as long as the app is open |
| **PubSub** (Flet)        | Flet passes Python objects between sessions **of the same app**          | Users of one Flet server talking to each other | Only inside one Python process                         |

Example 03 puts polling and a WebSocket side by side, on the same counter, so you can see the difference.

### 1.2 WebSockets

A WebSocket starts as an ordinary HTTP request with a header that says "let's switch to WebSocket". The server agrees (status `101 Switching Protocols`), and from then on the same TCP connection carries **messages** in both directions, until one side closes it. The address starts with `ws://` (or `wss://`, encrypted, like `https://`).

```text
   client                                   server
     │ ── GET /score/AB12  Upgrade: websocket ──▶ │
     │ ◀────────── 101 Switching Protocols ────── │   the handshake: once
     │ ── {"type": "add", "points": 1} ─────────▶ │
     │ ◀──────── {"type": "state", ...} ───────── │   messages: any time,
     │ ◀──────── {"type": "state", ...} ───────── │   either way
     │ ── {"type": "ping", "t": 12.3} ──────────▶ │
     │ ◀──────── {"type": "pong", "t": 12.3} ──── │
```

In Python, the `websockets` package does the work (the course's requirements install it):

```python
import websockets, json

async with websockets.connect("ws://127.0.0.1:8000/echo") as ws:
    await ws.send(json.dumps({"type": "ping"}))     # client -> server
    reply = json.loads(await ws.recv())             # waits for the next message
    async for text in ws:                           # or: every message, until it closes
        ...
```

A message is just text (or bytes). This module's messages are **JSON objects with a `"type"`**, so both sides know what each one is: `"add"`, `"state"`, `"error"`, `"ping"`. On the server, FastAPI handles WebSockets much like it handles GET and POST:

```python
@app.websocket("/echo")
async def echo(ws: WebSocket):
    await ws.accept()
    while True:
        text = await ws.receive_text()
        await ws.send_json({"you_sent": text})
```

### 1.3 PubSub: between the sessions of one app

When Flet serves an app to browsers, **every tab is a session**: its own page, its own components, its own state. They all run in one Python process, so Flet can hand messages from one to another:

```python
page.pubsub.subscribe_topic("chat/general", on_message)         # listen
page.pubsub.send_all_on_topic("chat/general", Said("Ana", "hi"))    # everyone, me too
page.pubsub.send_others_on_topic("chat/general", Typing("Ana"))     # everyone but me
page.pubsub.unsubscribe_topic("chat/general")                   # stop listening
```

| Method                                                       | Who gets it                                                        |
| ------------------------------------------------------------ | ------------------------------------------------------------------ |
| `send_all(msg)` / `send_others(msg)`                         | Every session subscribed with `subscribe()` (but me, for `others`) |
| `send_all_on_topic(t, msg)` / `send_others_on_topic(t, msg)` | Sessions subscribed to topic `t`                                   |
| `subscribe(handler)`                                         | `handler(msg)` for every global message                            |
| `subscribe_topic(t, handler)`                                | `handler(topic, msg)` for messages on `t`                          |

In a component, subscribe in an effect and unsubscribe in its cleanup, so switching rooms (or closing the tab) stops the old subscription:

```python
def join_room():
    page.pubsub.subscribe_topic(f"chat/{room}", on_message)
    return lambda: page.pubsub.unsubscribe_topic(f"chat/{room}")

ft.use_effect(join_room, [room])
```

Three things to know about PubSub:

- **Use a plain `def` handler.** Flet runs it on a worker thread, and state setters are safe to call from there. In Flet 1.1.4 an `async def` handler runs as if it belonged to the **sender's** tab, and its update goes to the wrong screen (the browser console says "dropped a patch for unknown control").
- **It keeps nothing.** A tab that opens late sees no earlier messages. Each tab has its own copy of what it happened to hear.
- **It stays inside one Python process.** Messages are Python objects, handed over in memory. Two computers each running their own copy of the app can't reach each other this way. For that, everyone connects to one server.

### 1.4 The server is in charge

When several people change the same thing, someone has to decide what the true state is. In this module that's always the **server**:

```text
   Ana's phone           server                    Ben's phone
       │  "add 1 for Ben"  │                            │
       │ ────────────────▶ │  applies it, version 7→8   │
       │ ◀──── state v8 ── │ ── state v8 ─────────────▶ │
```

- Clients **never** change the state themselves. They send a **request** that says what the user wants.
- The server checks it (is it allowed? does that player exist?), applies it, and sends the new state to **everyone**, the sender included. So every screen shows the same thing, in the same order.
- If the request isn't allowed, only the sender gets an `"error"` message.

The live server sends the **whole room** each time, not "Ben's score went up by 1". Whole-state messages are bigger, but simple: a client that missed ten messages is fully up to date with the next one, and there's nothing to replay or merge. (Big apps send changes, "deltas", to save bandwidth, and then need a way to catch up. A scoreboard doesn't.)

Each state has a **version number** that goes up by one with every change. A client keeps a new state only if its version isn't lower than the one on screen (`is_newer()` in `live_link.py`). Messages on one WebSocket arrive in order, so within one connection that check is a safety net. It matters when two paths deliver state, say a slow HTTP GET that lands after a newer WebSocket message (Example 03 has both). One exception: after a **reconnect**, always take the server's welcome. If the server restarted, its versions started again at 0 (Example 04 shows this).

**Presence** is who's here right now. The server knows: a person is online while they have at least one open WebSocket. Joining or leaving sends everyone the room again, with each person's `online` flag.

### 1.5 Connections break

On a phone, a connection that stays open for an hour **will** break: a lift, a tunnel, Wi-Fi to 4G, the app put in the background. A live app needs to do three things.

**1. Say so.** The screen must always tell the truth: Live, Connecting, or Reconnecting in N s. While offline, disable the buttons, and fade what's on screen: it may be out of date. A click that silently does nothing is worse than a grey button.

**2. Reconnect by itself, politely.** Try again at once and you hammer a server that's struggling. Wait the same time each try and 200 clients come back in the same millisecond after a restart, and knock it over again. So:

```text
retry_delay(failures):   longest = min(0.5 · 2^(failures−1), 10)     0.5, 1, 2, 4, 8, 10, 10 ... seconds
                         wait a random time between longest/2 and longest      ← the JITTER
```

The doubling is **exponential back-off** (Module 13). The randomness is **jitter**: it spreads the clients out. A "Try now" button skips the wait for an impatient user.

**3. Catch up.** On every new connection the server's `"welcome"` carries the whole room, so whatever was missed is simply in it.

**"Sent" doesn't mean "arrived".** `await ws.send(...)` returns as soon as the message is handed to your computer's network stack. If the connection had died a moment earlier and nobody had noticed yet, the message is lost, and `send()` still said yes (we saw exactly this while testing `live_link.py`). That's why every request carries a number, `req`, and the server puts it in the `cause` of the state it broadcasts. Until that comes back, the request is **pending**. If the connection drops while requests are pending, the app can't know whether they arrived, and should say so ("2 changes may not have arrived: check the scores").

What about clicks made while offline? Two honest choices: disable the buttons (this module), or keep the requests in an **outbox** and send them after reconnecting, showing them as "waiting". A silent queue that sends a pile of old taps a minute later is not one of the choices.

### 1.6 Waiting, or guessing

With the server in charge, every click goes on a round trip before the screen changes. On a good network that's 20 ms and nobody notices. On a slow one, the app feels broken.

**Optimistic updates** show the change at once, as a guess:

```text
shown score = the server's score + my requests it hasn't answered yet
```

Draw the guess differently (italic, a small sync icon) until the answer arrives. Then:

- the server's state includes the change, and the request is no longer pending: the real number takes over, and nothing visibly happens;
- or the server **refuses** (`"error"` with that `req`): the request is dropped from pending, the guess disappears by itself, and a SnackBar says why. That's the **rollback**, and it's free: the screen never changed the real state, it only drew the pending requests on top.

Everyone receives every broadcast, so match **both** fields: `cause["by"] == you` **and** `cause["req"] == req`. Otherwise Ben's request number 3 would clear your request number 3.

When not to guess: when the server is likely to say no, when being wrong is expensive (payments, bookings), or when there's nothing sensible to guess.

### 1.7 Conflicts

Ana and Ben both press "+1 for Chen" in the same millisecond. The server applies one, then the other: +2, and nothing is lost. That works because the requests say what the user **meant**:

| Request               | Ana and Ben at once, Chen at 5 | Result            |
| --------------------- | ------------------------------ | ----------------- |
| `{"add": 1}` (intent) | add 1, add 1                   | 7, correct        |
| `{"set": 6}` (result) | set 6, set 6                   | 6: one point lost |

"Set to what I saw plus one" loses updates whenever two people act at once: **last write wins**. When you must send a value, send the version you based it on too, and let the server refuse a change based on an old version ("someone changed this, have another look"). Two people editing the same paragraph needs much more, such as operational transforms or CRDTs, and is beyond this course.

### 1.8 Where does the code run?

During development, `flet run --web` and `flet run --android` run your Python code **on your computer** (Module 16, 1.1). So the WebSocket to the live server also starts on your computer, and `ws://127.0.0.1:8000` works even when the screen is on your phone.

A **built** app (Module 19) runs its Python on the phone. Then the phone itself must reach the server:

- start it with `python server/live_server.py --host 0.0.0.0`, so it accepts connections from other devices;
- point the app at your computer's address on the network: `LIVE_SERVER=ws://192.168.1.20:8000`;
- the firewall may ask; some networks (campus, cafés) block devices from reaching each other;
- for real use, the server lives on the internet, behind `wss://`.

### 1.9 The live server

`server/live_server.py` is a FastAPI app (Module 12) that keeps **rooms** in memory. Start it in its own terminal and keep it running:

```bash
python server/live_server.py                 # ws://127.0.0.1:8000
python server/live_server.py --delay 1       # wait 1 s before handling each message: a slow network
python server/live_server.py --drop 15       # cut every connection after about 15 s: a bad network
python server/live_server.py --host 0.0.0.0  # let other devices connect (1.8)
```

| Endpoint                                               | What                                            |
| ------------------------------------------------------ | ----------------------------------------------- |
| `WS /echo`, `WS /ticker`                               | Demos for Example 01                            |
| `GET /counter/{room}`, `WS /counter/{room}`            | A shared counter, polled or pushed (Example 03) |
| `WS /score/{room}?player=ID&name=Ana`                  | A scoreboard room (Examples 01, 04-06)          |
| `WS /poll/{room}?player=ID&name=Ana`                   | A poll room (the exercise)                      |
| `GET /score/{room}`, `GET /poll/{room}`, `GET /health` | Look inside, from a browser                     |

Messages, client to server: `add` (`player`, `points` from −10 to 10), `reset`, `rename`, `ask` (`question`, `options`), `vote` (`option`), `close`, `open`, `ping`. Server to client: `welcome` (first, with the whole state), `state` (after each change, to everyone, with a `cause`), `error` (to the sender), `pong`. The top of the file lists them all.

Everything lives in memory: restart the server and every room is gone.

### 1.10 New tools in this module

| Tool                                                                                                                     | What it's for                 |
| ------------------------------------------------------------------------------------------------------------------------ | ----------------------------- |
| `websockets.connect(url)`, `ws.send()`, `ws.recv()`, `async for text in ws`, `ws.close()`                                | A WebSocket client            |
| `websockets.ConnectionClosed`, `InvalidStatus`, `ConnectionRefusedError`                                                 | What goes wrong               |
| `@app.websocket(path)`, `ws.accept()`, `receive_text()`, `send_json()`, `WebSocketDisconnect`                            | A WebSocket server in FastAPI |
| `page.pubsub.subscribe_topic`, `send_all_on_topic`, `send_others_on_topic`, `unsubscribe_topic`, `subscribe`, `send_all` | Flet PubSub                   |
| `Link`, `Status`, `retry_delay`, `is_newer`, `room_url`, `describe`                                                      | This module's `live_link.py`  |
| `use_link`, `use_room`, `room.request`, `room.pending`, `StatusChip`, `presence_dot`                                     | This module's `room_ui.py`    |

---

## 2. The examples

| #   | File                                                                 | Topic                                                                                      |
| --- | -------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| —   | [`server/live_server.py`](server/live_server.py)                     | The live server: rooms, versions, presence (`--delay`, `--drop`, `--host`)                 |
| —   | [`examples/live_link.py`](examples/live_link.py)                     | `Link`: one WebSocket that reconnects by itself (`python examples/live_link.py` checks it) |
| —   | [`examples/room_ui.py`](examples/room_ui.py)                         | `use_link`, `use_room`, `StatusChip`                                                       |
| 01  | [`examples/01_websocket_basics.py`](examples/01_websocket_basics.py) | WebSockets in the terminal: echo, the server talks first, a room                           |
| 02  | [`examples/02_pubsub_chat.py`](examples/02_pubsub_chat.py)           | PubSub: a chat between tabs, with rooms (topics) and "is typing…"                          |
| 03  | [`examples/03_polling_vs_push.py`](examples/03_polling_vs_push.py)   | The same counter, polled and pushed                                                        |
| 04  | [`examples/04_reconnect.py`](examples/04_reconnect.py)               | Connection status, back-off, catching up, a server restart                                 |
| 05  | [`examples/05_optimistic.py`](examples/05_optimistic.py)             | Waiting vs guessing; request numbers; rollback; two tabs at once                           |
| 06  | [`examples/06_scoreboard.py`](examples/06_scoreboard.py)             | **Multiplayer scoreboard**: everything together                                            |

Start the server first (`python server/live_server.py`) for every example except 02, and **open two or three browser tabs side by side**: `flet run --web examples/0N_....py`, then copy the address into more tabs. Each tab is a different person. (`flet run` on the desktop works too, but gives you only one window.)

---

### Example 01: WebSockets in the terminal

- Run it before starting the server: read the message. Start the server and run it again.
- In demo 2, the client never sends anything and still receives. Which line waits for the server?
- In demo 3, both Ana and Ben hear about Ana's request, with the same version number. Ben's impossible request is heard only by Ben. Why should an error go to one person and a state to everyone?

### Example 02: A PubSub chat

- No server for this one. Run `flet run --web examples/02_pubsub_chat.py` and open two tabs. Say hello from each.
- Start typing in one tab: the other says "… is typing". Find the line that sends it, and explain why it's `send_others` and not `send_all`.
- Switch one tab to `#random`. It hears nothing from `#general` any more, and the other tab sees "left". Which effect did that, and what made it run?
- Open a third tab late. It sees none of the earlier messages. Where would you have to keep the history so it could?
- Read the comment on `on_message`: why is it a plain `def`?

### Example 03: Polling vs push

- Open two tabs. Press **+1** in one, and watch both cards in the **other** tab. Which number changes first? How late does polling say it was?
- Set polling to every 5 s, then 0.2 s. What happens to "found nothing new" and to the GET count?
- Leave the tabs alone for a minute. Count what each side sent while nothing happened.

### Example 04: Reconnecting

- In one tab, press **Go offline for 8 s**. The chip counts down; the board fades; the buttons switch off. In the other tab, press **+1 for me** three times. When the first tab comes back, what does its log say, and where did the missed changes come from?
- Stop the server (Ctrl+C), wait, and watch the waits between tries grow. Press **Try now**. Start the server again.
- After the restart, the log says the version went **down**. Why does `use_room` take the welcome anyway? What would the screen show if it didn't?
- Restart the server with `--drop 15` and leave the app running for a minute.

### Example 05: Optimistic updates

- With **Network lag 1 s** and **Wait for the server**, press +1 three times quickly. Then switch to **Optimistic** and do it again. Which feels better? Which shows the truth?
- Press **+20**. Watch the number jump and come back, and read the SnackBar. Where in the code is the "undo"?
- Two tabs, both optimistic, one with lag 3 s: press +1 on the same player in both. Watch the slow tab keep its guess until its own answer arrives. Why does `use_room` check `cause["by"]` as well as `cause["req"]`?
- Restart the server with `--delay 2 --drop 4`, and press +1 every half second. What does the SnackBar say when a connection drops, and why can't the app be sure?

### Example 06: Multiplayer scoreboard (practical application)

```text
  ┌──────────────────────────────┐        ┌──────────────────────────────┐
  │          Scoreboard          │        │ ⇦  Room GAME1          ⧉  ↻  │
  │            [2:0]             │        │ 2 online · 2 players  Live ·1 ms
  │  Everyone types the same     │        │ ┌──────────────────────────┐ │
  │  room code and sees the      │        │ │2 (A) Ana       🏆     5  │ │
  │  same scores.                │  Join  │ │      you · online        │ │
  │ ┌──────────────────────────┐ │  ───▶  │ │           −1   +1   +5   │ │
  │ │ Your name: Ana           │ │        │ └──────────────────────────┘ │
  │ └──────────────────────────┘ │        │ ┌──────────────────────────┐ │
  │ ┌────────────────┐ ┌───────┐ │        │ │1 (B) Ben       🏆    11  │ │
  │ │ Room code GAME1│ │New room│ │        │ │      online              │ │
  │ └────────────────┘ └───────┘ │        │ │           −1   +1   +5   │ │
  │ [          Join          ]   │        │ └──────────────────────────┘ │
  │                              │        │ Activity                     │
  │                              │        │ Ana gave Ben +5     just now │
  └──────────────────────────────┘        └──────────────────────────────┘
```

- Open three tabs, give each a different name, and join the same room. Give points; watch the medals and the activity feed.
- Notice that the list **doesn't re-sort** when the scores change. While testing it, we had it sorted by score: the first +5 moved Ben to the top, and the next tap gave Ana points meant for Ben. Find the comment in `Board`.
- Press **Leave**, and join again with the same name. You're the same player, with the same score. How? (Look at `player_id_for` and what's in SharedPreferences.)
- Reset the scores from one tab. Why is it behind a confirmation dialog?
- Stop the server for ten seconds, then start it. What happens to the scores, and why?
- On your phone: `flet run --android examples/06_scoreboard.py`, and play against a browser tab. Which address does the phone's copy use for the server, and why does `127.0.0.1` work (1.8)?

---

## 3. Common mistakes

| Symptom                                                                                                        | Cause                                                             | Fix                                                                                             |
| -------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| `ConnectionRefusedError` / "Nobody is answering"                                                               | The server isn't running, or a different port                     | `python server/live_server.py`; check `LIVE_SERVER`                                             |
| PubSub messages update the wrong tab, or nothing; "dropped a patch for unknown control" in the browser console | An `async def` subscriber (Flet 1.1.4)                            | A plain `def` subscriber; state setters are thread-safe                                         |
| Each message arrives twice (three times, ...)                                                                  | Subscribed on every render                                        | Subscribe in `use_effect(..., [topic])`, unsubscribe in its cleanup                             |
| A tab that opens late sees nothing                                                                             | PubSub delivers; it doesn't store                                 | Keep the history somewhere (the server, a database)                                             |
| Two computers running the app can't see each other's PubSub messages                                           | PubSub only reaches sessions of one Python process                | A server everyone connects to                                                                   |
| The app shows "Live" but nothing arrives                                                                       | The connection died and nothing noticed                           | Pings (`Link` pings every 3 s; uvicorn pings too)                                               |
| Clicks while offline vanish                                                                                    | `send()` on a closed connection; nothing told the user            | Disable the buttons while not live; or an outbox shown as "waiting"                             |
| After a server restart, the screen keeps the old scores                                                        | The welcome's version (0) is lower, and was refused               | A welcome always replaces the state; compare versions within a connection                       |
| Every client reconnects at the same moment and the server falls over again                                     | Fixed delays, no jitter                                           | `retry_delay()`: back-off **and** jitter                                                        |
| The app retries forever and never says so                                                                      | Reconnecting without a status                                     | `StatusChip`: always show the phase                                                             |
| Someone's points disappear when two people press at once                                                       | Requests send the result ("set to 6"), not the intent             | Send `{"type": "add", "points": 1}`; let the server do the sum                                  |
| An optimistic guess never goes away                                                                            | Answers matched on `req` alone, or never matched                  | Match `cause["by"] == you and cause["req"] == req`; drop pending on errors and on a new welcome |
| You tap the wrong player                                                                                       | The list re-sorts as the scores change                            | Keep the order still; show the place with a number or a medal                                   |
| `TypeError: ... missing 1 required positional argument` at `use_ref(...)`                                      | `use_ref(on_message)`: `use_ref` **calls** a function you give it | `ref = use_ref(None)`, then `ref.current = on_message`                                          |
| A phone running a built app can't reach `127.0.0.1`                                                            | In a built app, 127.0.0.1 is the phone itself                     | `--host 0.0.0.0` and the computer's IP address (1.8)                                            |

---

## 4. Exercise: Live class poll

**Goal:** a poll for a class. The first person in a room is the **host** (the teacher): they ask a question with a few options. Everyone else votes from their own phone or laptop, and the bars move on every screen as votes come in. The host can close the poll to freeze the result, open it again, or ask a new question.

```text
  ┌──────────────────────────────┐        ┌──────────────────────────────┐
  │ ⇦        Poll CLASS1         │        │ ⇦        Poll CLASS1         │
  │ Ana · host         Live ·1 ms│        │ Ben                Live ·1 ms│
  │ Lunch today?          [OPEN] │        │ Lunch today?        [CLOSED] │
  │ Tacos is ahead               │        │ Tacos won                    │
  │ Everyone has voted (3)       │        │ Everyone has voted (3)       │
  │ ┌──────────────────────────┐ │        │ ┌──────────────────────────┐ │
  │ │ Pizza            0 · 0%  │ │        │ │ Pizza            0 · 0%  │ │
  │ ├──────────────────────────┤ │        │ ├──────────────────────────┤ │
  │ │✔Tacos▓▓▓▓▓▓▓▓▓▓  2 · 67% │ │        │ │✔Tacos▓▓▓▓▓▓▓▓▓▓  2 · 67% │ │
  │ ├──────────────────────────┤ │        │ ├──────────────────────────┤ │
  │ │ Soup ▓▓▓▓        1 · 33% │ │        │ │ Soup ▓▓▓▓        1 · 33% │ │
  │ └──────────────────────────┘ │        │ └──────────────────────────┘ │
  │ [Close voting] [New question]│        │ Voting is closed             │
  │ In the room                  │        │ In the room                  │
  │ ● ★ Ana (you) ✓  ● Ben ✓ ... │        │ ● ★ Ana ✓  ● Ben (you) ✓ ... │
  └──────────────────────────────┘        └──────────────────────────────┘
```

Start from [`exercise/poll.py`](exercise/poll.py). It **runs as it is**: you can join, and the host can ask a question, but red TODO boxes stand where the poll should be. The server already does the poll: the `/poll/{room}` rooms in `server/live_server.py`. Each person's copy of the state includes `your_vote`.

### Part A: The logic, without a screen

| TODO | What                                                                                                                                         |
| ---- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| A1   | `percentages(counts)`: whole-number percentages that add up to **exactly** 100 (largest remainder method)                                    |
| A2   | `standing_text(options, counts, is_open)`: "No votes yet", "Pizza is ahead", "Pizza and Tacos are tied", "Pizza won", "Tie: Pizza and Tacos" |
| A3   | `parse_options(text)`: one option per line; strip, skip blanks and repeats (ignoring case); 2 to 6, or `ValueError`                          |
| A4   | `voted_text(people)`: "Nobody has voted yet", "3 of 5 have voted", "Everyone has voted (4)"                                                  |
| A5   | `pending_vote(pending)`: the option of your newest unanswered vote, or `None`                                                                |
| A6   | `shown_counts(counts, your_vote, guess)`: the counts to draw while your vote is on its way (optimistic)                                      |
| A7   | `vote_block_reason(state, live)`: why you can't vote right now, or `None`                                                                    |

Why A1? Rounding each share doesn't work: three equal options round to 33 + 33 + 33 = 99 %, and people notice. The **largest remainder** method rounds every share down, then hands the missing points, one each, to the options that lost the most by rounding down:

```text
counts [1, 1, 1], total 3:   shares 33.33, 33.33, 33.33
  rounded down:              33, 33, 33        (99: one point missing)
  lost by rounding:          .33, .33, .33     (a tie: the earlier option first)
  result:                    34, 33, 33
```

Why A5 and A6? Voting is optimistic, as in Example 05: your vote shows at once, in italics, while it's pending. `room.pending` holds what you sent; the server's `counts` already include your **old** vote, so changing your mind moves one vote from the old option to the new one.

```bash
python exercise/poll.py --test
```

All 10 checks must **PASS** before Part B.

### Part B: The app

```bash
python server/live_server.py                  # in one terminal
flet run --web exercise/poll.py               # in another; open three tabs
```

| TODO | What                                                                                                                                       | Skills                                                             |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------ |
| B1   | `option_bar`: a bar you tap to vote; filled to `percent`; the label, a check mark if it's yours, "count · percent%" (italic while guessed) | `Stack`, a `Row` of two `Container(expand=...)`, `on_click`, `ink` |
| B2   | `poll_header`: the question, an OPEN or CLOSED label, the standing (A2) and voted (A4) lines                                               | Text styles, colour roles (Module 07)                              |
| B3   | `people_row`: everyone as small chips that wrap: presence dot, name ("(you)"), a star for the host, a check mark if they voted             | `Row(wrap=True)`, `presence_dot`                                   |
| B4   | `host_tools`: "Close voting" / "Open voting", and "New question"; disabled when not live                                                   | Buttons                                                            |

`PollScreen` is provided. Read it: it joins the room with `use_room("poll", ...)`, works out the shown counts from your Part A functions, shows the host the ask form, and shows SnackBars for refusals and dropped connections.

### What to submit

1. `poll.py`
2. The output of `python exercise/poll.py --test` (10/10)
3. Three screenshots, from three tabs at the same moment: the host's screen while voting is open; a voter's screen after the poll was closed; a third screen with a tie
4. Short answers:
   - **a.** Ana and Ben vote at the same moment. Who decides the order, and how do both screens end up showing the same counts?
   - **b.** You change your vote from Pizza to Tacos on a slow network. Before the server answers, what do `state["counts"]`, `state["your_vote"]` and `pending_vote(room.pending)` hold? What does `shown_counts` return?
   - **c.** Restart the server with `--drop 10`. What does the app show while it's reconnecting, and what happens to a vote you made just before the connection dropped?
   - **d.** Why can't this poll be built with PubSub alone, if the teacher runs the app on one laptop and each student runs their own copy?

### Grading checklist

- [ ] `--test` passes 10/10
- [ ] The host can ask a question; repeated or empty options are removed; too few or too many say why
- [ ] Votes from several tabs move the bars on every screen; percentages always add up to 100
- [ ] Your vote is marked, shows at once (italic while pending), and can be changed while open
- [ ] Closing the poll stops voting everywhere and shows the winner (or the tie); opening it again works
- [ ] Everyone in the room is listed, with presence, the host's star and who has voted
- [ ] The status chip is always right; nothing breaks when the server stops and starts
- [ ] Written answers

**Stretch (optional):**
- **A countdown:** the host picks 30 s, 60 s or 2 min; every screen counts down, and the host's app closes the poll at zero. (Whose clock decides? Why?)
- **Anonymous or not:** let the host choose whether names show who voted for what. What would the server have to send, and to whom?
- **A QR code** for the room code, so students can join by scanning (the `qrcode` package is in the course requirements).
- **History:** keep each closed poll's result, and show a list of them.

---

## 5. Review questions

1. Polling, a stream, a WebSocket: what does each cost, and when would you choose each?
2. What does the WebSocket handshake do? What happens after it?
3. Why do this module's messages all have a `"type"`?
4. What does Flet's PubSub connect, and what can't it connect? What does a topic add?
5. Why must a PubSub subscription be made in an effect, with a cleanup?
6. What does "the server is in charge" mean? What do clients send, and what do they receive?
7. Why does the live server send the whole room each time instead of only what changed? What's the cost?
8. What are version numbers for? When should a client ignore them?
9. What is presence, and how does the server know who's online?
10. What three things must an app do when its connection breaks?
11. What are exponential back-off and jitter, and what problem does each solve?
12. `await ws.send(msg)` returned without an error. Does that mean the server got the message? How does the app find out?
13. What is an optimistic update? How is a refused one undone?
14. Why match answers on both `by` and `req`?
15. Why is `{"type": "add", "points": 1}` safer than `{"type": "set", "score": 6}`?

---

## 6. Key terms

| Term                         | Meaning                                                                            |
| ---------------------------- | ---------------------------------------------------------------------------------- |
| **Real time**                | Changes reach everyone within moments, without them asking                         |
| **Polling**                  | Asking again and again whether anything changed                                    |
| **Push**                     | The server sends a change as soon as it happens                                    |
| **WebSocket**                | A connection that stays open, where either side can send a message at any time     |
| **Handshake**                | The HTTP request and `101` response that turn a connection into a WebSocket        |
| **Message**                  | One piece of text (here, a JSON object with a `type`) sent over a WebSocket        |
| **PubSub**                   | Publish/subscribe: senders publish to a topic, and everyone subscribed receives it |
| **Topic**                    | A name for a stream of messages, like `chat/general`                               |
| **Session**                  | One user's connection to a Flet app: a browser tab, a window, a phone              |
| **Room**                     | A group of clients that share one state on the server                              |
| **Authoritative server**     | The server holds the true state; clients only send requests                        |
| **Snapshot**                 | The whole state, sent at once                                                      |
| **Delta**                    | Only what changed                                                                  |
| **Version number**           | A counter that goes up with every change, so an older state can be recognised      |
| **Presence**                 | Who is connected right now                                                         |
| **Latency**                  | How long a message takes to get there and back                                     |
| **Back-off**                 | Waiting longer after each failure before trying again                              |
| **Jitter**                   | A random part of the wait, so clients don't all retry at the same moment           |
| **Pending request**          | Sent, but not yet answered                                                         |
| **Optimistic update**        | Showing a change before the server confirms it                                     |
| **Rollback**                 | Undoing a guess when the server says no                                            |
| **Last write wins**          | When two changes collide, the later one silently replaces the earlier one          |
| **Intent**                   | What the user meant ("add 1"), rather than the result they expected ("6")          |
| **Largest remainder method** | Rounding shares so that they add up to the total                                   |

---

## 7. Completion checklist

- [ ] Ran Example 01 with and without the server
- [ ] Chatted between two tabs in Example 02, switched rooms, and opened a third tab late
- [ ] Compared polling and push in Example 03 at three polling rates
- [ ] Went offline, stopped the server and used `--drop` in Example 04
- [ ] Compared waiting and optimistic updates at 1 s lag, and saw a rollback, in Example 05
- [ ] Played the scoreboard with three tabs (or a phone and two tabs) in Example 06
- [ ] Exercise submitted

**Next:** [Module 18: Testing and Debugging](../T18-Testing-and-Debugging/). This module's apps had many moving parts: a server, reconnects, guesses that are rolled back. Next: how to test an app like that automatically, and how to find out what went wrong when it misbehaves.

## References

- [Flet: Pub/Sub](https://docs.flet.dev/cookbook/pub-sub/)
- [Flet: Page](https://docs.flet.dev/controls/page/)
- [Flet: Testing on Android and iOS](https://docs.flet.dev/getting-started/testing-on-mobile/)
- [Flet: Publishing](https://docs.flet.dev/publish/)
- [websockets (Python library)](https://websockets.readthedocs.io/en/stable/) and its [asyncio client](https://websockets.readthedocs.io/en/stable/reference/asyncio/client.html)
- [FastAPI: WebSockets](https://fastapi.tiangolo.com/advanced/websockets/)
- [MDN: The WebSocket API](https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API)
- [RFC 6455: The WebSocket Protocol](https://www.rfc-editor.org/rfc/rfc6455)
- [AWS Architecture Blog: Exponential backoff and jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/)
- [Wikipedia: Largest remainder method](https://en.wikipedia.org/wiki/Largest_remainder_method)
