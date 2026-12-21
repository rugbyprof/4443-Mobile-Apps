"""
Example 03 - Swap the Storage, Keep Everything Else
===================================================
A terminal script. The SAME service and the SAME scenario run on
three different repositories:

    MemoryRepository              a dict - fast, gone when the program ends
    SqliteRepository              a real database file (a temporary one here)
    LoggingRepository(Memory...)  a WRAPPER: prints each call, then passes it on

The service never knows which one it has. It only knows the
ItemRepository contract (repository.py): get, all, add, update,
record, delete, movements. Anything with those methods will do.

Then the contract itself is checked: the same small tests run against
every repository, including a SloppyRepository with two planted bugs. When you write a new one (Postgres, a web API, a
JSON file), these tests tell you whether it keeps the promises.

Run it from the module folder:
    python examples/03_swap_storage.py
"""

import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from inventory.errors import DuplicateSku, InventoryError
from inventory.forms import money
from inventory.models import ADJUST, CREATE, Item, Movement
from inventory.repository import ItemRepository, MemoryRepository
from inventory.service import InventoryService
from inventory.sqlite_repository import SqliteRepository


# ---------------------------------------------------------------------------
# A third repository: the Decorator pattern
# ---------------------------------------------------------------------------
class LoggingRepository:
    """Wraps any repository. Prints each call, then hands it to the real one.

    It never inherits from anything. It just has the right methods,
    so it IS an ItemRepository as far as the service is concerned.
    """

    def __init__(self, inner: ItemRepository, show=print):
        self._inner = inner
        self._show = show
        self.calls = 0

    def _call(self, name, *args):
        self.calls += 1
        shown = ", ".join(_short(a) for a in args)
        self._show(f"    repo.{name}({shown})")
        return getattr(self._inner, name)(*args)

    def get(self, sku):                 return self._call("get", sku)
    def all(self):                      return self._call("all")
    def add(self, item, movement=None): return self._call("add", item, movement)
    def update(self, item):             return self._call("update", item)
    def record(self, item, movement):   return self._call("record", item, movement)
    def delete(self, sku):              return self._call("delete", sku)
    def movements(self, sku):           return self._call("movements", sku)


def _short(value) -> str:
    if isinstance(value, Item):
        return f"<{value.sku} qty {value.quantity}>"
    if isinstance(value, Movement):
        return f"<{value.kind} {value.change:+d}>"
    return repr(value)


class SloppyRepository(MemoryRepository):
    """Looks fine, mostly works... and breaks two promises. The checks catch it."""

    def add(self, item, movement=None):
        self._items[item.sku] = item              # BUG: silently overwrites a used SKU
        if movement:
            self._log(movement)

    def movements(self, sku):
        return [m for m in self._movements if m.sku == sku]   # BUG: oldest first


# ---------------------------------------------------------------------------
# One scenario, written once
# ---------------------------------------------------------------------------
def ticking_clock():
    """A fake clock that moves on one minute per call: same output every run."""
    now = [datetime(2026, 12, 17, 9, 0)]

    def clock():
        now[0] += timedelta(minutes=1)
        return now[0]

    return clock


def scenario(repo) -> tuple:
    """Run a short morning on any repository and return what came out."""
    service = InventoryService(repo, clock=ticking_clock())
    service.create(Item("ELC-101", "Arduino Uno", "Electronics", 8, 4, 2450))
    service.create(Item("SAF-302", "Ear defenders", "Safety", 4, 4, 1250))
    service.create(Item("PRT-201", "PLA filament", "3D printing", 0, 3, 2199))
    service.receive("PRT-201", 5, "Order #1043")
    service.issue("ELC-101", 2, "Robotics club")
    try:
        service.issue("ELC-101", 99)
    except InventoryError:
        pass                                    # refused the same way everywhere
    service.adjust("SAF-302", 3, "One pair cracked")
    s = service.summary()
    history = [(m.kind, m.change, m.note) for m in service.history("ELC-101")]
    return (s.items, s.units, money(s.value_cents), s.low, history)


# ---------------------------------------------------------------------------
# The contract, as tests
# ---------------------------------------------------------------------------
def contract_checks(make_repo) -> list[tuple[str, bool]]:
    """Promises every ItemRepository must keep. make_repo() gives a fresh, empty one."""
    at = datetime(2026, 12, 17, 9, 0)
    arduino = Item("ELC-101", "Arduino Uno", "Electronics", 8, 4, 2450)
    results = []

    def check(promise, test):
        try:
            results.append((promise, bool(test())))
        except Exception as e:                  # a crash is a broken promise too
            results.append((f"{promise}  [{type(e).__name__}: {e}]", False))

    def get_back():
        repo = make_repo()
        repo.add(arduino)
        return repo.get("ELC-101") == arduino

    def missing_is_none():
        return make_repo().get("NOP-000") is None

    def duplicate():
        repo = make_repo()
        repo.add(arduino)
        try:
            repo.add(arduino)
        except DuplicateSku:
            return True
        return False

    def sorted_by_name():
        repo = make_repo()
        for sku, name in [("B-1", "breadboard"), ("A-1", "Zip ties"), ("C-1", "arduino")]:
            repo.add(Item(sku, name, "Hardware"))
        return [i.name for i in repo.all()] == ["arduino", "breadboard", "Zip ties"]

    def newest_first():
        repo = make_repo()
        repo.add(arduino, Movement("ELC-101", 8, CREATE, "", at))
        repo.record(Item("ELC-101", "Arduino Uno", "Electronics", 7, 4, 2450),
                    Movement("ELC-101", -1, ADJUST, "count", at))
        moves = repo.movements("ELC-101")
        return [m.change for m in moves] == [-1, 8] and all(m.id is not None for m in moves)

    def record_saves_both():
        repo = make_repo()
        repo.add(arduino)
        repo.record(Item("ELC-101", "Arduino Uno", "Electronics", 5, 4, 2450),
                    Movement("ELC-101", -3, ADJUST, "count", at))
        return repo.get("ELC-101").quantity == 5 and len(repo.movements("ELC-101")) == 1

    def delete_takes_history():
        repo = make_repo()
        repo.add(arduino, Movement("ELC-101", 8, CREATE, "", at))
        repo.delete("ELC-101")
        return repo.get("ELC-101") is None and repo.movements("ELC-101") == []

    def objects_not_rows():
        repo = make_repo()
        repo.add(arduino, Movement("ELC-101", 8, CREATE, "", at))
        return isinstance(repo.all()[0], Item) and isinstance(repo.movements("ELC-101")[0].at, datetime)

    check("get() gives back what add() stored", get_back)
    check("get() of an unknown SKU is None", missing_is_none)
    check("add() of a used SKU raises DuplicateSku", duplicate)
    check("all() is sorted by name, ignoring case", sorted_by_name)
    check("movements() are newest first, with ids", newest_first)
    check("record() saves the item AND the movement", record_saves_both)
    check("delete() removes the item and its history", delete_takes_history)
    check("hands out Items and datetimes, not rows", objects_not_rows)
    return results


# ---------------------------------------------------------------------------
def main():
    with tempfile.TemporaryDirectory() as folder:
        db = Path(folder) / "swap.db"
        opened = []                             # so every SQLite file gets closed

        def sqlite_repo(name="contract.db"):
            repo = SqliteRepository(Path(folder) / name)
            opened.append(repo)
            return repo

        print("1. The same scenario on three repositories")
        print("   (the LoggingRepository shows every call the service makes)\n")
        memory = scenario(MemoryRepository())
        sqlite_repo_1 = sqlite_repo("swap.db")
        on_disk = scenario(sqlite_repo_1)
        logger = LoggingRepository(MemoryRepository())
        logged = scenario(logger)

        print()
        for name, result in [("Memory", memory), ("SQLite", on_disk), ("Logging", logged)]:
            items, units, value, low, _ = result
            print(f"   {name:8} {items} items  {units:>2} units  {value:>8}  {low} low")
        print(f"\n   Arduino history: {memory[4]}")
        print(f"   All three identical: {memory == on_disk == logged}")
        print(f"   The service made {logger.calls} repository calls to do that.")

        print("\n2. What's different is what survives")
        sqlite_repo_1.close()
        reopened = InventoryService(sqlite_repo("swap.db"))
        print(f"   Reopen the SQLite file:  {len(reopened.items())} items, "
              f"{reopened.item('ELC-101').quantity} Arduinos  ({db.name}, {db.stat().st_size:,} bytes)")
        print(f"   A new MemoryRepository:  {len(InventoryService(MemoryRepository()).items())} items")

        print("\n3. The contract, checked on every repository")
        counter = iter(range(1000))
        repos = [
            ("Memory", MemoryRepository),
            ("SQLite", lambda: sqlite_repo(f"contract{next(counter)}.db")),
            ("Logging", lambda: LoggingRepository(MemoryRepository(), show=lambda _: None)),
            ("Sloppy", SloppyRepository),
        ]
        table = {name: contract_checks(make) for name, make in repos}
        promises = [p for p, _ in table["Memory"]]
        print(f"   {'promise':45} " + " ".join(f"{n:>8}" for n, _ in repos))
        for row, promise in enumerate(promises):
            marks = " ".join(f"{'✓' if table[n][row][1] else '✗':>8}" for n, _ in repos)
            print(f"   {promise:45} {marks}")
        for name, results in table.items():
            kept = sum(ok for _, ok in results)
            print(f"   {name:8} kept {kept}/{len(results)}" + ("" if kept == len(results) else "  <- don't ship it"))

        for repo in opened:
            repo.close()


if __name__ == "__main__":
    main()
