"""
library.py - shared decks from the deck library server
======================================================
The library (server/library_server.py) offers ready-made decks:

    GET /decks          [{"id", "name", "description", "cards"}, ...]
    GET /decks/{id}     {"id", "name", "description", "cards": [{"front", "back"}, ...]}

LibraryClient is async (Modules 12 and 13): the screen stays alive while
it waits. It promises the rest of the app two things:

  * EVERY failure becomes a LibraryError with a sentence a user can read:
    can't connect, too slow, a server error, an answer that makes no sense.
    No httpx exception ever reaches a screen.
  * Answers are CHECKED before they're used. A server is someone else's
    code: a missing field or a 10,000-card deck must not crash the app.

Connection failures and 5xx answers are retried with back-off; a 404 is
not (asking again won't make it exist). `transport` and `sleep` can be
replaced, so tests run without a server and without waiting
(tests/test_library.py, as in Module 18).
"""

from __future__ import annotations

import asyncio
import logging

import httpx

from .errors import LibraryError
from .models import LibraryDeck

log = logging.getLogger(__name__)          # "recall.library"

MAX_CARDS = 1000


class LibraryClient:
    def __init__(self, base_url: str, *, transport: httpx.AsyncBaseTransport | None = None,
                 retries: int = 2, timeout: float = 8.0, sleep=asyncio.sleep):
        if not base_url:
            raise LibraryError("No library is set up. Add its address in Settings.")
        self.base_url = base_url.rstrip("/")
        self._transport = transport
        self._retries = retries
        self._timeout = timeout
        self._sleep = sleep

    async def decks(self) -> list[LibraryDeck]:
        data = await self._get("/decks")
        if not isinstance(data, list):
            raise self._nonsense("a list of decks")
        return [self._deck_info(d) for d in data]

    async def deck(self, deck_id: str) -> tuple[LibraryDeck, list[tuple[str, str]]]:
        data = await self._get(f"/decks/{deck_id}")
        if not isinstance(data, dict) or not isinstance(data.get("cards"), list):
            raise self._nonsense("a deck with cards")
        cards = data["cards"]
        if len(cards) > MAX_CARDS:
            raise LibraryError(f"That deck has {len(cards)} cards: Recall takes at most {MAX_CARDS}")
        pairs = []
        for c in cards:
            if not (isinstance(c, dict) and isinstance(c.get("front"), str) and isinstance(c.get("back"), str)):
                raise self._nonsense("cards with a front and a back")
            pairs.append((c["front"], c["back"]))
        info = self._deck_info({**data, "cards": len(pairs)})
        return info, pairs

    # --- the plumbing ----------------------------------------------------------------
    async def _get(self, path: str):
        url = self.base_url + path
        for attempt in range(self._retries + 1):
            try:
                async with httpx.AsyncClient(transport=self._transport, timeout=self._timeout) as client:
                    response = await client.get(url)
            except httpx.TimeoutException:
                problem = LibraryError("The library is taking too long to answer. Try again later.")
            except httpx.HTTPError:
                problem = LibraryError(f"Can't reach the library at {self.base_url}. Are you online?")
            else:
                if response.status_code == 404:
                    raise LibraryError("The library doesn't have that deck (any more)")
                if response.status_code >= 500:
                    problem = LibraryError(f"The library has a problem (error {response.status_code}). Try again later.")
                elif response.status_code != 200:
                    raise LibraryError(f"The library said no (error {response.status_code})")
                else:
                    try:
                        return response.json()
                    except ValueError:
                        raise self._nonsense("JSON") from None
            if attempt < self._retries:
                delay = 0.5 * 2 ** attempt                 # 0.5 s, 1 s, ... (Module 13)
                log.info("library: %s, trying again in %.1f s", problem.message, delay)
                await self._sleep(delay)
        raise problem

    @staticmethod
    def _deck_info(d) -> LibraryDeck:
        try:
            info = LibraryDeck(str(d["id"]), str(d["name"]).strip(), str(d.get("description", "")).strip(),
                               int(d["cards"]))
        except (KeyError, TypeError, ValueError):
            raise LibraryClient._nonsense("decks with an id, a name and a card count") from None
        if not info.id or not info.name:
            raise LibraryClient._nonsense("decks with an id and a name")
        return info

    @staticmethod
    def _nonsense(expected: str) -> LibraryError:
        return LibraryError(f"The library sent something Recall doesn't understand (expected {expected})")
