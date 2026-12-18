"""
json_repository.py - the ShedRepository contract, kept in a JSON file
=====================================================================
A JsonFileRepository IS a MemoryRepository (it inherits every method)
that loads the file when it starts and writes it after every change.
Your MemoryRepository code (A2) does the real work for both.

Three things a file-backed repository must get right (Module 14):

  1. WRITE SAFELY. Write a temporary file, then os.replace() it over
     the real one, so a crash halfway never leaves half a file.
  2. ALL OR NOTHING. If the write fails, put the memory back the way it
     was, so the screen never shows a change the file doesn't have.
  3. TRANSLATE ERRORS. OSError, json.JSONDecodeError and a file in the
     wrong shape all become StorageError. Nothing above this file
     knows that JSON exists.

The file looks like this (datetimes as text):

    {"format": 1, "next_id": 3,
     "tools": [{"code": "DR-01", "name": "Cordless drill", "category": "Power tools"}, ...],
     "loans": [{"id": 1, "code": "DR-01", "member": "Ana", "out": "2026-12-08T10:00:00",
                "due": "2026-12-15T10:00:00", "renewals": 0, "returned": null}, ...]}
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from .errors import StorageError
from .models import Loan, Tool
from .repository import MemoryRepository

FORMAT = 1


class JsonFileRepository(MemoryRepository):
    def __init__(self, path: str | Path):
        super().__init__()
        self.path = Path(path)
        if self.path.exists():
            self._load()

    # --- the two changes: do it in memory, write the file, undo if that fails
    def add_tool(self, tool: Tool) -> None:
        before = self._snapshot()
        super().add_tool(tool)
        self._write(before)

    def save_loan(self, loan: Loan) -> Loan:
        before = self._snapshot()
        saved = super().save_loan(loan)
        self._write(before)
        return saved

    # --- the file -----------------------------------------------------------
    def _snapshot(self):
        return dict(self._tools), dict(self._loans), self._next_id

    def _write(self, before):
        data = {
            "format": FORMAT,
            "next_id": self._next_id,
            "tools": [asdict(t) for t in self._tools.values()],
            "loans": [_loan_to_json(loan) for loan in self._loans.values()],
        }
        temp = self.path.with_name(self.path.name + ".tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
            os.replace(temp, self.path)
        except OSError as e:
            self._tools, self._loans, self._next_id = before      # undo: memory matches the file again
            raise StorageError(f"Couldn't save the tool shed ({e.strerror or e})") from e

    def _load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if data.get("format") != FORMAT:
                raise ValueError(f"format {data.get('format')!r}")
            self._tools = {t["code"]: Tool(t["code"], t["name"], t["category"]) for t in data["tools"]}
            loans = [_loan_from_json(item) for item in data["loans"]]
            self._loans = {loan.id: loan for loan in loans}
            self._next_id = int(data["next_id"])
        except OSError as e:
            raise StorageError(f"Couldn't read {self.path.name} ({e.strerror or e})") from e
        except (ValueError, KeyError, TypeError, AttributeError) as e:       # JSONDecodeError is a ValueError
            raise StorageError(f"{self.path.name} isn't a tool shed file ({e})") from e


def _loan_to_json(loan: Loan) -> dict:
    return {**asdict(loan), "out": loan.out.isoformat(), "due": loan.due.isoformat(),
            "returned": loan.returned.isoformat() if loan.returned else None}


def _loan_from_json(item: dict) -> Loan:
    return Loan(code=item["code"], member=item["member"], out=datetime.fromisoformat(item["out"]),
                due=datetime.fromisoformat(item["due"]), renewals=int(item["renewals"]),
                returned=datetime.fromisoformat(item["returned"]) if item["returned"] else None,
                id=int(item["id"]))
