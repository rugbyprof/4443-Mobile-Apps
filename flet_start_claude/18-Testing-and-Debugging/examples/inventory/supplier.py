"""
supplier.py - DATA: what the supplier charges, over the network (new in Module 18)
==================================================================================
An async client for a supplier's price list (Module 12's httpx, Module
13's retries). It isn't used by the screens yet; it's here so
tests/test_07_async_network.py can show how to test network code
WITHOUT a network:

    SupplierClient(transport=httpx.MockTransport(handler), sleep=fake_sleep)

Both are dependency injection (Module 15):
    transport   where requests go. The real one is the internet; a
                MockTransport hands each request to a function you write.
    sleep       how it waits between tries. The real one is asyncio.sleep;
                a test hands in one that only writes the delay down, so
                three retries take no time at all.

    quote = await SupplierClient().quote("ELC-101")
    quote.price_cents, quote.in_stock          2450, 40
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

import httpx

from .errors import InventoryError

SUPPLIER_URL = "https://supplier.example"


class SupplierError(InventoryError):
    pass


@dataclass(frozen=True)
class Quote:
    sku: str
    price_cents: int
    in_stock: int


def backoff(attempt: int, base: float = 0.5) -> float:
    """Seconds to wait after failed try number `attempt`: 0.5, 1, 2, 4..."""
    return base * 2 ** (attempt - 1)


class SupplierClient:
    def __init__(self, base_url: str = SUPPLIER_URL, *, transport: httpx.AsyncBaseTransport | None = None,
                 sleep=asyncio.sleep, attempts: int = 3, timeout: float = 5.0):
        self._base_url = base_url
        self._transport = transport
        self._sleep = sleep
        self._attempts = attempts
        self._timeout = timeout

    async def quote(self, sku: str) -> Quote:
        """The supplier's price and stock for `sku`.

        A 404 means they don't sell it: SupplierError at once, no retry.
        A timeout, a dropped connection or a 5xx: try again, up to `attempts` times,
        waiting backoff(1), backoff(2)... in between; then SupplierError.
        """
        problem = ""
        async with httpx.AsyncClient(base_url=self._base_url, transport=self._transport,
                                     timeout=self._timeout) as client:
            for attempt in range(1, self._attempts + 1):
                try:
                    response = await client.get(f"/prices/{sku}")
                except httpx.TimeoutException:
                    problem = "it took too long"
                except httpx.TransportError:
                    problem = "couldn't connect"
                else:
                    if response.status_code == 404:
                        raise SupplierError(f"The supplier doesn't sell {sku}")
                    if response.status_code < 500:
                        return _read_quote(sku, response)
                    problem = f"error {response.status_code}"
                if attempt < self._attempts:
                    await self._sleep(backoff(attempt))
        raise SupplierError(f"The supplier isn't answering ({problem}). Try again later")


def _read_quote(sku: str, response: httpx.Response) -> Quote:
    """{"price": "24.50", "stock": 40} -> Quote. Anything else is SupplierError."""
    try:
        response.raise_for_status()
        data = response.json()
        price = Decimal(str(data["price"]))
        stock = int(data["stock"])
    except (httpx.HTTPStatusError, ValueError, KeyError, TypeError, InvalidOperation) as e:
        raise SupplierError(f"The supplier sent an answer we can't read ({type(e).__name__})") from e
    # is_finite first: Decimal("NaN") and Decimal("Infinity") are real Decimals, and
    # comparing NaN (or quantizing Infinity) raises InvalidOperation. test_07 found that.
    if not price.is_finite() or price < 0 or stock < 0 or price != price.quantize(Decimal("0.01")):
        raise SupplierError("The supplier sent an answer we can't read (bad numbers)")
    return Quote(sku, int(price * 100), stock)
