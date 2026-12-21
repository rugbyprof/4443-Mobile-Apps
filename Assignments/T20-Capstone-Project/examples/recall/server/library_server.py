"""
library_server.py - the deck library Recall downloads shared decks from
=======================================================================
A small read-only REST API (Module 12). Each deck is a JSON file in
server/decks/: add a file, restart, and it's in the library.

    python server/library_server.py                  http://127.0.0.1:8000/docs
    python server/library_server.py --host 0.0.0.0   so a phone on the same Wi-Fi can reach it

Options:
    --port 8000         another port, if 8000 is taken
    --host 0.0.0.0      let other devices reach it (the Android emulator doesn't need it:
                        it reaches your computer at http://10.0.2.2:8000)
    --delay 1.5         wait 1.5 s before every answer (a slow network)
    --fail-rate 0.3     answer 30% of requests with "503 busy" (a flaky one)

ENDPOINTS
    GET /decks          [{"id", "name", "description", "cards": <count>}, ...]
    GET /decks/{id}     {"id", "name", "description", "cards": [{"front", "back"}, ...]}   404 if unknown

This server lives in server/, outside src/: it's not part of the app,
and `flet build` doesn't package it.
"""

import argparse
import asyncio
import json
import random
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

DECKS_FOLDER = Path(__file__).resolve().parent / "decks"


def load_decks(folder: Path = DECKS_FOLDER) -> dict:
    """{id: deck} from every decks/<id>.json, checked so a broken file is found at start, not by a phone."""
    decks = {}
    for path in sorted(folder.glob("*.json")):
        deck = json.loads(path.read_text(encoding="utf-8"))
        assert deck["id"] == path.stem, f"{path.name}: id must be {path.stem!r}"
        assert deck["name"] and deck["cards"], f"{path.name}: needs a name and cards"
        assert all(c["front"].strip() and c["back"].strip() for c in deck["cards"]), f"{path.name}: an empty card"
        decks[deck["id"]] = deck
    return decks


def create_app(decks: dict, delay: float = 0.0, fail_rate: float = 0.0) -> FastAPI:
    app = FastAPI(title="Recall deck library", description="Shared flashcard decks for Module 20")

    @app.middleware("http")
    async def misbehave(request: Request, call_next):
        if delay:
            await asyncio.sleep(delay)
        if fail_rate and random.random() < fail_rate:
            return JSONResponse({"detail": "Busy, try again"}, status_code=503)
        return await call_next(request)

    @app.get("/decks")
    def list_decks():
        return [{"id": d["id"], "name": d["name"], "description": d.get("description", ""), "cards": len(d["cards"])}
                for d in decks.values()]

    @app.get("/decks/{deck_id}")
    def get_deck(deck_id: str):
        if deck_id not in decks:
            raise HTTPException(404, "No such deck")
        return decks[deck_id]

    return app


def main():
    parser = argparse.ArgumentParser(description="The Recall deck library (Module 20)")
    parser.add_argument("--host", default="127.0.0.1", help="0.0.0.0 to allow other devices")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--delay", type=float, default=0.0, help="seconds to wait before every answer")
    parser.add_argument("--fail-rate", type=float, default=0.0, help="0-1: share of requests answered 503")
    args = parser.parse_args()
    decks = load_decks()
    print(f"{len(decks)} decks: {', '.join(decks)}")
    uvicorn.run(create_app(decks, args.delay, args.fail_rate), host=args.host, port=args.port)


if __name__ == "__main__":
    main()
