"""
Example 06 - Check Every Layer in Under a Second
================================================
The pay-off of layers: almost the whole app can be checked from the
terminal, with no window, no clicking and no real database file.

    models        the rules about one item (is_low, item_problems)
    forms         text -> values, and every problem at once
    service       the business rules, on a MemoryRepository and a fixed clock
    repositories  the SAME contract checks on Memory and SQLite (:memory:)
    view model    InventoryState: commands give Outcomes, the screen data refreshes
    config        settings from a dict instead of the real environment
    boundaries    the layers below the view model never import flet

Each check is a tiny function. `check()` runs it and records a ✓ or ✗;
a crash counts as ✗ and shows the error. That's all a test runner is.
Module 18 swaps this hand-made one for pytest; the checks barely change.

Run it from the module folder:
    python examples/06_check_inventory.py
"""

import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from inventory.config import load_config
from inventory.errors import DuplicateSku, InsufficientStock, InventoryError, NotFound, StorageError, ValidationError
from inventory.forms import FieldError, fields_from_item, item_from_fields, money, parse_money, parse_whole
from inventory.models import ADJUST, CREATE, ISSUE, RECEIVE, Item, Movement, item_problems, normalize_sku, validate_item
from inventory.repository import MemoryRepository
from inventory.service import InventoryService
from inventory.sqlite_repository import SqliteRepository
from inventory.state import InventoryState

START = time.perf_counter()
RESULTS: list[tuple[str, str, bool, str]] = []
SECTION = [""]
NOON = datetime(2026, 12, 17, 12, 0)
ARDUINO = Item("ELC-101", "Arduino Uno", "Electronics", 8, 4, 2450)


def section(name):
    SECTION[0] = name
    print(f"\n{name}")


def check(name, test):
    try:
        ok, note = bool(test()), ""
    except Exception as e:
        ok, note = False, f"{type(e).__name__}: {e}"
    RESULTS.append((SECTION[0], name, ok, note))
    print(f"  {'✓' if ok else '✗'} {name}" + (f"   [{note}]" if note else ""))


def raises(error_type, action, *args):
    """True if action(*args) raises error_type (or a subclass)."""
    try:
        action(*args)
    except error_type:
        return True
    return False


def fresh_service(*items, repo=None):
    service = InventoryService(repo if repo is not None else MemoryRepository(), clock=lambda: NOON)
    for item in items:
        service.create(item)
    return service


# ---------------------------------------------------------------------------
section("models")
check("4 of 4 is low (the boundary counts)", lambda: Item("A", "a", "c", 4, 4).is_low)
check("5 of 4 isn't low", lambda: not Item("A", "a", "c", 5, 4).is_low)
check("0 is out", lambda: Item("A", "a", "c", 0, 2).is_out and Item("A", "a", "c", 0, 2).is_low)
check("value is quantity × unit cost", lambda: ARDUINO.value_cents == 8 * 2450)
check("SKU is trimmed and upper-cased", lambda: normalize_sku(" elc-101 ") == "ELC-101")
check("a good item has no problems", lambda: item_problems(ARDUINO) == {})
check("a blank item has 3 problems", lambda: set(item_problems(Item("", "", ""))) == {"sku", "name", "category"})
check("validate_item raises the first problem", lambda: raises(ValidationError, validate_item, Item("BAD", "x", "y")))

# ---------------------------------------------------------------------------
section("forms")
check("'12' -> 12", lambda: parse_whole(" 12 ", "quantity") == 12)
check("blank -> the default, when allowed", lambda: parse_whole("", "quantity", blank=0) == 0)
check("'two' names its field", lambda: raises(FieldError, parse_whole, "two", "quantity"))
check("'-3' isn't a whole number here", lambda: raises(FieldError, parse_whole, "-3", "quantity"))
check("'4.35' -> 435 cents (no float drift)", lambda: parse_money("4.35") == 435)
check("'$12' -> 1200", lambda: parse_money("$12") == 1200)
check("'4.355' is refused", lambda: raises(FieldError, parse_money, "4.355"))
check("'abc' and 'nan' are refused", lambda: raises(FieldError, parse_money, "abc") and raises(FieldError, parse_money, "nan"))
check("money() formats cents", lambda: (money(123456), money(5), money(-5)) == ("$1,234.56", "$0.05", "-$0.05"))


def every_problem_at_once():
    _, errors = item_from_fields({"sku": "x", "name": "", "category": "", "quantity": "lots", "unit_cost": "1.234"})
    return set(errors) == {"sku", "name", "category", "quantity", "unit_cost"}


check("item_from_fields reports EVERY problem", every_problem_at_once)
check("fields -> item -> fields round trip",
      lambda: item_from_fields(fields_from_item(ARDUINO)) == (ARDUINO, {}))

# ---------------------------------------------------------------------------
section("service")
check("create normalises the SKU", lambda: fresh_service().create(Item(" elc-101", "Uno ", "Electronics")).sku == "ELC-101")
check("create records the starting stock", lambda: [m.kind for m in fresh_service(ARDUINO).history("ELC-101")] == [CREATE])
check("a used SKU raises DuplicateSku", lambda: raises(DuplicateSku, fresh_service(ARDUINO).create, ARDUINO))
check("receive adds", lambda: fresh_service(ARDUINO).receive("ELC-101", 4).quantity == 12)
check("issue takes away", lambda: fresh_service(ARDUINO).issue("ELC-101", 3).quantity == 5)
check("issue more than there is: InsufficientStock",
      lambda: raises(InsufficientStock, fresh_service(ARDUINO).issue, "ELC-101", 9))
check("issue 0: ValidationError", lambda: raises(ValidationError, fresh_service(ARDUINO).issue, "ELC-101", 0))
check("an unknown SKU: NotFound", lambda: raises(NotFound, fresh_service().receive, "XYZ-999", 1))
check("a count needs a reason", lambda: raises(ValidationError, fresh_service(ARDUINO).adjust, "ELC-101", 7, " "))


def same_count_records_nothing():
    service = fresh_service(ARDUINO)
    service.adjust("ELC-101", 8, "Stock count")
    return len(service.history("ELC-101")) == 1


def refused_change_saves_nothing():
    service = fresh_service(ARDUINO)
    raises(InsufficientStock, service.issue, "ELC-101", 99)
    return service.item("ELC-101").quantity == 8 and len(service.history("ELC-101")) == 1


def delete_needs_zero():
    service = fresh_service(ARDUINO)
    refused = raises(InventoryError, service.delete, "ELC-101")
    service.issue("ELC-101", 8)
    service.delete("ELC-101")
    return refused and service.items() == []


def filters():
    service = fresh_service(ARDUINO, Item("ELC-103", "Breadboard", "Electronics", 3, 4),
                            Item("SAF-301", "Safety glasses", "Safety", 12, 10))
    return ([i.sku for i in service.items(query="board")] == ["ELC-103"]
            and [i.sku for i in service.items(query="saf-")] == ["SAF-301"]
            and len(service.items(category="Electronics")) == 2
            and [i.sku for i in service.items(low_only=True)] == ["ELC-103"]
            and service.categories() == ["Electronics", "Safety"])


def summary():
    s = fresh_service(ARDUINO, Item("ELC-103", "Breadboard", "Electronics", 3, 4, 575)).summary()
    return (s.items, s.units, s.value_cents, s.low) == (2, 11, 8 * 2450 + 3 * 575, 1)


check("counting the same number records nothing", same_count_records_nothing)
check("a refused change saves nothing", refused_change_saves_nothing)
check("only an empty item can be deleted", delete_needs_zero)
check("search, category and low filters", filters)
check("summary totals", summary)
check("movements use the injected clock", lambda: fresh_service(ARDUINO).history("ELC-101")[0].at == NOON)

# ---------------------------------------------------------------------------
section("repositories (the same checks on both)")
opened = []


def sqlite_memory():
    repo = SqliteRepository(":memory:")
    opened.append(repo)
    return repo


for name, make in [("Memory", MemoryRepository), ("SQLite", sqlite_memory)]:
    def get_back(make=make):
        repo = make()
        repo.add(ARDUINO)
        return repo.get("ELC-101") == ARDUINO and repo.get("NOP-000") is None

    def duplicate(make=make):
        repo = make()
        repo.add(ARDUINO)
        return raises(DuplicateSku, repo.add, ARDUINO)

    def history(make=make):
        repo = make()
        repo.add(ARDUINO, Movement("ELC-101", 8, CREATE, "", NOON))
        repo.record(Item("ELC-101", "Arduino Uno", "Electronics", 5, 4, 2450), Movement("ELC-101", -3, ISSUE, "club", NOON))
        moves = repo.movements("ELC-101")
        return [m.change for m in moves] == [-3, 8] and moves[0].at == NOON and repo.get("ELC-101").quantity == 5

    def delete(make=make):
        repo = make()
        repo.add(ARDUINO, Movement("ELC-101", 8, CREATE, "", NOON))
        repo.delete("ELC-101")
        return repo.all() == [] and repo.movements("ELC-101") == []

    def update_leaves_quantity(make=make):
        repo = make()
        repo.add(ARDUINO)
        repo.update(Item("ELC-101", "Arduino Uno R4", "Electronics", 8, 5, 2750))
        got = repo.get("ELC-101")
        return (got.name, got.reorder_level, got.unit_cost_cents) == ("Arduino Uno R4", 5, 2750)

    check(f"{name}: get gives back what add stored", get_back)
    check(f"{name}: a used SKU raises DuplicateSku", duplicate)
    check(f"{name}: record saves item + movement, newest first", history)
    check(f"{name}: delete takes the history with it", delete)
    check(f"{name}: update changes the details", update_leaves_quantity)


def storage_failure_is_translated():
    repo = sqlite_memory()
    repo._conn.execute("PRAGMA query_only = ON")       # reaching inside ONLY to break it on purpose
    try:
        repo.add(ARDUINO)
    except StorageError as e:
        return type(e.__cause__).__name__ == "OperationalError"
    return False


check("SQLite: a sqlite3 error comes out as StorageError", storage_failure_is_translated)
check("SQLite: same answers as Memory for the same steps",
      lambda: fresh_service(ARDUINO, repo=sqlite_memory()).summary() == fresh_service(ARDUINO).summary())

# ---------------------------------------------------------------------------
section("view model")


def new_state():
    return InventoryState(fresh_service(ARDUINO, Item("ELC-103", "Breadboard", "Electronics", 3, 4, 575)))


def bad_form():
    outcome = new_state().create({"sku": "x", "name": "", "category": "Tools", "quantity": "lots"})
    return not outcome.ok and set(outcome.errors) == {"sku", "name", "quantity"}


def good_move_refreshes():
    state = new_state()
    before = state.revision
    outcome = state.move("ELC-101", RECEIVE, "2", "Order")
    return outcome.ok and state.summary.units == 13 and state.revision == before + 1 and "Received 2" in outcome.message


def errors_land_on_fields():
    state = new_state()
    return (state.move("ELC-101", ISSUE, "two").errors == {"quantity": "Enter a whole number"}
            and state.move("ELC-101", ISSUE, "50").errors == {"quantity": "Only 8 in stock"}
            and state.move("ELC-101", ADJUST, "7", "").errors == {"note": "Say why the count changed"}
            and set(state.delete("ELC-101").errors) == {"form"}
            and set(state.create({"sku": "ELC-101", "name": "x", "category": "y"}).errors) == {"sku"})


def failed_command_changes_nothing():
    state = new_state()
    before = (state.revision, state.summary)
    state.move("ELC-101", ISSUE, "50")
    return (state.revision, state.summary) == before


def filters_refresh():
    state = new_state()
    state.search("board")
    one = [i.sku for i in state.items]
    state.search("")
    state.show_low_only(True)
    return one == ["ELC-103"] and [i.sku for i in state.items] == ["ELC-103"]


def edit_keeps_quantity():
    state = new_state()
    outcome = state.edit("ELC-101", {**fields_from_item(ARDUINO), "unit_cost": "4.35", "quantity": "999"})
    item = state.item("ELC-101")
    return outcome.ok and item.unit_cost_cents == 435 and item.quantity == 8


check("a bad form: every field error, nothing sent", bad_form)
check("a good command refreshes the screen data", good_move_refreshes)
check("each error lands on the right field", errors_land_on_fields)
check("a refused command changes nothing", failed_command_changes_nothing)
check("search and low filter refresh items", filters_refresh)
check("edit can't change the quantity; 4.35 stays 4.35", edit_keeps_quantity)
check("an unknown SKU gives None, not a crash", lambda: new_state().item("NOP-000") is None)

# ---------------------------------------------------------------------------
section("config")
check("defaults: sqlite, demo data on", lambda: (lambda c: (c.storage, c.demo_data, c.db_path.name))(
    load_config({})) == ("sqlite", True, "inventory.db"))
check("INVENTORY_STORAGE=memory", lambda: load_config({"INVENTORY_STORAGE": " Memory "}).storage == "memory")
check("INVENTORY_DB picks the file", lambda: load_config({"INVENTORY_DB": "/tmp/x.db"}).db_path == Path("/tmp/x.db"))
check("FLET_APP_STORAGE_DATA picks the folder",
      lambda: load_config({"FLET_APP_STORAGE_DATA": "/data"}).db_path == Path("/data/inventory.db"))
check("INVENTORY_DEMO=0 turns sample data off", lambda: not load_config({"INVENTORY_DEMO": "0"}).demo_data)
check("an unknown storage is refused", lambda: raises(ValueError, load_config, {"INVENTORY_STORAGE": "excel"}))

# ---------------------------------------------------------------------------
section("boundaries")
examples = Path(__file__).resolve().parent


def imports_flet(modules: str) -> bool:
    code = f"import sys, {modules}; print('flet' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], cwd=examples, capture_output=True, text=True, check=True)
    return out.stdout.strip() == "True"


check("models, errors, forms: no flet",
      lambda: not imports_flet("inventory.models, inventory.errors, inventory.forms"))
check("repositories, service, config: no flet",
      lambda: not imports_flet("inventory.repository, inventory.sqlite_repository, inventory.service, inventory.config"))
check("the view model does use flet (@ft.observable)", lambda: imports_flet("inventory.state"))

for repo in opened:
    repo.close()

# ---------------------------------------------------------------------------
if __name__ == "__main__":
    elapsed_ms = (time.perf_counter() - START) * 1000
    passed = sum(ok for *_, ok, _ in RESULTS)
    print(f"\n{passed}/{len(RESULTS)} checks passed in {elapsed_ms:.0f} ms")
    for where, name, ok, note in RESULTS:
        if not ok:
            print(f"  ✗ {where}: {name} {note}")
    sys.exit(0 if passed == len(RESULTS) else 1)
