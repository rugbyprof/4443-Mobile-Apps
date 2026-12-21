"""
models.py - what your app is about (STARTER: replace Note with your own records)
===============================================================================
Plain frozen dataclasses: no flet, no sqlite3, no httpx. Every other
layer may import this one; it imports none of them.

The starter's one record is a Note. Rename it, add fields, add more
records (Recall has Deck, Card, Review and Settings). Keep the rules out
of here: they go in service.py.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Note:
    title: str
    body: str = ""
    created: datetime | None = None   # set by the service
    id: int | None = None             # set by the repository when first saved
