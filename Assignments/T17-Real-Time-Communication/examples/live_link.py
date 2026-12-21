"""
live_link.py - One WebSocket that stays connected
=================================================
Used by Examples 03-06 and the exercise. No Flet in here: it's plain
asyncio, so you can read it (and test it) on its own.

    link = Link(url, on_message=show, on_status=show_status)
    task = asyncio.create_task(link.run())     # connects, and RECONNECTS, until cancelled
    await link.send({"type": "add", "player": "p1", "points": 1})
    task.cancel()                              # closes the connection

What run() does, for ever:

    connect ──► LIVE: read messages, ping every few seconds
       ▲            │ the connection breaks (Wi-Fi drops, server restarts...)
       │            ▼
       └── WAITING: wait retry_delay(failures) seconds, longer after each failure

Every change of phase goes to on_status(Status(...)), so the screen can
always say what's going on: "Connecting…", "Live · 23 ms",
"Reconnecting in 4 s".

Self-test:  python examples/live_link.py
"""

import asyncio
import json
import os
import random
import time
from dataclasses import dataclass, replace
from urllib.parse import urlencode

import websockets

SERVER = os.environ.get("LIVE_SERVER", "ws://127.0.0.1:8000")
PING_EVERY = 3        # seconds between latency checks
OPEN_TIMEOUT = 5      # give up on a connection attempt after this long


def room_url(kind: str, code: str, player: str, name: str, server: str = SERVER) -> str:
    """room_url("score", "ab12", "p1", "Ana") == "ws://127.0.0.1:8000/score/AB12?player=p1&name=Ana" """
    return f"{server}/{kind}/{code.strip().upper()}?" + urlencode({"player": player, "name": name})


def retry_delay(failures: int, base: float = 0.5, cap: float = 10, rand=random.random) -> float:
    """How long to wait before reconnecting, after `failures` failed tries in a row.

    Twice as long after each failure (0.5, 1, 2, 4, 8, 10, 10 ...), and then a
    random amount between HALF of that and all of it. The randomness is the
    JITTER: when the server restarts, its 200 clients don't all come back in
    the same millisecond and knock it over again."""
    longest = min(base * 2 ** max(failures - 1, 0), cap)
    return longest / 2 + rand() * longest / 2


def is_newer(incoming: dict, current: dict | None) -> bool:
    """Should `incoming` replace what's on screen? Yes, unless it's OLDER.

    Same version is fine: presence changes (someone went offline) are sent
    without a new version number. A lower version is a late arrival, for
    example a slow HTTP answer that lost the race to a WebSocket message.

    Only compare versions from the SAME connection. After a reconnect the
    server may have restarted and counted from 0 again: take its welcome."""
    return current is None or incoming.get("version", 0) >= current.get("version", 0)


def describe(error: BaseException) -> str:
    """A sentence for the screen, not a traceback."""
    if isinstance(error, ConnectionRefusedError):
        return "Nobody is answering. Is the server running?"
    if isinstance(error, (TimeoutError, asyncio.TimeoutError)):
        return "The server took too long to answer."
    if isinstance(error, websockets.ConnectionClosed):
        reason = error.rcvd.reason if error.rcvd and error.rcvd.reason else "no reason given"
        return f"The connection closed ({reason})."
    if isinstance(error, websockets.InvalidStatus):
        return f"The server refused the connection ({error.response.status_code})."
    if isinstance(error, websockets.InvalidURI):
        return f"That isn't a WebSocket address: {error.uri}"
    if isinstance(error, OSError):
        return "Can't reach the server. Check the address and your network."
    return f"{type(error).__name__}: {error}"


@dataclass(frozen=True)
class Status:
    phase: str = "connecting"          # "connecting", "live" or "waiting"
    failures: int = 0                  # failed tries in a row
    retry_at: float = 0.0              # time.monotonic() of the next try (phase "waiting")
    latency_ms: int | None = None      # last ping's round trip
    error: str = ""                    # why the last connection ended

    @property
    def live(self) -> bool:
        return self.phase == "live"

    def text(self, now: float | None = None) -> str:
        if self.phase == "live":
            return "Live" if self.latency_ms is None else f"Live · {self.latency_ms} ms"
        if self.phase == "waiting":
            seconds = max(0, round(self.retry_at - (time.monotonic() if now is None else now)))
            return f"Reconnecting in {seconds} s" if seconds else "Reconnecting…"
        return "Connecting…" if self.failures == 0 else f"Connecting… (try {self.failures + 1})"


class Link:
    """A WebSocket connection that reconnects by itself. See the top of the file."""

    def __init__(self, url: str, on_message, on_status=None, ping_every: float = PING_EVERY):
        self.url = url
        self.on_message = on_message           # called with each message (a dict), except pongs
        self.on_status = on_status or (lambda status: None)
        self.ping_every = ping_every
        self.status = Status()
        self._ws = None
        self._wake = asyncio.Event()           # set by retry_now() to skip the wait
        self._offline_until = 0.0              # drop(offline_for=...) holds off reconnecting

    def _set(self, **changes):
        self.status = replace(self.status, **changes)
        self.on_status(self.status)

    async def run(self):
        """Connect, read, reconnect... until the task running this is cancelled."""
        failures = 0
        while True:
            self._set(phase="connecting", failures=failures)
            try:
                async with websockets.connect(self.url, open_timeout=OPEN_TIMEOUT) as ws:
                    self._ws = ws
                    failures = 0
                    self._set(phase="live", failures=0, error="")
                    pinger = asyncio.create_task(self._ping_forever(ws))
                    try:
                        async for text in ws:           # ends when the connection closes
                            await self._handle(text)
                    finally:
                        pinger.cancel()
                        self._ws = None
                error = "The server closed the connection."
            except (OSError, asyncio.TimeoutError, websockets.WebSocketException) as ex:
                error = describe(ex)
            failures += 1
            delay = max(retry_delay(failures), self._offline_until - time.monotonic())
            self._set(phase="waiting", failures=failures, retry_at=time.monotonic() + delay,
                      latency_ms=None, error=error)
            self._wake.clear()
            try:
                await asyncio.wait_for(self._wake.wait(), delay)   # sleep, unless retry_now()
            except asyncio.TimeoutError:
                pass

    async def _handle(self, text: str):
        try:
            message = json.loads(text)
        except json.JSONDecodeError:
            return                                       # not for us; ignore it
        if not isinstance(message, dict):
            return
        if message.get("type") == "pong":
            sent = message.get("t")
            if isinstance(sent, (int, float)):
                self._set(latency_ms=round((time.monotonic() - sent) * 1000))
            return
        result = self.on_message(message)
        if asyncio.iscoroutine(result):
            await result

    async def _ping_forever(self, ws):
        while True:
            await ws.send(json.dumps({"type": "ping", "t": time.monotonic()}))
            await asyncio.sleep(self.ping_every)

    async def send(self, message: dict) -> bool:
        """Send if connected. Returns False (and sends nothing) if not."""
        if self._ws is None:
            return False
        try:
            await self._ws.send(json.dumps(message))
            return True
        except websockets.ConnectionClosed:
            return False

    def retry_now(self):
        """Stop waiting and try to connect at once (a "Try now" button)."""
        self._offline_until = 0.0
        self._wake.set()

    async def drop(self, offline_for: float = 0):
        """Close the connection as if the network broke, and stay offline for at
        least `offline_for` seconds. run() reconnects after that. (For demos.)"""
        self._offline_until = time.monotonic() + offline_for
        if self._ws is not None:
            await self._ws.close(code=4000, reason="dropped on purpose")


# ===========================================================================
# Self-test:  python examples/live_link.py
# ===========================================================================


def _test():
    results = []

    def check(name, condition):
        results.append(bool(condition))
        print(f"{'PASS' if condition else 'FAIL'}  {name}")

    check("room_url", room_url("score", " ab12 ", "p1", "Ana B") ==
          "ws://127.0.0.1:8000/score/AB12?player=p1&name=Ana+B" or SERVER != "ws://127.0.0.1:8000")
    check("retry_delay doubles", [retry_delay(n, rand=lambda: 1) for n in range(1, 7)] == [0.5, 1, 2, 4, 8, 10])
    check("retry_delay jitter is half to all", retry_delay(3, rand=lambda: 0) == 1.0)
    check("retry_delay is never 0", min(retry_delay(1) for _ in range(1000)) >= 0.25)
    check("is_newer: first state", is_newer({"version": 0}, None))
    check("is_newer: same version", is_newer({"version": 4}, {"version": 4}))
    check("is_newer: older", not is_newer({"version": 3}, {"version": 4}))
    check("describe refused", "server running" in describe(ConnectionRefusedError()))
    check("Status text live", Status("live", latency_ms=23).text() == "Live · 23 ms")
    check("Status text waiting", Status("waiting", retry_at=10.4).text(now=6) == "Reconnecting in 4 s")
    check("Status text second try", Status("connecting", failures=1).text() == "Connecting… (try 2)")

    async def refused():
        statuses = []
        link = Link("ws://127.0.0.1:9/nothing", print, statuses.append)
        task = asyncio.create_task(link.run())
        await asyncio.sleep(0.3)
        task.cancel()
        return statuses

    statuses = asyncio.run(refused())
    check("no server: connecting, then waiting", [s.phase for s in statuses[:2]] == ["connecting", "waiting"]
          and statuses[1].failures == 1 and statuses[1].error)

    print(f"\n{sum(results)}/{len(results)} checks passed")


if __name__ == "__main__":
    _test()
