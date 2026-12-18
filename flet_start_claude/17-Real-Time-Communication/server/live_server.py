"""
live_server.py - The server for Module 17
=========================================
A small FastAPI server that keeps ROOMS of people in sync over
WebSockets. Keep it running in its own terminal while you work:

    python server/live_server.py

Options:
    --port 8000         another port, if 8000 is taken
    --host 0.0.0.0      let OTHER devices (your phone, a friend's laptop) connect; see the README
    --delay 0.8         wait 0.8 s before handling each message (a slow network)
    --drop 20           cut every connection at a random moment, about every 20 s (a bad network)

Everything lives in memory: restart the server and every room is gone.

THE SERVER IS IN CHARGE
    Clients never change the state themselves. They SEND A REQUEST
    ("give Ana 1 point"). The server applies it, adds 1 to the room's
    `version`, and sends the whole new state to EVERY client in the room,
    including the one who asked. So every screen shows the same thing,
    in the same order.

ENDPOINTS
  Demos (Examples 01-03)
    WS   /echo                       sends back whatever you send, with a timestamp
    WS   /ticker                     sends {"n": 1}, {"n": 2}, ... once a second, by itself
    GET  /counter/{room}             a shared counter's value (for POLLING)
    WS   /counter/{room}             the same counter, pushed (send {"type": "add", "by": 1})
  Scoreboard (Examples 04-06)
    WS   /score/{room}?player=ID&name=Ana
    GET  /score/{room}               the room's state, as JSON
  Poll (the exercise)
    WS   /poll/{room}?player=ID&name=Ana
    GET  /poll/{room}
  GET  /health                       {"ok": true, "rooms": ..., "connections": ...}

MESSAGES (JSON text, one object per message, always with a "type")
  client -> server, scoreboard:
    {"type": "add", "player": "<id>", "points": 1, "req": 7}     req: any number; echoed back so you know it's yours
    {"type": "rename", "name": "Ana B"}
    {"type": "reset", "req": 8}
    {"type": "ping", "t": 1734456789.123}                         answered with a pong, for measuring latency
  client -> server, poll:
    {"type": "ask", "question": "Lunch?", "options": ["Pizza", "Tacos"]}   the first person in the room is the host
    {"type": "vote", "option": 1, "req": 3}
    {"type": "close"}  /  {"type": "open"}
  server -> client:
    {"type": "welcome", "you": "<id>", "state": {...}}            first message after connecting
    {"type": "state", "state": {...}, "cause": {...}}             after every change, to everyone
    {"type": "error", "message": "...", "req": 7}                 to the sender only
    {"type": "pong", "t": ...}
"""

import argparse
import asyncio
import json
import random
import time
from dataclasses import dataclass, field

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

app = FastAPI(title="Live server (Module 17)")
SETTINGS = {"delay": 0.0, "drop": 0.0}

COLOURS = ["#e53935", "#1e88e5", "#43a047", "#fb8c00", "#8e24aa", "#00897b", "#6d4c41", "#d81b60"]
MAX_NAME = 20


def clean_name(name: str | None, fallback: str) -> str:
    name = " ".join((name or "").split())[:MAX_NAME]
    return name or fallback


# --------------------------------------------------------------------------
# Rooms
# --------------------------------------------------------------------------


@dataclass
class Person:
    id: str
    name: str
    colour: str
    sockets: set = field(default_factory=set)   # one person may be connected twice (two tabs)

    @property
    def online(self) -> bool:
        return bool(self.sockets)


class Room:
    """What every room has: people, a version number, and a way to tell everyone."""

    kind = "room"

    def __init__(self, code: str):
        self.code = code
        self.version = 0
        self.people: dict[str, Person] = {}
        self.log: list[dict] = []                    # the last few changes, newest first

    def join(self, ws: WebSocket, person_id: str, name: str) -> Person:
        person = self.people.get(person_id)
        if person is None:
            person = Person(person_id, name, COLOURS[len(self.people) % len(COLOURS)])
            self.people[person_id] = person
            self.joined(person)
        else:
            person.name = name or person.name
        person.sockets.add(ws)
        return person

    def joined(self, person: Person) -> None:
        pass

    def leave(self, ws: WebSocket, person: Person) -> None:
        person.sockets.discard(ws)

    def note(self, text: str, by: Person | None) -> dict:
        self.version += 1
        entry = {"version": self.version, "text": text, "by": by.id if by else None, "at": time.time()}
        self.log = [entry] + self.log[:19]
        return entry

    def sockets(self):
        for person in self.people.values():
            for ws in person.sockets:
                yield person, ws

    def state_for(self, viewer: Person | None) -> dict:
        raise NotImplementedError

    def handle(self, person: Person, msg: dict) -> dict | None:
        """Apply a request. Return a `cause` dict if the state changed; raise ValueError to refuse."""
        raise NotImplementedError


class ScoreRoom(Room):
    kind = "score"

    def __init__(self, code: str):
        super().__init__(code)
        self.scores: dict[str, int] = {}

    def joined(self, person: Person) -> None:
        self.scores[person.id] = 0

    def state_for(self, viewer: Person | None) -> dict:
        return {
            "room": self.code,
            "version": self.version,
            "players": [
                {"id": p.id, "name": p.name, "colour": p.colour, "score": self.scores.get(p.id, 0), "online": p.online}
                for p in self.people.values()
            ],
            "log": self.log[:8],
        }

    def handle(self, person: Person, msg: dict) -> dict | None:
        kind = msg.get("type")
        if kind == "add":
            target = self.people.get(str(msg.get("player")))
            points = msg.get("points")
            if target is None:
                raise ValueError("No such player in this room")
            if not isinstance(points, int) or isinstance(points, bool) or not -10 <= points <= 10 or points == 0:
                raise ValueError("points must be a whole number from -10 to 10, not 0")
            self.scores[target.id] += points
            sign = "+" if points > 0 else "−"
            who = "themselves" if target is person else target.name
            return self.note(f"{person.name} gave {who} {sign}{abs(points)}", person)
        if kind == "reset":
            for pid in self.scores:
                self.scores[pid] = 0
            return self.note(f"{person.name} reset the scores", person)
        if kind == "rename":
            old, person.name = person.name, clean_name(msg.get("name"), person.name)
            return self.note(f"{old} is now {person.name}", person)
        raise ValueError(f"Unknown message type: {kind!r}")


class PollRoom(Room):
    kind = "poll"

    def __init__(self, code: str):
        super().__init__(code)
        self.host: str | None = None
        self.question = ""
        self.options: list[str] = []
        self.votes: dict[str, int] = {}
        self.open = False

    def joined(self, person: Person) -> None:
        if self.host is None:
            self.host = person.id

    def state_for(self, viewer: Person | None) -> dict:
        counts = [0] * len(self.options)
        for choice in self.votes.values():
            counts[choice] += 1
        return {
            "room": self.code,
            "version": self.version,
            "host": self.host,
            "question": self.question,
            "options": self.options,
            "counts": counts,
            "open": self.open,
            "your_vote": self.votes.get(viewer.id) if viewer else None,   # each person gets THEIR vote
            "people": [{"id": p.id, "name": p.name, "online": p.online, "voted": p.id in self.votes}
                       for p in self.people.values()],
            "log": self.log[:8],
        }

    def handle(self, person: Person, msg: dict) -> dict | None:
        kind = msg.get("type")
        if kind == "ask":
            if person.id != self.host:
                raise ValueError("Only the host can ask a question")
            question = " ".join(str(msg.get("question", "")).split())[:120]
            options = [" ".join(str(o).split())[:40] for o in msg.get("options", []) if str(o).strip()]
            if not question:
                raise ValueError("Write a question")
            if not 2 <= len(options) <= 6:
                raise ValueError("Give 2 to 6 options")
            self.question, self.options, self.votes, self.open = question, options, {}, True
            return self.note(f"{person.name} asked: {question}", person)
        if kind == "vote":
            option = msg.get("option")
            if not self.open:
                raise ValueError("Voting is closed")
            if not isinstance(option, int) or isinstance(option, bool) or not 0 <= option < len(self.options):
                raise ValueError("No such option")
            changed = person.id in self.votes
            self.votes[person.id] = option
            return self.note(f"{person.name} {'changed their vote' if changed else 'voted'}", person)
        if kind in ("close", "open"):
            if person.id != self.host:
                raise ValueError("Only the host can do that")
            if not self.options:
                raise ValueError("Ask a question first")
            self.open = kind == "open"
            return self.note(f"{person.name} {'opened' if self.open else 'closed'} the poll", person)
        raise ValueError(f"Unknown message type: {kind!r}")


ROOMS: dict[tuple[str, str], Room] = {}
KINDS = {"score": ScoreRoom, "poll": PollRoom}


def get_room(kind: str, code: str) -> Room:
    code = code.upper()[:12]
    key = (kind, code)
    if key not in ROOMS:
        ROOMS[key] = KINDS[kind](code)
    return ROOMS[key]


async def send_safely(ws: WebSocket, message: dict) -> None:
    try:
        await ws.send_json(message)
    except Exception:
        pass                       # that client is gone; its own handler will clean up


async def broadcast(room: Room, cause: dict | None) -> None:
    """Send every connection the new state. Each person gets their own copy (state_for)."""
    await asyncio.gather(*(send_safely(ws, {"type": "state", "state": room.state_for(person), "cause": cause})
                           for person, ws in list(room.sockets())))


async def maybe_drop(ws: WebSocket) -> None:
    """--drop: close this connection at a random moment, like a train going into a tunnel."""
    while SETTINGS["drop"]:
        await asyncio.sleep(random.uniform(0.3, 1.7) * SETTINGS["drop"])
        await ws.close(code=1012, reason="dropped by --drop")
        return


async def room_session(ws: WebSocket, kind: str, code: str, player: str | None, name: str | None) -> None:
    await ws.accept()
    if not player:
        await ws.send_json({"type": "error", "message": "Connect with ?player=<an id>&name=<a name>"})
        await ws.close(code=1008)
        return
    room = get_room(kind, code)
    person = room.join(ws, player[:40], clean_name(name, "Player"))
    dropper = asyncio.create_task(maybe_drop(ws))
    try:
        await ws.send_json({"type": "welcome", "you": person.id, "state": room.state_for(person)})
        await broadcast(room, None)                  # everyone else sees them come online
        while True:
            text = await ws.receive_text()
            try:
                msg = json.loads(text)
            except json.JSONDecodeError:
                msg = None
            if not isinstance(msg, dict):
                await ws.send_json({"type": "error", "message": "Send one JSON object, like {\"type\": \"ping\"}"})
                continue
            if msg.get("type") == "ping":            # answered at once: it measures the network
                await ws.send_json({"type": "pong", "t": msg.get("t")})
                continue
            if SETTINGS["delay"]:
                await asyncio.sleep(SETTINGS["delay"])
            try:
                cause = room.handle(person, msg)
            except ValueError as ex:
                await ws.send_json({"type": "error", "message": str(ex), "req": msg.get("req")})
                continue
            if cause is not None:
                await broadcast(room, {**cause, "req": msg.get("req")})
    except WebSocketDisconnect:
        pass
    except Exception as ex:                          # a bug or a broken connection: tell the log, drop the client
        print(f"[{kind}/{code}] closing {person.name}: {type(ex).__name__}: {ex}")
    finally:
        dropper.cancel()
        room.leave(ws, person)
        await broadcast(room, None)                  # everyone else sees them go offline


@app.websocket("/score/{code}")
async def score_ws(ws: WebSocket, code: str, player: str | None = None, name: str | None = None):
    await room_session(ws, "score", code, player, name)


@app.websocket("/poll/{code}")
async def poll_ws(ws: WebSocket, code: str, player: str | None = None, name: str | None = None):
    await room_session(ws, "poll", code, player, name)


@app.get("/score/{code}")
def score_state(code: str):
    return get_room("score", code).state_for(None)


@app.get("/poll/{code}")
def poll_state(code: str):
    return get_room("poll", code).state_for(None)


# --------------------------------------------------------------------------
# Demos
# --------------------------------------------------------------------------


@app.websocket("/echo")
async def echo(ws: WebSocket):
    await ws.accept()
    try:
        while True:
            text = await ws.receive_text()
            await ws.send_json({"you_sent": text, "server_time": time.time()})
    except WebSocketDisconnect:
        pass


@app.websocket("/ticker")
async def ticker(ws: WebSocket):
    await ws.accept()
    n = 0
    try:
        while True:
            n += 1
            await ws.send_json({"n": n, "server_time": time.time()})
            await asyncio.sleep(1)
    except (WebSocketDisconnect, RuntimeError):
        pass


COUNTERS: dict[str, dict] = {}                     # room -> {"value", "version", "sockets"}


def counter(code: str) -> dict:
    return COUNTERS.setdefault(code.upper(), {"value": 0, "version": 0, "sockets": set(), "requests": 0})


@app.get("/counter/{code}")
def counter_get(code: str):
    c = counter(code)
    c["requests"] += 1
    return {"value": c["value"], "version": c["version"], "requests": c["requests"]}


@app.websocket("/counter/{code}")
async def counter_ws(ws: WebSocket, code: str):
    await ws.accept()
    c = counter(code)
    c["sockets"].add(ws)
    try:
        await ws.send_json({"type": "state", "value": c["value"], "version": c["version"]})
        while True:
            msg = await ws.receive_json()
            if not isinstance(msg, dict):
                continue
            if msg.get("type") == "ping":
                await ws.send_json({"type": "pong", "t": msg.get("t")})
                continue
            if msg.get("type") == "add" and isinstance(msg.get("by"), int):
                if SETTINGS["delay"]:
                    await asyncio.sleep(SETTINGS["delay"])
                c["value"] += msg["by"]
                c["version"] += 1
                state = {"type": "state", "value": c["value"], "version": c["version"]}
                await asyncio.gather(*(send_safely(s, state) for s in list(c["sockets"])))
    except (WebSocketDisconnect, ValueError):       # ValueError: not JSON; just drop that client
        pass
    finally:
        c["sockets"].discard(ws)


@app.get("/health")
def health():
    connections = sum(len(p.sockets) for r in ROOMS.values() for p in r.people.values())
    return {"ok": True, "rooms": len(ROOMS), "connections": connections, **SETTINGS}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="The live server for Module 17")
    parser.add_argument("--host", default="127.0.0.1", help="0.0.0.0 to allow other devices")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--delay", type=float, default=0.0, help="seconds to wait before handling each message")
    parser.add_argument("--drop", type=float, default=0.0, help="cut each connection after about this many seconds")
    args = parser.parse_args()
    SETTINGS["delay"], SETTINGS["drop"] = args.delay, args.drop
    print(f"Live server on ws://{args.host}:{args.port}  (delay {args.delay}s, drop {args.drop or 'off'})")
    if args.host == "0.0.0.0":
        print("Other devices: use this computer's IP address, e.g. ws://192.168.1.20:%d" % args.port)
    # Ping each client every 5 s; a client that doesn't answer in 5 s is treated as gone.
    uvicorn.run(app, host=args.host, port=args.port, ws_ping_interval=5, ws_ping_timeout=5, log_level="warning")
