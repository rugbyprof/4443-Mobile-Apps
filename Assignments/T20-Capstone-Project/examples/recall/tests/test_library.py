"""The library client against a pretend server: httpx.MockTransport, no network, no waiting (Module 18)."""

import httpx
import pytest

from recall.errors import LibraryError
from recall.library import MAX_CARDS, LibraryClient

DECKS = [{"id": "sql", "name": "SQL basics", "description": "Queries", "cards": 2}]
SQL = {"id": "sql", "name": "SQL basics", "description": "Queries",
       "cards": [{"front": "What does SELECT do?", "back": "Reads rows"},
                 {"front": "What does a JOIN do?", "back": "Combines rows"}]}


class Server:
    """Answers from a script, one answer per request, and remembers what was asked."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.asked: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.asked.append(request.url.path)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def ok(data) -> httpx.Response:
    return httpx.Response(200, json=data)


@pytest.fixture
def waits():
    return []


@pytest.fixture
def client_for(waits):
    async def fake_sleep(seconds):
        waits.append(seconds)

    def make(server):
        return LibraryClient("http://library.test/", transport=httpx.MockTransport(server), sleep=fake_sleep)
    return make


async def test_the_deck_list(client_for):
    server = Server(ok(DECKS))
    [deck] = await client_for(server).decks()
    assert (deck.id, deck.name, deck.cards) == ("sql", "SQL basics", 2)
    assert server.asked == ["/decks"]


async def test_one_deck_with_its_cards(client_for):
    info, cards = await client_for(Server(ok(SQL))).deck("sql")
    assert info.cards == 2
    assert cards[0] == ("What does SELECT do?", "Reads rows")


async def test_server_errors_are_retried_with_back_off(client_for, waits):
    server = Server(httpx.Response(503), httpx.ConnectError("refused"), ok(DECKS))
    assert len(await client_for(server).decks()) == 1
    assert waits == [0.5, 1.0]


async def test_after_three_failures_it_gives_up_with_a_sentence(client_for, waits):
    server = Server(*[httpx.ConnectError("refused")] * 3)
    with pytest.raises(LibraryError, match="Can't reach the library at http://library.test"):
        await client_for(server).decks()
    assert len(server.asked) == 3


async def test_a_missing_deck_is_not_retried(client_for, waits):
    server = Server(httpx.Response(404))
    with pytest.raises(LibraryError, match="doesn't have that deck"):
        await client_for(server).deck("nope")
    assert waits == []


async def test_a_slow_server(client_for):
    with pytest.raises(LibraryError, match="too long"):
        await client_for(Server(*[httpx.ReadTimeout("slow")] * 3)).decks()


@pytest.mark.parametrize("answer", [
    httpx.Response(200, text="<html>Welcome to nginx</html>"),     # not JSON at all
    ok({"decks": DECKS}),                                            # JSON, but not a list
    ok([{"id": "sql"}]),                                             # no name, no count
    ok([{"id": "sql", "name": "SQL", "cards": "many"}]),             # count isn't a number
], ids=["html", "not-a-list", "missing-fields", "bad-count"])
async def test_nonsense_becomes_a_library_error(client_for, answer):
    with pytest.raises(LibraryError, match="doesn't understand"):
        await client_for(Server(answer)).decks()


async def test_cards_without_a_back_are_refused(client_for):
    broken = {**SQL, "cards": [{"front": "Q"}]}
    with pytest.raises(LibraryError, match="doesn't understand"):
        await client_for(Server(ok(broken))).deck("sql")


async def test_a_huge_deck_is_refused(client_for):
    huge = {**SQL, "cards": [{"front": f"Q{i}", "back": "A"} for i in range(MAX_CARDS + 1)]}
    with pytest.raises(LibraryError, match="at most"):
        await client_for(Server(ok(huge))).deck("sql")


def test_no_address_means_no_library():
    with pytest.raises(LibraryError, match="Settings"):
        LibraryClient("")


# --- the real server and the real client: do they agree? -----------------------------------

def _library_server():
    """server/library_server.py, imported by its path (it isn't a package, and isn't in src/)."""
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parent.parent / "server" / "library_server.py"
    spec = importlib.util.spec_from_file_location("library_server", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def test_the_real_server_and_client_agree():
    """Every deck the server offers can be downloaded AND imported: a contract test across the network line."""
    server = _library_server()
    app = server.create_app(server.load_decks())
    client = LibraryClient("http://library.test", transport=httpx.ASGITransport(app=app))

    from recall.repository import MemoryRepository
    from recall.service import RecallService
    service = RecallService(MemoryRepository())
    offered = await client.decks()
    assert len(offered) >= 5
    for info in offered:
        full, cards = await client.deck(info.id)
        assert full.cards == info.cards == len(cards)
        service.add_library_deck(full, cards)            # the service's rules accept every card
    assert len(service.overview()) == len(offered)
