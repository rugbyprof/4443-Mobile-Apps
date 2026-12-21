"""
live_api.py - The server for Module 13
======================================
A small FastAPI server whose data CHANGES while you watch: how full the
library is, the next buses, the weather, free parking spaces, a stream
of things happening on campus, and the laundry machines in three halls.
Keep it running in its own terminal while you work:

    python server/live_api.py

Then open http://127.0.0.1:8000/docs to try each endpoint.

Each endpoint takes a little while to answer, like a real one does
(the weather is quick, the buses are slow). That's on purpose: this
module is about what an app does while it waits.

Options:
    --port 8000         another port, if 8000 is taken
    --host 0.0.0.0      let other devices (your phone) reach it
    --latency 0         answer at once (2 = twice as slow; default 1)
    --fail-rate 0.3     answer 30% of requests with "503 busy"

Two query parameters work on EVERY endpoint, so an app can cause
trouble without restarting the server:
    ?slow=3    wait 3 more seconds before answering
    ?fail=1    answer "503 busy"

The data lives in memory: restart the server and it starts again.

ENDPOINTS
  The dashboard (the examples)
    GET  /occupancy               how many people are in each building
    GET  /buses                   the next buses at the Library stop
    GET  /weather                 the weather now
    GET  /weather/history?minutes=60   one temperature per minute
    GET  /parking                 free spaces in each lot
    GET  /feed?per_second=2       a never-ending STREAM: one JSON object per line
  For Example 06
    GET  /ping                    counts the requests it has seen
    POST /orders                  places an order (slowly); GET /orders lists them
  Laundry (the exercise)
    GET  /laundry/halls                     the halls
    GET  /laundry/halls/{id}/machines       one hall's machines (Pine Hall is slow,
                                            and every third answer is VERY slow)
    POST /laundry/machines/{id}/start?minutes=30   start a free machine (409 if busy)
"""

import argparse
import asyncio
import json
import math
import random
import time
from datetime import datetime, timedelta

import uvicorn
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse

SETTINGS = {"latency": 1.0, "fail_rate": 0.0}
STARTED = datetime.now()

app = FastAPI(title="Campus Live API", description="The server for Module 13 of the Flet course.")


def now() -> datetime:
    return datetime.now().replace(microsecond=0)


def iso(dt: datetime) -> str:
    return dt.replace(microsecond=0).isoformat()


async def lag(seconds: float):
    """Every endpoint takes a while, like a real server far away."""
    if SETTINGS["latency"]:
        await asyncio.sleep(seconds * SETTINGS["latency"] * random.uniform(0.85, 1.15))


@app.middleware("http")
async def trouble(request: Request, call_next):
    """?slow=N and ?fail=1 on any endpoint, and --fail-rate for all of them."""
    if request.url.path.startswith(("/docs", "/openapi", "/health")):
        return await call_next(request)
    try:
        extra = min(float(request.query_params.get("slow", 0)), 60)
    except ValueError:
        extra = 0
    if extra > 0:
        await asyncio.sleep(extra)
    if request.query_params.get("fail") == "1" or random.random() < SETTINGS["fail_rate"]:
        return JSONResponse({"detail": "The server is busy. Try again soon."}, status_code=503)
    return await call_next(request)


@app.get("/")
def home():
    return {"message": "Campus Live API. Open /docs to try it."}


@app.get("/health")
def health():
    return {"ok": True, "up_since": iso(STARTED)}


# ===========================================================================
# Occupancy: a random walk towards a level that depends on the time of day
# ===========================================================================

PLACES = [
    {"id": 1, "name": "Library", "capacity": 400, "count": 180},
    {"id": 2, "name": "Gym", "capacity": 120, "count": 64},
    {"id": 3, "name": "Dining hall", "capacity": 300, "count": 95},
    {"id": 4, "name": "Student center", "capacity": 250, "count": 140},
]
_walked = {"at": time.time()}


def _busy_level(hour: float) -> float:
    """0..1: quiet at night, busy around midday and early evening."""
    return max(0.05, 0.45 + 0.3 * math.sin((hour - 9) / 24 * 2 * math.pi) + 0.15 * math.sin((hour - 12) / 6 * 2 * math.pi))


def _walk_places():
    t = time.time()
    steps = min(int(t - _walked["at"]), 120)
    if steps <= 0:
        return
    _walked["at"] = t
    hour = datetime.now().hour + datetime.now().minute / 60
    for place in PLACES:
        target = place["capacity"] * _busy_level(hour)
        for _ in range(steps):
            place["count"] += round((target - place["count"]) * 0.02 + random.gauss(0, place["capacity"] / 120))
        place["count"] = max(0, min(place["capacity"], place["count"]))


@app.get("/occupancy")
async def occupancy():
    await lag(0.6)
    _walk_places()
    return [{**p, "updated_at": iso(now())} for p in PLACES]


# ===========================================================================
# Buses: timetabled, with a small delay that's the same for each trip
# ===========================================================================

ROUTES = [
    {"route": "1", "destination": "Downtown", "every": 12, "offset": 3},
    {"route": "2", "destination": "North campus", "every": 8, "offset": 1},
    {"route": "5", "destination": "Hospital", "every": 20, "offset": 9},
    {"route": "7", "destination": "Airport", "every": 30, "offset": 17},
]


def _arrivals(at: datetime, per_route: int = 2) -> list:
    midnight = at.replace(hour=0, minute=0, second=0, microsecond=0)
    minutes = (at - midnight).total_seconds() / 60
    found = []
    for r in ROUTES:
        trip = math.floor((minutes - r["offset"]) / r["every"])
        while len([f for f in found if f["route"] == r["route"]]) < per_route:
            due = trip * r["every"] + r["offset"]
            delay = random.Random(f"{r['route']}-{at.date()}-{trip}").choice([0, 0, 0, 1, 1, 2, 3])
            arrives = midnight + timedelta(minutes=due + delay)
            if arrives > at:
                found.append({"route": r["route"], "destination": r["destination"], "stop": "Library stop",
                              "arrives_at": iso(arrives), "late_minutes": delay})
            trip += 1
    return sorted(found, key=lambda f: f["arrives_at"])


@app.get("/buses")
async def buses():
    await lag(1.0)
    return _arrivals(now())


# ===========================================================================
# Weather: a smooth function of time, so the history and "now" agree
# ===========================================================================

def _temp_c(t: float) -> float:
    hour = datetime.fromtimestamp(t).hour + datetime.fromtimestamp(t).minute / 60
    return (12 + 6 * math.sin((hour - 9) / 24 * 2 * math.pi)        # warmest mid-afternoon
            + 1.6 * math.sin(t / 700) + 0.7 * math.sin(t / 97)       # weather comes and goes
            + 0.35 * math.sin(t / 13) + 0.15 * math.sin(t / 4.1))    # a gusty sensor


@app.get("/weather")
async def weather():
    await lag(0.4)
    t = time.time()
    temp = _temp_c(t)
    humidity = round(max(25, min(95, 62 - (temp - 12) * 2.5 + 8 * math.sin(t / 900))))
    wind = round(max(0, 9 + 6 * math.sin(t / 333) + 2 * math.sin(t / 47)), 1)
    condition = ("Light rain" if humidity > 75 else "Cloudy" if humidity > 65
                 else "Partly cloudy" if humidity > 52 else "Sunny")
    return {"temp_c": round(temp, 1), "feels_like_c": round(temp - wind / 8, 1), "humidity": humidity,
            "wind_kph": wind, "condition": condition, "at": iso(now())}


@app.get("/weather/history")
async def weather_history(minutes: int = Query(60, ge=1, le=24 * 60)):
    await lag(0.5)
    end = now().replace(second=0)
    return [{"at": iso(end - timedelta(minutes=m)), "temp_c": round(_temp_c((end - timedelta(minutes=m)).timestamp()), 1)}
            for m in range(minutes - 1, -1, -1)]


# ===========================================================================
# Parking
# ===========================================================================

LOTS = [
    {"name": "Lot A", "total": 220, "free": 40},
    {"name": "Lot B", "total": 150, "free": 71},
    {"name": "Garage", "total": 480, "free": 133},
    {"name": "Visitors", "total": 40, "free": 6},
]


@app.get("/parking")
async def parking():
    await lag(0.8)
    for lot in LOTS:
        lot["free"] = max(0, min(lot["total"], lot["free"] + random.randint(-3, 3)))
    return LOTS


# ===========================================================================
# The feed: a stream that never ends (one JSON object per line)
# ===========================================================================

FEED = [
    ("door", "{n} people came into the Library"),
    ("door", "{n} people left the Gym"),
    ("bus", "Bus {r} left the Library stop"),
    ("bus", "Bus {r} is {n} min late"),
    ("library", "Study room {n} is free again"),
    ("library", "A book was returned: “{b}”"),
    ("printer", "The printer in the Science building is out of paper"),
    ("printer", "The printer in the Library is working again"),
    ("wifi", "Wi-Fi in the Student center: {n}0 devices"),
    ("gym", "Treadmill {n} is free"),
]
BOOKS = ["Fluent Python", "Clean Code", "The Pragmatic Programmer", "Dune", "SICP", "Think Python"]


@app.get("/feed")
async def feed(request: Request, per_second: float = Query(2, gt=0, le=200), count: int = Query(0, ge=0)):
    """One JSON object per line ("NDJSON"), as things happen. count=0: for ever."""
    async def lines():
        number = 0
        print(f"[feed] a client started listening ({per_second}/s)", flush=True)
        try:
            while count == 0 or number < count:
                await asyncio.sleep(min(random.expovariate(per_second), 5 / per_second))
                number += 1
                kind, template = random.choice(FEED)
                text = template.format(n=random.randint(2, 9), r=random.choice("1257"), b=random.choice(BOOKS))
                yield json.dumps({"n": number, "at": iso(now()), "kind": kind, "text": text}) + "\n"
        finally:
            print(f"[feed] the stream closed after {number} lines", flush=True)

    return StreamingResponse(lines(), media_type="application/x-ndjson")


# ===========================================================================
# For Example 06: a counter, and slow orders
# ===========================================================================

PINGS = {"count": 0}
ORDERS = []


@app.get("/ping")
async def ping():
    PINGS["count"] += 1
    await lag(1.0)
    return {"pong": PINGS["count"]}


@app.post("/orders", status_code=201)
async def place_order(item: str = "Coffee"):
    await lag(1.2)
    order = {"id": len(ORDERS) + 1, "item": item, "at": iso(now())}
    ORDERS.append(order)
    return order


@app.get("/orders")
async def list_orders():
    return ORDERS


@app.delete("/orders", status_code=204)
async def clear_orders():
    ORDERS.clear()


# ===========================================================================
# Laundry (the exercise)
# ===========================================================================

HALLS = [{"id": 1, "name": "Maple Hall"}, {"id": 2, "name": "Oak Hall"}, {"id": 3, "name": "Pine Hall"}]
HALL_LAG = {1: 0.3, 2: 0.5, 3: 1.2}
CYCLE = {"washer": 32, "dryer": 45}       # minutes


def _seed_machines():
    plan = {
        1: [("W1", 1), ("W2", None), ("W3", 18), ("D1", 4), ("D2", None), ("D3", "broken")],
        2: [("W1", 2), ("W2", 33), ("D1", None), ("D2", 9), ("D3", None)],
        3: [("W1", None), ("W2", 6), ("D1", 27), ("D2", "broken")],
    }
    machines, next_id = {}, 1
    for hall_id, items in plan.items():
        for label, state in items:
            m = {"id": next_id, "hall_id": hall_id, "label": label,
                 "kind": "washer" if label[0] == "W" else "dryer", "status": "free", "ends_at": None}
            if state == "broken":
                m["status"] = "broken"
            elif state is not None:
                m["status"], m["ends_at"] = "running", STARTED + timedelta(minutes=state, seconds=-20)
            machines[next_id] = m
            next_id += 1
    return machines


MACHINES = _seed_machines()
_laundry = {"at": time.time(), "pine_requests": 0}


def _advance_laundry():
    """Finished machines become free; now and then, someone starts a free one."""
    t = time.time()
    elapsed, _laundry["at"] = t - _laundry["at"], t
    for m in MACHINES.values():
        if m["status"] == "running" and m["ends_at"] <= now():
            m["status"], m["ends_at"] = "free", None
        elif m["status"] == "free" and random.random() < min(elapsed / 900, 0.5):
            m["status"], m["ends_at"] = "running", now() + timedelta(minutes=CYCLE[m["kind"]])


def machine_json(m: dict) -> dict:
    return {**m, "ends_at": iso(m["ends_at"]) if m["ends_at"] else None}


@app.get("/laundry/halls")
async def laundry_halls():
    await lag(0.2)
    return HALLS


@app.get("/laundry/halls/{hall_id}/machines")
async def laundry_machines(hall_id: int):
    if hall_id not in HALL_LAG:
        raise HTTPException(404, detail="No such hall")
    await lag(HALL_LAG[hall_id])
    if hall_id == 3:
        _laundry["pine_requests"] += 1
        if _laundry["pine_requests"] % 3 == 0:          # Pine Hall's Wi-Fi is terrible
            await asyncio.sleep(6)
    _advance_laundry()
    return [machine_json(m) for m in MACHINES.values() if m["hall_id"] == hall_id]


@app.post("/laundry/machines/{machine_id}/start")
async def start_machine(machine_id: int, minutes: int = Query(30, ge=1, le=90)):
    await lag(0.5)
    _advance_laundry()
    m = MACHINES.get(machine_id)
    if m is None:
        raise HTTPException(404, detail="No such machine")
    if m["status"] == "broken":
        raise HTTPException(409, detail=f"{m['label']} is out of order")
    if m["status"] == "running":
        raise HTTPException(409, detail=f"Someone else is using {m['label']}")
    m["status"], m["ends_at"] = "running", now() + timedelta(minutes=minutes)
    return machine_json(m)


# ===========================================================================


def main():
    parser = argparse.ArgumentParser(description="The Campus Live API for Module 13")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--latency", type=float, default=1.0, help="0 = answer at once, 2 = twice as slow")
    parser.add_argument("--fail-rate", type=float, default=0.0, help="0-1: share of requests answered with 503")
    args = parser.parse_args()
    SETTINGS["latency"], SETTINGS["fail_rate"] = args.latency, args.fail_rate
    print(f"Campus Live API on http://{args.host}:{args.port}  (try /docs)", flush=True)
    if args.latency != 1:
        print(f"  latency x{args.latency}", flush=True)
    if args.fail_rate:
        print(f"  failing {args.fail_rate:.0%} of requests", flush=True)
    # Don't wait for open streams when you press Ctrl+C: close them after 2 s.
    uvicorn.run(app, host=args.host, port=args.port, timeout_graceful_shutdown=2)


if __name__ == "__main__":
    main()
