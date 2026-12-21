import asyncio
import httpx
from dataclasses import dataclass

@dataclass
class PollState:
    running: bool = False
    generation: int = 0
    last_success: list | None = None

async def fetch_inventory(client):
    # TODO: GET /devices, check status, return decoded JSON.
    raise NotImplementedError

# TODO: Build a Flet screen with Start/Stop, manual refresh, stale/error
# indicators, and a single polling task. Reject stale responses by generation.
# TODO: Cancel on disconnect and preserve the last successful inventory.
