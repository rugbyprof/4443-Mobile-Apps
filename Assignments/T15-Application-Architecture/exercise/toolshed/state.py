"""
state.py - the VIEW MODEL: what the screens show, and what they can ask for
==========================================================================
The screens talk to ShedState and nothing else. It holds what the list
screen shows (the search, the filter, the rows, the totals) and offers
COMMANDS that come back with an Outcome:

    outcome = state.lend("DR-01", "Ana")
    outcome.ok          True, or False with...
    outcome.errors      {"member": "Ana already has 3 tools out"}
    outcome.message     "Lent Cordless drill to Ana · due Fri 25 Dec"   (for a SnackBar)

so the screens have no try/except and no rules in them.

It is also the screens' ONLY way to the demo clock: state.time_travel
says whether there is one, and state.next_day() winds it forward.

@ft.observable (Module 05) re-renders every screen that reads this
object when one of its fields changes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

import flet as ft

from .clock import DemoClock
from .errors import NotFound, ShedError
from .models import Loan, Summary, Tool, renew_problem
from .service import ShedService

SHOW = ("all", "out", "overdue")


@dataclass(frozen=True)
class Outcome:
    message: str = ""                                  # for a SnackBar when it worked
    errors: dict = field(default_factory=dict)         # field -> message; "form" = not about one field

    @property
    def ok(self) -> bool:
        return not self.errors


@dataclass(frozen=True)
class ToolRow:
    """One line of the list: a tool and its open loan (None if it's on the shelf)."""
    tool: Tool
    loan: Loan | None = None


def due_text(loan: Loan, now: datetime) -> str:
    """TODO A7: a loan's due date as people say it, counted in DAYS (dates, not times):

        returned            "Returned"
        due 3 days ahead    "Due in 3 days"
        due tomorrow        "Due tomorrow"
        due today           "Due today"
        due yesterday       "1 day late"
        due 4 days ago      "4 days late"
    """
    raise NotImplementedError("TODO A7: due_text()")


@ft.observable
class ShedState:
    def __init__(self, service: ShedService, demo_clock: DemoClock | None = None):
        self._service = service           # starts with _ : private, and not watched
        self._demo_clock = demo_clock
        self.query = ""
        self.show = "all"                 # one of SHOW
        self.rows: tuple = ()
        self.summary = Summary()
        self.members: tuple = ()
        self.today = service.now()
        self.revision = 0                 # goes up after every refresh, so screens always redraw
        self.refresh()

    # --- what the screens read ---------------------------------------------
    def refresh(self):
        now = self._service.now()
        loans = {loan.code: loan for loan in self._service.open_loans()}
        rows = [ToolRow(t, loans.get(t.code)) for t in self._service.tools(self.query)]
        if self.show == "out":
            rows = [r for r in rows if r.loan]
        elif self.show == "overdue":
            rows = [r for r in rows if r.loan and r.loan.is_overdue(now)]
        self.rows = tuple(rows)
        self.summary = self._service.summary()
        self.members = tuple(self._service.members())
        self.today = now
        self.revision += 1

    def now(self) -> datetime:
        return self._service.now()

    def tool(self, code: str) -> Tool | None:
        try:
            return self._service.tool(code)
        except NotFound:
            return None

    def current_loan(self, code: str) -> Loan | None:
        try:
            return self._service.current_loan(code)
        except NotFound:
            return None

    def history(self, code: str) -> list[Loan]:
        try:
            return self._service.history(code)
        except NotFound:
            return []

    def renew_problem(self, loan: Loan) -> str | None:
        return renew_problem(loan, self._service.now())

    # --- filters and the demo clock ------------------------------------------
    def search(self, text: str):
        self.query = text
        self.refresh()

    def choose(self, show: str):
        self.show = show if show in SHOW else "all"
        self.refresh()

    @property
    def time_travel(self) -> bool:
        return self._demo_clock is not None

    @property
    def days_ahead(self) -> int:
        return self._demo_clock.days if self._demo_clock else 0

    def next_day(self):
        if self._demo_clock:
            self._demo_clock.advance(1)
            self.refresh()

    # --- commands ----------------------------------------------------------
    def add_tool(self, code: str, name: str, category: str) -> Outcome:
        return self._run(lambda: self._service.add_tool(Tool(code, name, category)),
                         lambda t: f"Added {t.code} · {t.name}")

    def lend(self, code: str, member: str) -> Outcome:
        return self._run(lambda: self._service.lend(code, member),
                         lambda loan: f"Lent {self._name(loan.code)} to {loan.member} · due {loan.due:%a %d %b}")

    def give_back(self, code: str) -> Outcome:
        def words(loan):
            late = loan.days_late(loan.returned)
            return f"{self._name(loan.code)} is back" + (f", {late} day{'s' if late > 1 else ''} late" if late else "")
        return self._run(lambda: self._service.give_back(code), words)

    def renew(self, code: str) -> Outcome:
        return self._run(lambda: self._service.renew(code),
                         lambda loan: f"Renewed: {self._name(loan.code)} is due {loan.due:%a %d %b}")

    def _run(self, action, describe) -> Outcome:
        """TODO A6: run one service call and turn what happens into an Outcome.

            action()      the service call (no arguments)
            describe(r)   words for the SnackBar, made from the call's result

        It worked:          refresh(), then Outcome(message=describe(result))
        A ShedError:        Outcome(errors={error.field: error.message}), and NO refresh
        Anything else:      let it go: it's a bug, and hiding it would make it harder to find
        """
        raise NotImplementedError("TODO A6: ShedState._run()")

    def _name(self, code: str) -> str:
        found = self.tool(code)
        return found.name if found else code
