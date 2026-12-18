"""
repository.py - the DATA layer's contract, and an in-memory version
===================================================================
ShedRepository is a typing.Protocol: the list of methods a repository
must have. The service only ever talks to "a ShedRepository", so any
class with these methods will do:

    MemoryRepository      below: dicts. Fast, forgets everything. Checks, demos
    JsonFileRepository    json_repository.py: a MemoryRepository that also
                          writes a JSON file after every change

The contract also says what goes wrong, and how:
    add_tool() with a code that's in use raises ValidationError (field "code")
    any storage failure raises StorageError
"""

from __future__ import annotations

from dataclasses import replace
from typing import Protocol

from .errors import ValidationError
from .models import Loan, Tool, same_member


class ShedRepository(Protocol):
    def tools(self) -> list[Tool]:
        """Every tool, by name (A to Z, ignoring capitals)."""

    def tool(self, code: str) -> Tool | None:
        """The tool with that code, or None."""

    def add_tool(self, tool: Tool) -> None:
        """A new tool. ValidationError (field "code") if the code is in use."""

    def loans(self, code: str | None = None, member: str | None = None, open_only: bool = False) -> list[Loan]:
        """Loans, newest first (highest id first).
        code: only that tool's.  member: only that member's (same_member).  open_only: only ones not returned."""

    def open_loan(self, code: str) -> Loan | None:
        """The tool's loan that hasn't been returned, or None if it's on the shelf."""

    def save_loan(self, loan: Loan) -> Loan:
        """A loan with no id is NEW: it gets the next id (1, 2, 3...).
        A loan with an id REPLACES the saved loan with that id.
        Returns the loan as saved, with its id."""


class MemoryRepository:
    """A ShedRepository that keeps everything in dicts. Nothing is saved."""

    def __init__(self):
        self._tools: dict[str, Tool] = {}
        self._loans: dict[int, Loan] = {}
        self._next_id = 1

    def tools(self) -> list[Tool]:
        return sorted(self._tools.values(), key=lambda t: t.name.casefold())

    def tool(self, code: str) -> Tool | None:
        return self._tools.get(code)

    def add_tool(self, tool: Tool) -> None:
        if tool.code in self._tools:
            raise ValidationError(f"{tool.code} is already in use", field="code")
        self._tools[tool.code] = tool

    def loans(self, code: str | None = None, member: str | None = None, open_only: bool = False) -> list[Loan]:
        """TODO A2: the loans that match every filter given, newest first (see the contract above)."""
        raise NotImplementedError("TODO A2: MemoryRepository.loans()")

    def open_loan(self, code: str) -> Loan | None:
        found = self.loans(code=code, open_only=True)
        return found[0] if found else None

    def save_loan(self, loan: Loan) -> Loan:
        """TODO A2: store a new loan with the next id, or replace the one with the same id (see the contract)."""
        raise NotImplementedError("TODO A2: MemoryRepository.save_loan()")
