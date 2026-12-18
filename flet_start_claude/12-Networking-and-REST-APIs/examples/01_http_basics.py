"""
Example 01 - HTTP in the Terminal
=================================
Before any screens: what actually goes back and forth. This is a plain
Python script (no Flet) that talks to the Campus API with httpx, and
prints each request and response.

    1. Start the server, in its own terminal:   python server/campus_api.py
    2. Run this, in another:                     python examples/01_http_basics.py

A REQUEST is: a METHOD (what to do) + a URL (to what) + headers + maybe
a body.  A RESPONSE is: a STATUS code (how it went) + headers + a body.

    GET    /events          read the list
    GET    /events/3        read one
    POST   /events          create one (the new event is in the body)
    PATCH  /events/3        change some of its fields
    DELETE /events/3        delete it

httpx here is SYNCHRONOUS: httpx.get() waits, and the script waits with
it. That's fine in a script. In a Flet app it would freeze the screen
(Example 02), so the apps use httpx.AsyncClient instead.

Watch the server's terminal while this runs: it logs every request.
"""

import os
import sys
from datetime import datetime, timedelta

import httpx

BASE = os.environ.get("CAMPUS_API", "http://127.0.0.1:8000")
KEY = {"X-API-Key": "club-secret"}


def show(response: httpx.Response, body=True):
    """Print one request and its response."""
    request = response.request
    print(f"\n→ {request.method} {request.url}")
    if request.content:
        print(f"  body: {request.content.decode()}")
    print(f"← {response.status_code} {response.reason_phrase}   ({response.headers.get('content-type', 'no body')})")
    if body and response.content:
        text = response.text
        print("  " + (text if len(text) < 300 else text[:300] + " …"))


def step(title):
    print("\n" + "=" * 70 + f"\n{title}\n" + "=" * 70)


# --- 0. Is the server there? ---------------------------------------------------
try:
    httpx.get(f"{BASE}/health", timeout=3)
except httpx.ConnectError:
    print(f"Can't reach {BASE}.\nStart the server first, in another terminal:\n    python server/campus_api.py")
    sys.exit(1)

# --- 1. GET: read --------------------------------------------------------------
step("1. GET a list. The body is JSON: text that Python turns into lists and dicts")
response = httpx.get(f"{BASE}/events")
show(response)
events = response.json()  # JSON text -> a Python list of dicts
print(f"\n  response.json() gave a {type(events).__name__} of {len(events)} {type(events[0]).__name__}s")
print(f"  events[0]['title'] = {events[0]['title']!r}")
print(f"  events[0]['starts_at'] = {events[0]['starts_at']!r}  <- a STRING: JSON has no dates")

# --- 2. Query parameters --------------------------------------------------------
step("2. Query parameters: options for a GET, after the ? in the URL")
response = httpx.get(f"{BASE}/events", params={"q": "career services", "when": "all"})
show(response)
print("\n  params= built the ?q=...&when=... part, and encoded the space for you.")

# --- 3. Status codes --------------------------------------------------------------
step("3. A status code says how it went. 2xx: fine. 4xx: your fault. 5xx: the server's")
show(httpx.get(f"{BASE}/events/999"))
print("\n  404, and the body says why. httpx does NOT raise an error for a 404 by itself:")
response = httpx.get(f"{BASE}/events/999")
print(f"  response.is_error = {response.is_error}, response.is_success = {response.is_success}")
try:
    response.raise_for_status()  # ...unless you ask it to
except httpx.HTTPStatusError as error:
    print(f"  raise_for_status() raised {type(error).__name__}")

# --- 4. POST: create, with a header and a JSON body --------------------------------
step("4. POST creates. The new thing goes in a JSON body; writing needs an API key")
new = {"title": "Demo day", "starts_at": (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%dT%H:00"), "location": "Lab", "capacity": 15}
show(httpx.post(f"{BASE}/events", json=new))
print("\n  401 Unauthorized: no X-API-Key header. Again, with it:")
response = httpx.post(f"{BASE}/events", json=new, headers=KEY)
show(response)
created = response.json()
print(f"\n  201 Created. The server chose the id: {created['id']}")

# --- 5. Validation errors ---------------------------------------------------------------
step("5. 422: the server checked the data and said what's wrong, field by field")
show(httpx.post(f"{BASE}/events", json={**new, "starts_at": "next week", "capacity": "lots"}, headers=KEY))
print("\n  'detail' is a list: one entry per problem, and 'loc' says which field.")
show(httpx.post(f"{BASE}/events", json={**new, "title": "   "}, headers=KEY))
print("\n  Types first (FastAPI checks those itself), then the server's own rules.")

# --- 6. PATCH and DELETE ------------------------------------------------------------------
step("6. PATCH changes only the fields you send; DELETE removes")
show(httpx.patch(f"{BASE}/events/{created['id']}", json={"capacity": 20}, headers=KEY))
show(httpx.delete(f"{BASE}/events/{created['id']}", headers=KEY))
print("\n  204 No Content: done, and nothing to say. Now it's gone:")
show(httpx.get(f"{BASE}/events/{created['id']}"))

# --- 7. When there's no answer at all ---------------------------------------------------------
step("7. No server, or a slow one: no status code at all, but an EXCEPTION")
for label, call in [
    ("nobody listening on port 1", lambda: httpx.get("http://127.0.0.1:1/events")),
    ("a 3 s answer, but we only wait 1 s", lambda: httpx.get(f"{BASE}/demo/slow", params={"seconds": 3}, timeout=1)),
]:
    try:
        call()
    except httpx.HTTPError as error:
        print(f"\n  {label}:\n    {type(error).__name__}  (a kind of {type(error).__mro__[1].__name__})")

print(f"\nDone. Now open {BASE}/docs and try a few of these from the browser.")
