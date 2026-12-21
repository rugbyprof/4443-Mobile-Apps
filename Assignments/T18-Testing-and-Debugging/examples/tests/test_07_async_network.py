"""
Example 07 - Testing Async and Network Code
===========================================
inventory/supplier.py asks a supplier's server for prices. A test can't
use the real internet: it's slow, it changes, and it isn't always there.
And the retries wait 0.5 s, then 1 s; tests shouldn't.

So the test hands the client two fakes (dependency injection, Module 15):

    transport=httpx.MockTransport(server)   every request goes to OUR function
    sleep=fake_sleep                        writes the delay down, returns at once

`FakeServer` below answers from a script, one answer per request, and
keeps every request it saw, so a test can check what was ASKED as well
as what came back.

The last table found a bug while this module was being written: the
supplier "sending" {"price": "NaN"} crashed quote() with
decimal.InvalidOperation instead of a SupplierError, because NaN is a
perfectly good Decimal until you compare it. Nobody would have typed
that in by hand; a table of nasty answers tried it in a millisecond.

Test functions are `async def`; pytest-asyncio runs them (asyncio_mode =
auto in pytest.ini).
"""

import httpx
import pytest

from inventory.supplier import Quote, SupplierClient, SupplierError, backoff


class FakeServer:
    """Answers requests from a script. An answer is an httpx.Response, or an exception to raise."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    @property
    def paths(self) -> list[str]:
        return [r.url.path for r in self.requests]


def ok(price="24.50", stock=40) -> httpx.Response:
    return httpx.Response(200, json={"price": price, "stock": stock})


def status(code: int) -> httpx.Response:
    return httpx.Response(code, text="nope")


@pytest.fixture
def waits():
    return []


@pytest.fixture
def client_for(waits):
    """client_for(server) -> a SupplierClient that talks to `server` and never really sleeps."""
    async def fake_sleep(seconds):
        waits.append(seconds)

    def make(server: FakeServer, **options) -> SupplierClient:
        return SupplierClient(transport=httpx.MockTransport(server), sleep=fake_sleep, **options)

    return make


# --- The happy path --------------------------------------------------------------------

async def test_a_quote_comes_back_in_cents(client_for, waits):
    server = FakeServer(ok("24.50", 40))

    quote = await client_for(server).quote("ELC-101")

    assert quote == Quote("ELC-101", 2450, 40)
    assert server.paths == ["/prices/ELC-101"]          # it asked for the right thing
    assert waits == []                                  # and didn't wait


async def test_a_price_sent_as_a_number_works_too(client_for):
    quote = await client_for(FakeServer(ok(5.75, 3))).quote("ELC-103")
    assert quote.price_cents == 575


# --- Retries ---------------------------------------------------------------------------

def test_backoff_doubles():
    assert [backoff(n) for n in (1, 2, 3, 4)] == [0.5, 1.0, 2.0, 4.0]


async def test_two_server_errors_then_success(client_for, waits):
    server = FakeServer(status(503), status(503), ok())

    quote = await client_for(server).quote("ELC-101")

    assert quote.price_cents == 2450
    assert len(server.requests) == 3
    assert waits == [0.5, 1.0]                          # backed off twice, "instantly"


async def test_it_gives_up_after_three_tries(client_for, waits):
    server = FakeServer(status(500), status(500), status(500))

    with pytest.raises(SupplierError, match=r"isn't answering \(error 500\)"):
        await client_for(server).quote("ELC-101")

    assert len(server.requests) == 3
    assert waits == [0.5, 1.0]                          # no pointless wait after the last try


async def test_a_404_is_not_retried(client_for, waits):
    server = FakeServer(status(404))

    with pytest.raises(SupplierError, match="doesn't sell ELC-999"):
        await client_for(server).quote("ELC-999")

    assert len(server.requests) == 1
    assert waits == []


@pytest.mark.parametrize("failure, words", [
    (httpx.ConnectTimeout("slow"), "it took too long"),
    (httpx.ReadTimeout("slow"), "it took too long"),
    (httpx.ConnectError("no route"), "couldn't connect"),
], ids=["connect-timeout", "read-timeout", "connect-error"])
async def test_network_failures_are_retried_then_explained(client_for, failure, words):
    server = FakeServer(failure, failure, failure)

    with pytest.raises(SupplierError, match=words):
        await client_for(server).quote("ELC-101")

    assert len(server.requests) == 3


async def test_one_dropped_connection_is_survived(client_for):
    server = FakeServer(httpx.ConnectError("blip"), ok())
    assert (await client_for(server).quote("ELC-101")).in_stock == 40


async def test_attempts_is_a_setting(client_for, waits):
    server = FakeServer(*[status(502)] * 5)

    with pytest.raises(SupplierError):
        await client_for(server, attempts=5).quote("ELC-101")

    assert waits == [0.5, 1.0, 2.0, 4.0]


# --- Answers we can't read -------------------------------------------------------------

@pytest.mark.parametrize("response", [
    httpx.Response(200, text="<html>Maintenance</html>"),          # not JSON
    httpx.Response(200, json={"price": "24.50"}),                  # no stock
    httpx.Response(200, json={"cost": 1, "stock": 1}),             # wrong name
    httpx.Response(200, json=["24.50", 40]),                       # a list, not an object
    httpx.Response(200, json={"price": "free", "stock": 1}),
    httpx.Response(200, json={"price": "-1.00", "stock": 1}),
    httpx.Response(200, json={"price": "24.505", "stock": 1}),     # part of a cent
    httpx.Response(200, json={"price": "24.50", "stock": -2}),
    httpx.Response(200, json={"price": "NaN", "stock": 1}),
    httpx.Response(200, json={"price": "Infinity", "stock": 1}),
    httpx.Response(403, text="Forbidden"),                         # a 4xx that isn't 404
], ids=["html", "no-stock", "wrong-key", "list", "words", "negative", "fraction-of-cent",
        "negative-stock", "nan", "infinity", "forbidden"])
async def test_a_bad_answer_is_a_supplier_error_not_a_crash(client_for, response):
    with pytest.raises(SupplierError, match="can't read"):
        await client_for(FakeServer(response)).quote("ELC-101")
