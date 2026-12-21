"""
campus_client.py - Talking to the Campus API (shared by this module's examples)
================================================================================
Every example needs the same things: the server's address, Event objects
instead of raw dictionaries, and one sensible way of dealing with
errors. They live here, so each example can get on with its own topic.

    from campus_client import CampusClient, ApiError

    api = CampusClient()                         # http://127.0.0.1:8000
    events = await api.events(q="pizza")         # a list of Event
    try:
        await api.rsvp(2)
    except ApiError as error:
        print(error.message)                     # "Sorry, this event is full"

THREE LAYERS, each with one job:
    httpx                 sends a request, gets a response (status, headers, body)
    CampusClient          knows the API: which URL, which method, which body;
                          turns JSON into Events and failures into ApiError
    your app              shows Events, and error.message when something fails
The app never sees httpx, JSON or status codes. If the API changes, only
this file does.

ApiError is the ONE exception the app has to catch. It carries:
    message   words you can show the user
    status    the HTTP status (404, 409, ...), or None if there was no
              answer at all (server down, timeout)
    fields    for a 422: {"title": "Give the event a title", ...}, ready
              to put under the matching form fields

The server's address comes from the CAMPUS_API environment variable, if
set (e.g. CAMPUS_API=http://192.168.1.20:8000 to use a laptop's server
from a phone), else http://127.0.0.1:8000.

Check it (no server needed; it uses a pretend one):
    python examples/campus_client.py
"""

import asyncio
import json
import os
from dataclasses import dataclass
from datetime import datetime

import httpx

BASE_URL = os.environ.get("CAMPUS_API", "http://127.0.0.1:8000")
API_KEY = os.environ.get("CAMPUS_API_KEY", "club-secret")
TIMEOUT = 5.0  # seconds; past this, give up and say so

# What to say when the server gives a status but no message of its own.
STATUS_WORDS = {
    400: "The server didn't understand the request.",
    401: "You need to be signed in to do that.",
    403: "You're not allowed to do that.",
    404: "That doesn't exist (any more).",
    409: "That clashes with something already there.",
    422: "Please check the form.",
    429: "Too many requests. Wait a moment and try again.",
    500: "Something went wrong on the server.",
    502: "The server is having trouble. Try again soon.",
    503: "The server is busy. Try again soon.",
}


# ===========================================================================
# Data
# ===========================================================================


@dataclass(frozen=True)
class Event:
    id: int
    title: str
    starts_at: datetime
    location: str
    capacity: int
    going: int

    @property
    def spaces_left(self) -> int:
        return max(0, self.capacity - self.going)

    @property
    def full(self) -> bool:
        return self.going >= self.capacity


def event_from_json(data: dict) -> Event:
    """JSON has no datetime type: the server sends "2026-12-18T18:00:00",
    a string, and we turn it back into a datetime here, once."""
    return Event(
        id=int(data["id"]),
        title=data["title"],
        starts_at=datetime.fromisoformat(data["starts_at"]),
        location=data["location"],
        capacity=int(data["capacity"]),
        going=int(data["going"]),
    )


def when_text(starts_at: datetime, now: datetime) -> str:
    """'Today 18:00', 'Tomorrow 17:30', 'Sat 19 Dec, 14:00'."""
    days = (starts_at.date() - now.date()).days
    if days == 0:
        return f"Today {starts_at:%H:%M}"
    if days == 1:
        return f"Tomorrow {starts_at:%H:%M}"
    if days == -1:
        return f"Yesterday {starts_at:%H:%M}"
    return f"{starts_at:%a %d %b, %H:%M}"


# ===========================================================================
# Errors
# ===========================================================================


class ApiError(Exception):
    def __init__(self, message: str, status: int | None = None, fields: dict | None = None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.fields = fields or {}


def error_from_response(response: httpx.Response) -> ApiError:
    """Turn a 4xx/5xx response into an ApiError, using the server's own
    words when it sent some. FastAPI sends {"detail": "..."} for most
    errors, and {"detail": [{"loc": [...], "msg": "..."}, ...]} for 422."""
    try:
        body = response.json()
    except ValueError:  # not JSON at all
        body = None
    detail = body.get("detail") if isinstance(body, dict) else None
    fields = {}
    if isinstance(detail, list):  # validation errors: one per field
        for problem in detail:
            location = problem.get("loc") or ["?"]
            fields.setdefault(str(location[-1]), problem.get("msg", "Not valid"))
        message = STATUS_WORDS[422]
    elif isinstance(detail, str) and detail:
        message = detail
    else:
        message = STATUS_WORDS.get(response.status_code, f"The server said {response.status_code}.")
    return ApiError(message, response.status_code, fields)


# ===========================================================================
# The client
# ===========================================================================


class CampusClient:
    def __init__(self, base_url: str = BASE_URL, api_key: str = API_KEY, timeout: float = TIMEOUT, transport=None):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.transport = transport  # tests pass a pretend server here

    async def request(self, method: str, path: str, *, params=None, json=None, needs_key=False) -> httpx.Response:
        """Send one request; return the response, or raise ApiError.
        A new AsyncClient per request is simplest; an app making many
        requests would keep one open, to reuse the connection."""
        headers = {"X-API-Key": self.api_key} if needs_key and self.api_key else {}
        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout, transport=self.transport) as http:
                response = await http.request(method, path, params=params, json=json, headers=headers)
        except httpx.ConnectError:
            raise ApiError(f"Can't reach the server at {self.base_url}. Is it running?") from None
        except httpx.TimeoutException:
            seconds = "1 second" if self.timeout == 1 else f"{self.timeout:g} seconds"
            raise ApiError(f"The server didn't answer within {seconds}.") from None
        except httpx.HTTPError as error:  # anything else that went wrong on the way
            raise ApiError(f"Network problem: {type(error).__name__}") from None
        if response.is_error:  # 4xx or 5xx
            raise error_from_response(response)
        return response

    async def _json(self, method, path, **kwargs):
        response = await self.request(method, path, **kwargs)
        try:
            return response.json()
        except ValueError:
            raise ApiError("The server sent something that isn't JSON.", response.status_code) from None

    # ---- events ---------------------------------------------------------------
    async def events(self, q: str = "", when: str = "upcoming") -> list[Event]:
        data = await self._json("GET", "/events", params={"q": q, "when": when})
        return [event_from_json(item) for item in data]

    async def event(self, event_id: int) -> Event:
        return event_from_json(await self._json("GET", f"/events/{event_id}"))

    async def create_event(self, title: str, starts_at: datetime, location: str, capacity: int) -> Event:
        body = {"title": title, "starts_at": starts_at.isoformat(timespec="minutes"), "location": location, "capacity": capacity}
        return event_from_json(await self._json("POST", "/events", json=body, needs_key=True))

    async def update_event(self, event_id: int, **changes) -> Event:
        """PATCH: send only the fields that changed."""
        body = {k: (v.isoformat(timespec="minutes") if isinstance(v, datetime) else v) for k, v in changes.items()}
        return event_from_json(await self._json("PATCH", f"/events/{event_id}", json=body, needs_key=True))

    async def delete_event(self, event_id: int) -> None:
        await self.request("DELETE", f"/events/{event_id}", needs_key=True)  # 204: no body

    async def rsvp(self, event_id: int) -> Event:
        return event_from_json(await self._json("POST", f"/events/{event_id}/rsvp"))

    async def cancel_rsvp(self, event_id: int) -> Event:
        return event_from_json(await self._json("DELETE", f"/events/{event_id}/rsvp"))


# ===========================================================================
# Trying again
# ===========================================================================


def worth_retrying(error: ApiError) -> bool:
    """No answer at all, 429 (slow down) and 5xx (server trouble) might
    work next time. Other 4xx won't: the request itself is wrong."""
    return error.status is None or error.status == 429 or error.status >= 500


async def retrying(call, attempts: int = 3, first_wait: float = 0.5, on_retry=None):
    """await call() up to `attempts` times, waiting longer each time
    (0.5 s, 1 s, 2 s...: "exponential backoff"). Only for requests that
    are safe to repeat (GET, PUT, DELETE), never a POST that creates
    something: the first one may have worked, with only the answer lost.

        events = await retrying(lambda: api.events())
    """
    wait = first_wait
    for attempt in range(1, attempts + 1):
        try:
            return await call()
        except ApiError as error:
            if attempt == attempts or not worth_retrying(error):
                raise
            if on_retry:
                on_retry(attempt, error, wait)
            await asyncio.sleep(wait)
            wait *= 2


# ===========================================================================
# Self-test: a pretend server (httpx.MockTransport), so no real one needed
# ===========================================================================

SEEN = []  # every request the pretend server got, so tests can check what was sent
SAMPLE = {"id": 1, "title": "Hack night", "starts_at": "2026-03-10T19:00:00", "location": "Bolin 116", "capacity": 25, "going": 9}


def _pretend_server(request: httpx.Request) -> httpx.Response:
    """Answers like the real API would, for a few known requests."""
    SEEN.append(request)
    path, method = request.url.path, request.method
    if path == "/events" and method == "GET":
        return httpx.Response(200, json=[SAMPLE])
    if path == "/events" and method == "POST":
        if request.headers.get("x-api-key") != "club-secret":
            return httpx.Response(401, json={"detail": "Missing or wrong API key"})
        data = json.loads(request.content)
        if not data["title"].strip():
            return httpx.Response(422, json={"detail": [{"loc": ["body", "title"], "msg": "Give the event a title"}]})
        return httpx.Response(201, json={**data, "id": 7, "going": 0})
    if path == "/events/2/rsvp":
        return httpx.Response(409, json={"detail": "Sorry, this event is full"})
    if path == "/events/99":
        return httpx.Response(404, json={"detail": "Event not found"})
    if path == "/events/3":
        return httpx.Response(204)
    if path == "/events/4":
        return httpx.Response(200, text="<h1>Welcome to the campus Wi-Fi</h1>")
    if path == "/events/5":
        return httpx.Response(503)  # no body at all
    if path == "/events/6":
        raise httpx.ConnectError("refused", request=request)
    if path == "/events/8":
        raise httpx.ReadTimeout("slow", request=request)
    if path == "/events/9":  # busy twice, then fine
        tries = sum(r.url.path == "/events/9" for r in SEEN)
        return httpx.Response(503) if tries % 3 else httpx.Response(200, json={**SAMPLE, "id": 9})
    return httpx.Response(404, json={"detail": "Not found"})


async def _test():
    api = CampusClient("http://test", transport=httpx.MockTransport(_pretend_server))
    results = []

    async def attempt(name, check):
        try:
            ok = bool(await check())
        except Exception as error:
            name, ok = f"{name}  ({type(error).__name__}: {error})", False
        results.append(ok)
        print(("PASS  " if ok else "FAIL  ") + name)

    async def error_of(coro):
        try:
            await coro
        except ApiError as error:
            return error
        return None

    async def parse():
        event = event_from_json(SAMPLE)
        return event.starts_at == datetime(2026, 3, 10, 19) and event.spaces_left == 16 and not event.full

    async def listing():
        events = await api.events(q="hack night", when="all")
        sent = SEEN[-1]
        return events == [event_from_json(SAMPLE)] and dict(sent.url.params) == {"q": "hack night", "when": "all"}

    async def creates():
        event = await api.create_event("Demo day", datetime(2026, 5, 1, 13, 30), "Lab", 10)
        sent = SEEN[-1]
        return (event.id == 7 and event.starts_at == datetime(2026, 5, 1, 13, 30)
                and sent.headers["x-api-key"] == "club-secret" and json.loads(sent.content)["starts_at"] == "2026-05-01T13:30")

    async def no_key():
        error = await error_of(CampusClient("http://test", api_key="", transport=api.transport).create_event("x", datetime.now(), "y", 1))
        return error.status == 401 and error.message == "Missing or wrong API key"

    async def fields():
        error = await error_of(api.create_event("  ", datetime.now(), "Lab", 10))
        return error.status == 422 and error.fields == {"title": "Give the event a title"} and error.message == "Please check the form."

    async def conflict():
        error = await error_of(api.rsvp(2))
        return error.status == 409 and error.message == "Sorry, this event is full"

    async def not_found():
        error = await error_of(api.event(99))
        return error.status == 404 and error.message == "Event not found"

    async def no_body():
        error = await error_of(api.event(5))
        return error.status == 503 and error.message == STATUS_WORDS[503]

    async def not_json():
        error = await error_of(api.event(4))
        return error.message == "The server sent something that isn't JSON."

    async def unreachable():
        down, slow = await error_of(api.event(6)), await error_of(api.event(8))
        return down.status is None and "Can't reach" in down.message and slow.status is None and "didn't answer" in slow.message

    async def deletes():
        return await api.delete_event(3) is None

    async def retries():
        waits = []
        event = await retrying(lambda: api.event(9), first_wait=0.01, on_retry=lambda n, e, w: waits.append(w))
        before = len(SEEN)
        error = await error_of(retrying(lambda: api.event(99), first_wait=0.01))
        return event.id == 9 and waits == [0.01, 0.02] and error.status == 404 and len(SEEN) - before == 1

    await attempt("event_from_json(): string -> datetime; spaces_left", parse)
    await attempt("events(): GET with query parameters -> [Event]", listing)
    await attempt("create_event(): POST JSON with the API key -> Event", creates)
    await attempt("401: no API key -> the server's message", no_key)
    await attempt("422: field errors -> error.fields", fields)
    await attempt("409: the server's own message", conflict)
    await attempt("404: the server's own message", not_found)
    await attempt("503 with no body: our words", no_body)
    await attempt("200 but not JSON -> ApiError", not_json)
    await attempt("server down / too slow -> ApiError with status None", unreachable)
    await attempt("delete_event(): 204, no body to parse", deletes)
    await attempt("retrying(): 503 twice then OK; a 404 is not retried", retries)
    print(f"\n{sum(results)}/{len(results)} checks passed")


if __name__ == "__main__":
    asyncio.run(_test())
