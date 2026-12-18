"""
service.py - the SERVICE layer: what the app can DO
===================================================
One method per thing a person can do at the shed. Each one checks the
rules, works out the new state, and asks the repository to save it.
It takes plain values ("DR-01", "Ana") and returns models. It never
knows whether it's called from a screen or a check, or whether the
repository is a dict or a file.

Both of its parts are handed in (dependency injection):

    ShedService(JsonFileRepository("shed.json"))               the app
    ShedService(MemoryRepository(), clock=lambda: FRIDAY)       a check

It reads the time ONLY through self._clock(), never datetime.now().
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
from typing import Callable

from .errors import NotFound, Refused, ValidationError
from .models import (LOAN_DAYS, MAX_LOANS, Loan, Summary, Tool, clean_code, clean_member, renew_problem,
                     validate_tool)
from .repository import ShedRepository


class ShedService:
    def __init__(self, repo: ShedRepository, clock: Callable[[], datetime] = datetime.now):
        self._repo = repo
        self._clock = clock

    def now(self) -> datetime:
        return self._clock()

    # --- reading -------------------------------------------------------------
    def tools(self, query: str = "") -> list[Tool]:
        """Tools whose name, code or category contains `query` (ignoring capitals)."""
        q = query.strip().casefold()
        return [t for t in self._repo.tools()
                if not q or q in t.name.casefold() or q in t.code.casefold() or q in t.category.casefold()]

    def tool(self, code: str) -> Tool:
        found = self._repo.tool(clean_code(code))
        if found is None:
            raise NotFound(clean_code(code))
        return found

    def open_loans(self) -> list[Loan]:
        return self._repo.loans(open_only=True)

    def current_loan(self, code: str) -> Loan | None:
        return self._repo.open_loan(self.tool(code).code)

    def history(self, code: str) -> list[Loan]:
        """Every loan of the tool, newest first."""
        return self._repo.loans(code=self.tool(code).code)

    def members(self) -> list[str]:
        """Everyone who has borrowed something, most recent first, each name once."""
        seen = {}
        for loan in self._repo.loans():
            seen.setdefault(loan.member.casefold(), loan.member)
        return list(seen.values())

    def summary(self) -> Summary:
        now = self._clock()
        out = self._repo.loans(open_only=True)
        return Summary(tools=len(self._repo.tools()), out=len(out),
                       overdue=sum(1 for loan in out if loan.is_overdue(now)))

    # --- changing ------------------------------------------------------------
    def add_tool(self, tool: Tool) -> Tool:
        tool = Tool(clean_code(tool.code), tool.name.strip(), tool.category.strip())
        validate_tool(tool)
        self._repo.add_tool(tool)               # a used code: ValidationError from the repository
        return tool

    def lend(self, code: str, member: str) -> Loan:
        """TODO A3: lend a tool to a member for LOAN_DAYS days, and return the saved Loan.

        Check, in this order, and raise:
            the member (clean_member) is blank    ValidationError("Who is borrowing it?", field="member")
            no such tool                          NotFound            (self.tool() does that)
            the tool is already out               Refused("Cordless drill is out with Ana until Fri 25 Dec")
            the member has an overdue tool        Refused("Ana has an overdue tool. Bring it back first", field="member")
            the member has MAX_LOANS tools out    Refused("Ana already has 3 tools out", field="member")

        "Fri 25 Dec" is f"{due:%a %d %b}". The new loan goes out now
        (self._clock()) and is due LOAN_DAYS days later.
        """
        raise NotImplementedError("TODO A3: ShedService.lend()")

    def give_back(self, code: str) -> Loan:
        """TODO A4: mark the tool's open loan as returned now, save it, and return it.

        No such tool: NotFound. Not out: Refused("Cordless drill isn't on loan").
        """
        raise NotImplementedError("TODO A4: ShedService.give_back()")

    def renew(self, code: str) -> Loan:
        """TODO A5: add LOAN_DAYS days to the due date, count the renewal, save, and return the loan.

        No such tool: NotFound. Not out: Refused("Cordless drill isn't on loan").
        renew_problem() says no: Refused(that reason).
        """
        raise NotImplementedError("TODO A5: ShedService.renew()")
