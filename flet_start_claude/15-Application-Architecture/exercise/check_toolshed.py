"""
check_toolshed.py - the Part A checks (don't change this file)
==============================================================
Ten checks of the layers below the screen: the model, your
MemoryRepository, the service, the view model and the composition root.
No window, no real file in your project, no waiting a week for a loan
to be late: the service is handed a clock that's always

    Friday 18 December 2026, 10:00

and the checks wind it forward when they need to.

    python exercise/check_toolshed.py

A check stops at the first thing that's wrong and says what it expected.
"""

from __future__ import annotations

import sys
import tempfile
import time
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

from toolshed.clock import DemoClock
from toolshed.errors import NotFound, Refused, ShedError, ValidationError
from toolshed.json_repository import JsonFileRepository
from toolshed.models import LOAN_DAYS, Loan, Tool, renew_problem
from toolshed.repository import MemoryRepository
from toolshed.service import ShedService
from toolshed.state import ShedState, due_text

NOW = datetime(2026, 12, 18, 10, 0)            # a Friday
WEEK = timedelta(days=LOAN_DAYS)
TOOLS = [Tool("DR-01", "Cordless drill", "Power tools"), Tool("SW-01", "Jigsaw", "Power tools"),
         Tool("EL-01", "Soldering iron", "Electronics"), Tool("MS-01", "Laser level", "Measuring"),
         Tool("HM-01", "Claw hammer", "Hand tools")]


def at(month, day, hour=12, minute=0, year=2026):
    return datetime(year, month, day, hour, minute)


def shed(repo=None):
    """A service with five tools, on a clock that starts at NOW. Returns (service, clock)."""
    clock = DemoClock(real=lambda: NOW)
    service = ShedService(repo if repo is not None else MemoryRepository(), clock=clock.now)
    for tool in TOOLS:
        service.add_tool(tool)
    return service, clock


def expect(action, error_type, field=None, says=None):
    """action() must raise error_type (with that .field, and `says` in its message)."""
    try:
        action()
    except error_type as e:
        if field is not None:
            assert e.field == field, f"{type(e).__name__}({e.message!r}) should have field={field!r}, not {e.field!r}"
        if says is not None:
            assert says in e.message, f"the message should say {says!r}, but it's {e.message!r}"
        return e
    except NotImplementedError:
        raise
    except ShedError as e:
        raise AssertionError(f"expected {error_type.__name__}, got {type(e).__name__}({e.message!r})") from None
    raise AssertionError(f"expected {error_type.__name__}, but nothing was raised")


# ---------------------------------------------------------------------------
def check_overdue():
    loan = Loan("DR-01", "Ana", out=NOW, due=NOW + WEEK)                   # due Fri 25 Dec, 10:00
    assert not loan.is_overdue(NOW), "a loan that went out today isn't overdue"
    assert not loan.is_overdue(at(12, 25, 23, 59)), "the evening of the due DATE is still on time"
    assert loan.is_overdue(at(12, 26, 0, 1)), "the day after the due date is overdue"
    assert loan.is_overdue(at(1, 5, year=2027)), "weeks later is overdue"
    assert not replace(loan, returned=at(12, 30)).is_overdue(at(1, 5, year=2027)), "a returned loan is never overdue"


def check_days_late():
    loan = Loan("DR-01", "Ana", out=NOW, due=NOW + WEEK)
    assert loan.days_late(NOW) == 0, "not late yet: 0"
    assert loan.days_late(at(12, 25, 22)) == 0, "on the due date: 0"
    assert loan.days_late(at(12, 28, 9)) == 3, f"due Fri 25, now Mon 28: 3, not {loan.days_late(at(12, 28, 9))}"
    back = replace(loan, returned=at(12, 27, 18))
    assert back.days_late(at(1, 30, year=2027)) == 2, "returned Sun 27: count to the RETURN date (2), not to now"
    assert replace(loan, returned=at(12, 20)).days_late(at(1, 30, year=2027)) == 0, "returned early: 0"


def check_memory_repository():
    def try_repo(repo, name):
        a = repo.save_loan(Loan("DR-01", "Ana Lopez", NOW, NOW + WEEK))
        assert a.id == 1, f"{name}: the first new loan gets id 1, not {a.id}"
        b = repo.save_loan(Loan("SW-01", "Ben", NOW, NOW + WEEK))
        assert b.id == 2, f"{name}: the second gets id 2"
        repo.save_loan(replace(a, returned=at(12, 20)))                       # has an id: replaces loan 1
        c = repo.save_loan(Loan("DR-01", "ANA  LOPEZ", at(12, 21), at(12, 28)))
        ids = lambda **kw: [loan.id for loan in repo.loans(**kw)]
        assert ids() == [3, 2, 1], f"{name}: loans() newest first should be [3, 2, 1], not {ids()} (did a replace add one?)"
        assert ids(code="DR-01") == [3, 1], f"{name}: loans(code='DR-01') should be [3, 1], not {ids(code='DR-01')}"
        assert ids(member="ana lopez") == [3, 1], f"{name}: loans(member=...) ignores case and spaces (same_member)"
        assert ids(open_only=True) == [3, 2], f"{name}: loans(open_only=True) leaves out returned loans"
        assert ids(code="DR-01", open_only=True) == [3], f"{name}: filters combine"
        assert repo.loans(code="DR-01")[1].returned == at(12, 20), f"{name}: the replaced loan keeps its return date"
        assert repo.open_loan("DR-01") == c and repo.open_loan("MS-01") is None, f"{name}: open_loan()"

    try_repo(MemoryRepository(), "MemoryRepository")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "shed.json"
        try_repo(JsonFileRepository(path), "JsonFileRepository")
        again = JsonFileRepository(path)
        assert [loan.id for loan in again.loans()] == [3, 2, 1], "a reopened JSON file has the same loans"
        assert again.save_loan(Loan("MS-01", "Dev", NOW, NOW + WEEK)).id == 4, "...and goes on from id 4"


def check_lend():
    service, _ = shed()
    loan = service.lend(" dr-01 ", "  Ana   Lopez ")
    assert isinstance(loan, Loan), f"lend() returns the Loan, not {loan!r}"
    assert (loan.code, loan.member) == ("DR-01", "Ana Lopez"), "the code and the member's name are tidied"
    assert loan.out == NOW, f"it goes out now (the injected clock), not {loan.out}"
    assert loan.due == NOW + WEEK, f"it's due {LOAN_DAYS} days later, not {loan.due}"
    assert loan.id is not None and loan.is_open, "it was saved by the repository (it has an id), and it's open"
    assert service.current_loan("DR-01") == loan, "the repository has it"
    assert service.summary().out == 1, "one tool out"


def check_lend_refused():
    service, clock = shed()
    expect(lambda: service.lend("DR-01", "   "), ValidationError, field="member", says="Who is borrowing")
    expect(lambda: service.lend("ZZ-99", ""), ValidationError, field="member")   # the member is checked first
    expect(lambda: service.lend("ZZ-99", "Ana"), NotFound)
    service.lend("DR-01", "Ana")
    expect(lambda: service.lend("DR-01", "Ben"), Refused, field="form",
           says="Cordless drill is out with Ana until Fri 25 Dec")
    for code in ("SW-01", "EL-01", "MS-01"):
        service.lend(code, "Ben")
    expect(lambda: service.lend("HM-01", " ben "), Refused, field="member", says="already has 3 tools out")
    clock.advance(8)                                                          # Ana's drill is now late
    expect(lambda: service.lend("HM-01", "ana"), Refused, field="member", says="has an overdue tool")
    assert len(service.open_loans()) == 4, "a refused loan saves nothing"


def check_give_back():
    service, clock = shed()
    service.lend("DR-01", "Ana")
    clock.advance(9)
    back = service.give_back("dr-01")
    assert back.returned == clock.now(), f"returned now (the clock), not {back.returned}"
    assert not back.is_open and back.days_late(clock.now()) == 2, "it's closed, and was 2 days late"
    assert service.current_loan("DR-01") is None, "the change was saved: the drill is on the shelf"
    expect(lambda: service.give_back("DR-01"), Refused, says="Cordless drill isn't on loan")
    expect(lambda: service.give_back("ZZ-99"), NotFound)
    service.lend("DR-01", "Ben")
    assert [loan.member for loan in service.history("DR-01")] == ["Ben", "Ana"], "it can be lent again"


def check_renew():
    loan = Loan("DR-01", "Ana", NOW, NOW + WEEK)
    assert renew_problem(loan, NOW) is None, "a new loan can be renewed (None)"
    assert renew_problem(replace(loan, returned=NOW), NOW) == "It's been returned"
    assert renew_problem(loan, at(12, 26)) == "It's overdue: bring it back instead"
    assert renew_problem(replace(loan, renewals=1), NOW) == "It's been renewed already"
    assert renew_problem(replace(loan, renewals=1, returned=NOW), at(12, 30)) == "It's been returned", "check in order"

    service, clock = shed()
    service.lend("DR-01", "Ana")
    clock.advance(3)
    renewed = service.renew("DR-01")
    assert renewed.due == NOW + 2 * WEEK, f"a week is added to the DUE date: {NOW + 2 * WEEK}, not {renewed.due}"
    assert renewed.renewals == 1 and service.current_loan("DR-01") == renewed, "counted and saved"
    expect(lambda: service.renew("DR-01"), Refused, says="renewed already")
    service.lend("SW-01", "Ben")
    clock.advance(8)
    expect(lambda: service.renew("SW-01"), Refused, says="overdue")
    expect(lambda: service.renew("EL-01"), Refused, says="Soldering iron isn't on loan")


def check_view_model():
    service, _ = shed()
    state = ShedState(service)
    before = state.revision
    outcome = state.lend("DR-01", "Ana")
    assert outcome.ok, f"a good lend is ok, not {outcome.errors}"
    assert outcome.message == "Lent Cordless drill to Ana · due Fri 25 Dec", f"message: {outcome.message!r}"
    assert state.revision > before and state.summary.out == 1, "after a change, refresh() (the totals moved)"
    assert state.rows[0].loan is not None or any(r.loan for r in state.rows), "the rows show the loan"
    revision = state.revision
    refused = state.lend("DR-01", "Ben")
    assert refused.errors == {"form": "Cordless drill is out with Ana until Fri 25 Dec"}, f"errors: {refused.errors}"
    assert state.revision == revision, "a refused command doesn't refresh"
    assert state.lend("SW-01", " ").errors == {"member": "Who is borrowing it?"}, "the error lands on its field"
    assert state.give_back("DR-01").message == "Cordless drill is back"
    try:
        state._run(lambda: 1 / 0, str)
    except ZeroDivisionError:
        pass
    else:
        raise AssertionError("a bug (ZeroDivisionError) must not be turned into an Outcome: catch ShedError only")


def check_due_text():
    loan = Loan("DR-01", "Ana", out=NOW, due=NOW + WEEK)                   # due Fri 25 Dec
    cases = [(at(12, 22), "Due in 3 days"), (at(12, 24, 23), "Due tomorrow"), (at(12, 25, 8), "Due today"),
             (at(12, 25, 23), "Due today"), (at(12, 26, 1), "1 day late"), (at(12, 29), "4 days late"),
             (NOW, "Due in 7 days")]
    for now, words in cases:
        got = due_text(loan, now)
        assert got == words, f"on {now:%a %d %b %H:%M} it should say {words!r}, not {got!r}"
    assert due_text(replace(loan, returned=at(12, 30)), at(12, 31)) == "Returned"


def check_build():
    from toolshed_app import build

    plain = build({"TOOLSHED_STORAGE": "memory", "TOOLSHED_DEMO": "0", "TOOLSHED_DEMO_CLOCK": "0"})
    assert isinstance(plain, ShedState), f"build() returns the ShedState, not {plain!r}"
    assert plain.summary.tools == 0, "TOOLSHED_DEMO=0: no sample tools"
    assert not plain.time_travel, "TOOLSHED_DEMO_CLOCK=0: no demo clock"
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "shed.json"
        state = build({"TOOLSHED_FILE": str(path)})
        assert path.exists(), "the default storage is a JSON file at TOOLSHED_FILE"
        assert state.summary.tools == 12 and state.summary.out == 5, "the sample data was added"
        assert state.time_travel, "the demo clock is on by default"
        assert state.summary.overdue == 1, f"one sample loan is overdue today, not {state.summary.overdue}"
        state.next_day()
        state.next_day()
        assert state.summary.overdue == 3, "two days on, 3 are overdue: the SERVICE must use the demo clock's .now"
        again = build({"TOOLSHED_FILE": str(path)})
        assert again.summary.tools == 12 and again.summary.out == 5, "reopened: same shed (and not seeded twice)"
    assert build({"TOOLSHED_STORAGE": "memory"}).summary.tools == 12, "memory storage gets the sample data too"


CHECKS = [
    ("A1", "Loan.is_overdue: late from the day after the due date", check_overdue),
    ("A1", "Loan.days_late: counted to the return date, or now", check_days_late),
    ("A2", "MemoryRepository: save_loan() ids, loans() filters, newest first", check_memory_repository),
    ("A3", "lend(): a tidy loan, out now, due in a week, saved", check_lend),
    ("A3", "lend(): every rule says no, with the right field", check_lend_refused),
    ("A4", "give_back(): returned now; then it can go out again", check_give_back),
    ("A5", "renew_problem() and renew()", check_renew),
    ("A6", "ShedState._run(): Outcomes, refresh, and bugs not hidden", check_view_model),
    ("A7", "due_text(): due in 3 days, tomorrow, today, 4 days late", check_due_text),
    ("A8", "build(): storage, sample data and the demo clock from the settings", check_build),
]


def main() -> int:
    started = time.perf_counter()
    passed = 0
    for tag, name, check in CHECKS:
        try:
            check()
        except NotImplementedError as e:
            print(f"  ✗ {tag}  {name}\n        not written yet ({e or 'TODO'})")
        except AssertionError as e:
            print(f"  ✗ {tag}  {name}\n        {e}")
        except Exception as e:                       # a crash is a failure too: show it
            print(f"  ✗ {tag}  {name}\n        crashed: {type(e).__name__}: {e}")
        else:
            passed += 1
            print(f"  ✓ {tag}  {name}")
    print(f"\n{passed}/{len(CHECKS)} checks passed in {(time.perf_counter() - started) * 1000:.0f} ms")
    return 0 if passed == len(CHECKS) else 1


if __name__ == "__main__":
    sys.exit(main())
