"""
live_client.py - Talking to the Campus Live API (shared by this module's examples)
===================================================================================
Module 12 built the habits: one place for the API, data as frozen
dataclasses, and ONE exception with words for people. This file does the
same for the live server, so each example can get on with its topic.

    from live_client import get_weather, get_buses, LiveError

    weather = await get_weather()                 # a Weather
    buses = await get_buses(slow=2)               # extra params cause trouble on purpose:
    places = await get_occupancy(fail=1)          #   ?slow=2 waits longer, ?fail=1 answers 503

    async for item in feed(per_second=5):         # a STREAM: items as they happen
        print(item.text)

Run this file to check it (no server needed: it brings a pretend one):
    python examples/live_client.py
"""

import asyncio
import json
import math
import os
import sys
from dataclasses import dataclass
from datetime import datetime

import httpx

BASE_URL = os.environ.get("LIVE_API", "http://127.0.0.1:8000")
TIMEOUT = 5          # seconds
TRANSPORT = None     # the self-test swaps in a pretend server


# ===========================================================================
# The data
# ===========================================================================


@dataclass(frozen=True)
class Place:
    id: int
    name: str
    count: int
    capacity: int

    @property
    def fill(self) -> float:
        return self.count / self.capacity if self.capacity else 0


@dataclass(frozen=True)
class Bus:
    route: str
    destination: str
    arrives_at: datetime
    late_minutes: float


@dataclass(frozen=True)
class Weather:
    temp_c: float
    feels_like_c: float
    humidity: int
    wind_kph: float
    condition: str
    at: datetime


@dataclass(frozen=True)
class Reading:
    at: datetime
    temp_c: float


@dataclass(frozen=True)
class Lot:
    name: str
    free: int
    total: int


@dataclass(frozen=True)
class FeedItem:
    n: int
    at: datetime
    kind: str
    text: str


class LiveError(Exception):
    """Anything that went wrong, with a message for people."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.message = message
        self.status = status


# ===========================================================================
# Requests
# ===========================================================================


def _client(timeout=TIMEOUT) -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=BASE_URL, timeout=timeout, transport=TRANSPORT)


def _error_for(response: httpx.Response) -> LiveError:
    try:
        detail = response.json().get("detail")
    except ValueError:
        detail = None
    return LiveError(detail if isinstance(detail, str) else f"The server said {response.status_code}",
                     response.status_code)


def _no_answer(error: httpx.HTTPError, timeout) -> LiveError:
    if isinstance(error, httpx.ConnectError):
        return LiveError(f"Can't reach the server at {BASE_URL}. Is it running?")
    if isinstance(error, httpx.TimeoutException):
        return LiveError(f"No answer within {timeout} s")
    return LiveError("Network problem")


async def get_json(path: str, params: dict | None = None, timeout=TIMEOUT):
    """GET path and return the JSON, or raise LiveError."""
    try:
        async with _client(timeout) as http:
            response = await http.get(path, params=params)
    except httpx.HTTPError as error:
        raise _no_answer(error, timeout) from error
    if response.is_error:
        raise _error_for(response)
    try:
        return response.json()
    except ValueError:
        raise LiveError("The server sent something that isn't JSON.") from None


async def get_occupancy(**trouble) -> list:
    data = await get_json("/occupancy", trouble)
    return [Place(p["id"], p["name"], p["count"], p["capacity"]) for p in data]


async def get_buses(**trouble) -> list:
    data = await get_json("/buses", trouble)
    return [Bus(b["route"], b["destination"], datetime.fromisoformat(b["arrives_at"]), b["late_minutes"]) for b in data]


async def get_weather(**trouble) -> Weather:
    w = await get_json("/weather", trouble)
    return Weather(w["temp_c"], w["feels_like_c"], w["humidity"], w["wind_kph"], w["condition"],
                   datetime.fromisoformat(w["at"]))


async def get_history(minutes: int = 60, **trouble) -> list:
    data = await get_json("/weather/history", {"minutes": minutes, **trouble})
    return [Reading(datetime.fromisoformat(r["at"]), r["temp_c"]) for r in data]


async def get_parking(**trouble) -> list:
    data = await get_json("/parking", trouble)
    return [Lot(lot["name"], lot["free"], lot["total"]) for lot in data]


async def feed(per_second: float = 2, **trouble):
    """An ASYNC GENERATOR: `async for item in feed():` gets each item as the
    server sends it, for as long as you keep listening.

    The request stays open. httpx hands over the body line by line as it
    arrives (aiter_lines), and each line is one JSON object. When the loop
    that uses this stops (break, an exception, or its task is cancelled),
    the `async with` blocks close the connection, and the server sees the
    stream end."""
    timeout = httpx.Timeout(TIMEOUT, read=30)          # up to 30 s between lines
    try:
        async with _client(timeout) as http:
            async with http.stream("GET", "/feed", params={"per_second": per_second, **trouble}) as response:
                if response.is_error:
                    await response.aread()
                    raise _error_for(response)
                async for line in response.aiter_lines():
                    if line.strip():
                        d = json.loads(line)
                        yield FeedItem(d["n"], datetime.fromisoformat(d["at"]), d["kind"], d["text"])
    except httpx.HTTPError as error:
        raise _no_answer(error, TIMEOUT) from error


# ===========================================================================
# Small helpers for the screens
# ===========================================================================


def ago_text(then: datetime | None, now: datetime) -> str:
    """'just now', '12 s ago', '3 min ago', or 'at 14:05' for anything older than an hour."""
    if then is None:
        return "never"
    seconds = (now - then).total_seconds()
    if seconds < 5:
        return "just now"
    if seconds < 60:
        return f"{int(seconds)} s ago"
    if seconds < 3600:
        return f"{int(seconds // 60)} min ago"
    return f"at {then:%H:%M}"


def countdown_text(at: datetime, now: datetime) -> str:
    """'Due', or whole minutes rounded up: '1 min', '12 min'."""
    seconds = (at - now).total_seconds()
    if seconds <= 20:
        return "Due"
    return f"{math.ceil(seconds / 60)} min"


def backoff(failures: int, every: float, cap: float = 60) -> float:
    """How long to wait before the next try: `every` when all is well, then
    twice as long after each failure in a row, but never more than `cap`.
    backoff(0, 5) == 5, backoff(1, 5) == 10, backoff(2, 5) == 20, backoff(9, 5) == 60"""
    return min(every * 2 ** failures, cap)


# ===========================================================================
# Self-test:  python examples/live_client.py
# ===========================================================================


def _pretend_server(request: httpx.Request) -> httpx.Response:
    path, q = request.url.path, request.url.params
    if q.get("fail") == "1":
        return httpx.Response(503, json={"detail": "The server is busy. Try again soon."})
    if path == "/weather":
        return httpx.Response(200, json={"temp_c": 14.2, "feels_like_c": 13, "humidity": 60, "wind_kph": 9.5,
                                         "condition": "Cloudy", "at": "2026-03-10T14:05:00"})
    if path == "/buses":
        return httpx.Response(200, json=[{"route": "2", "destination": "North campus", "stop": "Library stop",
                                          "arrives_at": "2026-03-10T14:09:00", "late_minutes": 1}])
    if path == "/weather/history":
        n = int(q["minutes"])
        return httpx.Response(200, json=[{"at": f"2026-03-10T14:0{m}:00", "temp_c": 14 + m / 10} for m in range(n)])
    if path == "/feed":
        lines = "".join(json.dumps({"n": i, "at": "2026-03-10T14:05:00", "kind": "door", "text": f"item {i}"}) + "\n"
                        for i in range(1, 4))
        return httpx.Response(200, content=lines.encode())
    if path == "/html":
        return httpx.Response(200, text="<html>Log in to Wi-Fi</html>")
    return httpx.Response(404, json={"detail": "Not Found"})


def _test():
    global TRANSPORT
    TRANSPORT = httpx.MockTransport(_pretend_server)
    results = []

    def check(name, condition):
        results.append(bool(condition))
        print(("PASS  " if condition else "FAIL  ") + name)

    async def run():
        w = await get_weather()
        check("get_weather() makes a Weather with a real datetime", w.temp_c == 14.2 and w.at == datetime(2026, 3, 10, 14, 5))
        b = await get_buses()
        check("get_buses() parses arrives_at", b[0].arrives_at == datetime(2026, 3, 10, 14, 9) and b[0].route == "2")
        h = await get_history(minutes=3)
        check("get_history() sends ?minutes= and returns Readings", len(h) == 3 and h[2].temp_c == 14.2)
        try:
            await get_weather(fail=1)
            check("a 503 raises LiveError with the server's words", False)
        except LiveError as e:
            check("a 503 raises LiveError with the server's words", e.status == 503 and "busy" in e.message)
        try:
            await get_json("/html")
            check("HTML instead of JSON raises LiveError", False)
        except LiveError as e:
            check("HTML instead of JSON raises LiveError", "isn't JSON" in e.message)
        items = [item async for item in feed()]
        check("feed() yields one FeedItem per line", [i.n for i in items] == [1, 2, 3] and items[0].text == "item 1")

    asyncio.run(run())
    now = datetime(2026, 3, 10, 14, 5, 0)
    check("ago_text()", [ago_text(datetime(2026, 3, 10, 14, 4, s), now) for s in (58, 30)] == ["just now", "30 s ago"]
          and ago_text(datetime(2026, 3, 10, 14, 1), now) == "4 min ago" and ago_text(datetime(2026, 3, 10, 12, 0), now) == "at 12:00")
    check("countdown_text()", [countdown_text(datetime(2026, 3, 10, 14, 5, s), now) for s in (10, 50)] == ["Due", "1 min"]
          and countdown_text(datetime(2026, 3, 10, 14, 16, 30), now) == "12 min")
    check("backoff()", [backoff(f, 5) for f in range(5)] == [5, 10, 20, 40, 60] and backoff(0, 90) == 60)
    print(f"\n{sum(results)}/{len(results)} checks passed")


if __name__ == "__main__":
    if "--live" in sys.argv:          # against the real server
        async def live():
            print(await get_weather())
            print((await get_buses())[:2])
            async for item in feed(per_second=4):
                print(item)
                if item.n == 3:
                    break
        asyncio.run(live())
    else:
        _test()
