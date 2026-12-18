"""
models.py - the DOMAIN: what a tool shed IS
===========================================
Plain data and the rules about it. No Flet, no files, no clock: when a
rule needs to know the time, it's handed `now`. That's what lets the
checks ask "is this loan overdue ten days from now?" without waiting
ten days.

    Tool       one tool on the shelf
    Loan       one tool lent to one member: when it went out, when it's due
    Summary    totals for the whole shed

The rules, each in ONE place:
    LOAN_DAYS        a loan lasts 7 days; a renewal adds 7 more
    MAX_LOANS        a member can have 3 tools at a time
    MAX_RENEWALS     a loan can be renewed once
    Loan.is_overdue  late from the day AFTER the due date      (TODO A1)
    renew_problem    why a loan can't be renewed, or None       (TODO A5)
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

from .errors import ValidationError

LOAN_DAYS = 7
MAX_LOANS = 3
MAX_RENEWALS = 1

CODE_PATTERN = re.compile(r"^[A-Z]{2}-\d{2}$")       # DR-01
MAX_NAME = 40


@dataclass(frozen=True)
class Tool:
    code: str
    name: str
    category: str


@dataclass(frozen=True)
class Loan:
    code: str                          # the tool
    member: str
    out: datetime                      # when it was lent
    due: datetime                      # when it must be back
    renewals: int = 0
    returned: datetime | None = None   # None while it's still out
    id: int | None = None              # given by the repository

    @property
    def is_open(self) -> bool:
        """Still out: not returned yet."""
        return self.returned is None

    def is_overdue(self, now: datetime) -> bool:
        """TODO A1: True if the loan is still open and `now` is on a later DAY than the due date.

        Compare dates, not times: a tool due on Friday is fine all Friday,
        and late from Saturday. A returned loan is never overdue.
        """
        raise NotImplementedError("TODO A1: Loan.is_overdue()")

    def days_late(self, now: datetime) -> int:
        """TODO A1: whole days between the due date and the return date (or `now` if still out); never below 0.

        Due Friday, returned the next Monday: 3. Returned early or on time: 0.
        """
        raise NotImplementedError("TODO A1: Loan.days_late()")


@dataclass(frozen=True)
class Summary:
    tools: int = 0
    out: int = 0
    overdue: int = 0


def clean_code(text: str) -> str:
    """' dr-01 ' -> 'DR-01'."""
    return text.strip().upper()


def clean_member(text: str) -> str:
    """'  ana   lopez ' -> 'ana lopez': spaces tidied, capitals kept as typed."""
    return " ".join(text.split())


def same_member(a: str, b: str) -> bool:
    """'Ana Lopez' and 'ana  lopez' are the same person."""
    return clean_member(a).casefold() == clean_member(b).casefold()


def validate_tool(tool: Tool) -> None:
    """Raise ValidationError (with its field) for the first thing wrong with a tool."""
    if not CODE_PATTERN.match(tool.code):
        raise ValidationError("2 letters, a dash and 2 digits, like DR-01", field="code")
    if not tool.name.strip():
        raise ValidationError("Give the tool a name", field="name")
    if len(tool.name) > MAX_NAME:
        raise ValidationError(f"At most {MAX_NAME} characters", field="name")
    if not tool.category.strip():
        raise ValidationError("Choose a category", field="category")


def renew_problem(loan: Loan, now: datetime) -> str | None:
    """TODO A5: why this loan can't be renewed `now`, or None if it can. Check in this order:

        returned already              "It's been returned"
        overdue                       "It's overdue: bring it back instead"
        renewed MAX_RENEWALS times    "It's been renewed already"

    The service uses this to refuse a renewal; the screen uses it to grey
    out the Renew button and say why. One rule, two users.
    """
    raise NotImplementedError("TODO A5: renew_problem()")
