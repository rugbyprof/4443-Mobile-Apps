"""
campus_api.py - The server for Module 12
========================================
A small REST API, written with FastAPI, for the module's apps to talk
to. Keep it running in its own terminal while you work:

    python server/campus_api.py

Then open http://127.0.0.1:8000/docs in a browser: FastAPI draws a page
listing every endpoint, and you can try each one from there.

Options:
    --port 8000         another port, if 8000 is taken
    --host 0.0.0.0      let OTHER devices (your phone) reach it; see the README
    --delay 1.5         wait 1.5 s before every answer (a slow network)
    --fail-rate 0.3     answer 30% of requests with "503 busy" (a flaky one)

The data lives in memory: restart the server and it's back to the
sample data. That's on purpose; storing data is Module 14.

ENDPOINTS
  Club events (the examples)
    GET    /events?q=&when=upcoming|past|all   list, soonest first
    GET    /events/{id}                        one event
    POST   /events                  🔑         create      -> 201
    PATCH  /events/{id}             🔑         change some fields
    DELETE /events/{id}             🔑         delete      -> 204
    POST   /events/{id}/rsvp                   one more going   (409 if full)
    DELETE /events/{id}/rsvp                   one fewer going
  Study rooms (the exercise)
    GET    /rooms                              the rooms
    GET    /rooms/{id}/bookings?day=YYYY-MM-DD  one room's bookings that day
    POST   /bookings                           book        -> 201 (409 if it overlaps)
    DELETE /bookings/{id}                      cancel      -> 204
  For Example 04
    GET    /demo/slow?seconds=5                answers after a wait
    GET    /demo/status/{code}                 answers with that status code
    GET    /demo/not-json                      a web page where JSON was expected
    GET    /demo/flaky                         503, 503, then 200 (and again)
  🔑 = needs the header  X-API-Key: club-secret   (or you get 401)

Errors come back as JSON:  {"detail": "Event not found"}, or for a
validation problem (422) a list:
    {"detail": [{"loc": ["body", "title"], "msg": "Give the event a title"}]}
"""

import argparse
import asyncio
import random
from datetime import date, datetime, time, timedelta

import uvicorn
from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

API_KEY = "club-secret"
OPEN_HOUR, CLOSE_HOUR = 8, 20   # rooms can be booked 08:00-20:00
MAX_HOURS = 3

app = FastAPI(title="Campus API", description="The server for Module 12 of the Flet course.")
settings = {"delay": 0.0, "fail_rate": 0.0}


# ===========================================================================
# Sample data (dates relative to today, so it always looks current)
# ===========================================================================


def _seed():
    today = date.today()
    at = lambda days, hour, minute=0: datetime.combine(today + timedelta(days=days), time(hour, minute))
    events = [
        dict(title="Intro to Flet workshop", starts_at=at(1, 18), location="Bolin 209", capacity=30, going=12),
        dict(title="Pizza and Pull Requests", starts_at=at(2, 17, 30), location="Student Center", capacity=40, going=40),
        dict(title="Resume review", starts_at=at(3, 14), location="Career Services", capacity=8, going=5),
        dict(title="Hack night", starts_at=at(5, 19), location="Bolin 116", capacity=25, going=9),
        dict(title="Guest talk: APIs in the wild", starts_at=at(8, 16), location="Auditorium", capacity=120, going=47),
        dict(title="Board game night", starts_at=at(10, 19, 30), location="Library 2nd floor", capacity=20, going=3),
        dict(title="Mock interviews", starts_at=at(12, 10), location="Career Services", capacity=6, going=6),
        dict(title="Welcome back social", starts_at=at(-6, 17), location="Student Center", capacity=80, going=64),
        dict(title="Git basics", starts_at=at(-2, 18), location="Bolin 209", capacity=30, going=22),
    ]
    rooms = [
        dict(id=1, name="Quiet room A", seats=4),
        dict(id=2, name="Quiet room B", seats=4),
        dict(id=3, name="Group room", seats=10),
        dict(id=4, name="Media room", seats=6),
    ]
    day = today.isoformat()
    tomorrow = (today + timedelta(days=1)).isoformat()
    bookings = [
        dict(room_id=1, day=day, start="09:00", end="11:00", who="Ada"),
        dict(room_id=1, day=day, start="14:00", end="15:00", who="Ben"),
        dict(room_id=3, day=day, start="10:00", end="13:00", who="Robotics club"),
        dict(room_id=3, day=day, start="16:00", end="18:00", who="Chloé"),
        dict(room_id=2, day=tomorrow, start="08:00", end="10:00", who="Dev"),
    ]
    return (
        {i: {"id": i, **e} for i, e in enumerate(events, start=1)},
        {r["id"]: r for r in rooms},
        {i: {"id": i, **b} for i, b in enumerate(bookings, start=1)},
    )


EVENTS, ROOMS, BOOKINGS = _seed()


# ===========================================================================
# Slow and flaky on request (--delay, --fail-rate)
# ===========================================================================


@app.middleware("http")
async def network_conditions(request: Request, call_next):
    path = request.url.path
    if not path.startswith(("/docs", "/openapi", "/health", "/demo")):
        if settings["delay"]:
            await asyncio.sleep(settings["delay"])
        if random.random() < settings["fail_rate"]:
            return JSONResponse({"detail": "Server busy (simulated). Try again."}, status_code=503)
    return await call_next(request)


def invalid(field: str, message: str):
    """A 422 in the same shape FastAPI uses for its own validation errors."""
    return HTTPException(422, detail=[{"loc": ["body", field], "msg": message, "type": "value_error"}])


def need_key(key: str | None):
    if key != API_KEY:
        raise HTTPException(401, detail="Missing or wrong API key")


@app.get("/")
async def root():
    return {"name": "Campus API", "docs": "/docs"}


@app.get("/health")
async def health():
    return {"status": "ok"}


# ===========================================================================
# Events
# ===========================================================================


class EventIn(BaseModel):
    title: str
    starts_at: datetime
    location: str
    capacity: int


class EventChanges(BaseModel):
    title: str | None = None
    starts_at: datetime | None = None
    location: str | None = None
    capacity: int | None = None


def _check_event(fields: dict, event: dict | None = None):
    """Our own rules, on top of the types pydantic already checked.
    Collects EVERY problem, so the app can show them all at once."""
    problems = {}
    if "title" in fields:
        fields["title"] = fields["title"].strip()
        if not fields["title"]:
            problems["title"] = "Give the event a title"
        elif len(fields["title"]) > 60:
            problems["title"] = "60 characters at most"
    if "location" in fields:
        fields["location"] = fields["location"].strip()
        if not fields["location"]:
            problems["location"] = "Where is it?"
    if "starts_at" in fields:
        fields["starts_at"] = fields["starts_at"].replace(tzinfo=None, second=0, microsecond=0)
        if fields["starts_at"] < datetime.now():
            problems["starts_at"] = "That's in the past"
    if "capacity" in fields:
        if not 1 <= fields["capacity"] <= 500:
            problems["capacity"] = "Between 1 and 500"
        elif event and fields["capacity"] < event["going"]:
            problems["capacity"] = f"{event['going']} people are already going"
    if problems:
        raise HTTPException(422, detail=[{"loc": ["body", f], "msg": m, "type": "value_error"} for f, m in problems.items()])


def _event(event_id: int) -> dict:
    if event_id not in EVENTS:
        raise HTTPException(404, detail="Event not found")
    return EVENTS[event_id]


@app.get("/events")
async def list_events(q: str = "", when: str = "upcoming"):
    if when not in ("upcoming", "past", "all"):
        raise HTTPException(422, detail=[{"loc": ["query", "when"], "msg": "upcoming, past or all", "type": "value_error"}])
    now = datetime.now()
    found = [
        e
        for e in EVENTS.values()
        if q.casefold() in f"{e['title']} {e['location']}".casefold()
        and (when == "all" or (e["starts_at"] >= now) == (when == "upcoming"))
    ]
    return sorted(found, key=lambda e: e["starts_at"], reverse=when == "past")


@app.get("/events/{event_id}")
async def get_event(event_id: int):
    return _event(event_id)


@app.post("/events", status_code=201)
async def create_event(body: EventIn, x_api_key: str | None = Header(default=None)):
    need_key(x_api_key)
    fields = body.model_dump()
    _check_event(fields)
    new_id = max(EVENTS, default=0) + 1
    EVENTS[new_id] = {"id": new_id, **fields, "going": 0}
    return EVENTS[new_id]


@app.patch("/events/{event_id}")
async def update_event(event_id: int, body: EventChanges, x_api_key: str | None = Header(default=None)):
    need_key(x_api_key)
    event = _event(event_id)
    changes = body.model_dump(exclude_none=True)
    _check_event(changes, event)
    event.update(changes)
    return event


@app.delete("/events/{event_id}", status_code=204)
async def delete_event(event_id: int, x_api_key: str | None = Header(default=None)):
    need_key(x_api_key)
    _event(event_id)
    del EVENTS[event_id]
    return Response(status_code=204)


@app.post("/events/{event_id}/rsvp")
async def rsvp(event_id: int):
    event = _event(event_id)
    if event["going"] >= event["capacity"]:
        raise HTTPException(409, detail="Sorry, this event is full")
    event["going"] += 1
    return event


@app.delete("/events/{event_id}/rsvp")
async def cancel_rsvp(event_id: int):
    event = _event(event_id)
    event["going"] = max(0, event["going"] - 1)
    return event


# ===========================================================================
# Study rooms and bookings
# ===========================================================================


class BookingIn(BaseModel):
    room_id: int
    day: date
    start: time
    end: time
    who: str


def _hhmm(t: time) -> str:
    return t.strftime("%H:%M")


@app.get("/rooms")
async def list_rooms():
    return list(ROOMS.values())


@app.get("/rooms/{room_id}/bookings")
async def room_bookings(room_id: int, day: date):
    if room_id not in ROOMS:
        raise HTTPException(404, detail="Room not found")
    found = [b for b in BOOKINGS.values() if b["room_id"] == room_id and b["day"] == day.isoformat()]
    return sorted(found, key=lambda b: b["start"])


@app.post("/bookings", status_code=201)
async def create_booking(body: BookingIn):
    if body.room_id not in ROOMS:
        raise invalid("room_id", "No such room")
    who = body.who.strip()
    if not who:
        raise invalid("who", "Who is booking?")
    if len(who) > 30:
        raise invalid("who", "30 characters at most")
    if body.day < date.today():
        raise invalid("day", "That day has passed")
    for field, t in (("start", body.start), ("end", body.end)):
        if t.minute or t.second:
            raise invalid(field, "Whole hours only")
        if not OPEN_HOUR <= t.hour <= CLOSE_HOUR:
            raise invalid(field, f"Rooms are open {OPEN_HOUR:02}:00-{CLOSE_HOUR:02}:00")
    hours = body.end.hour - body.start.hour
    if hours <= 0:
        raise invalid("end", "Must be after the start")
    if hours > MAX_HOURS:
        raise invalid("end", f"{MAX_HOURS} hours at most")
    start, end = _hhmm(body.start), _hhmm(body.end)
    for b in BOOKINGS.values():
        if b["room_id"] == body.room_id and b["day"] == body.day.isoformat() and start < b["end"] and b["start"] < end:
            raise HTTPException(409, detail=f"Overlaps {b['who']}'s booking, {b['start']}-{b['end']}")
    new_id = max(BOOKINGS, default=0) + 1
    BOOKINGS[new_id] = {"id": new_id, "room_id": body.room_id, "day": body.day.isoformat(), "start": start, "end": end, "who": who}
    return BOOKINGS[new_id]


@app.delete("/bookings/{booking_id}", status_code=204)
async def delete_booking(booking_id: int):
    if booking_id not in BOOKINGS:
        raise HTTPException(404, detail="Booking not found")
    del BOOKINGS[booking_id]
    return Response(status_code=204)


# ===========================================================================
# For Example 04: things going wrong, on purpose
# ===========================================================================

REASONS = {400: "Bad request", 401: "Missing or wrong API key", 403: "Not allowed", 404: "Not found",
           409: "Conflict", 422: "Invalid data", 429: "Too many requests, slow down",
           500: "Something broke on the server", 503: "Server busy, try again"}


@app.get("/demo/slow")
async def slow(seconds: float = 5):
    await asyncio.sleep(min(seconds, 30))
    return {"waited": seconds}


@app.get("/demo/status/{code}")
async def status(code: int):
    if not 200 <= code <= 599:
        raise HTTPException(422, detail="Use a code from 200 to 599")
    if code == 204:
        return Response(status_code=204)
    if code < 400:
        return JSONResponse({"ok": True}, status_code=code)
    return JSONResponse({"detail": REASONS.get(code, "Something went wrong")}, status_code=code)


FLAKY = {"calls": 0}


@app.get("/demo/flaky")
async def flaky():
    FLAKY["calls"] += 1
    if FLAKY["calls"] % 3:
        return JSONResponse({"detail": "Server busy, try again"}, status_code=503)
    return {"ok": True, "attempt": 3}


@app.get("/demo/not-json")
async def not_json():
    return HTMLResponse("<html><body><h1>Welcome to the campus Wi-Fi!</h1>Please log in.</body></html>")


# ===========================================================================


def main():
    parser = argparse.ArgumentParser(description="The Campus API for Module 12")
    parser.add_argument("--host", default="127.0.0.1", help="0.0.0.0 to allow other devices")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--delay", type=float, default=0.0, help="seconds to wait before every answer")
    parser.add_argument("--fail-rate", type=float, default=0.0, help="0-1: share of requests answered 503")
    args = parser.parse_args()
    settings.update(delay=args.delay, fail_rate=args.fail_rate)
    print(f"Campus API on http://{args.host}:{args.port}   (docs: http://127.0.0.1:{args.port}/docs)", flush=True)
    if args.delay or args.fail_rate:
        print(f"Simulating a bad network: delay {args.delay}s, fail rate {args.fail_rate:.0%}", flush=True)
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
