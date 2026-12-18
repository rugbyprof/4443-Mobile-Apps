"""
models.py - the DOMAIN: what an inventory IS
============================================
Plain data and the rules about it. No Flet, no SQL, no files: this
module would work the same in a web server, a script or a test.

Each rule lives HERE, once. The monolith (Example 01) decided "is this
item low?" in two places, two different ways, and showed two different
answers. Now there is one answer: Item.is_low.

    Item        one product on the shelf
    Movement    one change to its quantity: +12 received, -3 issued...
    Summary     totals for the whole inventory
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

from .errors import ValidationError

SKU_PATTERN = re.compile(r"^[A-Z]{3}-\d{3}$")       # ELC-101
MAX_NAME = 60

RECEIVE, ISSUE, ADJUST, CREATE = "receive", "issue", "adjust", "create"


@dataclass(frozen=True)
class Item:
    sku: str
    name: str
    category: str
    quantity: int = 0
    reorder_level: int = 0           # reorder when quantity drops to this
    unit_cost_cents: int = 0

    @property
    def is_low(self) -> bool:
        """THE low-stock rule. At or below the reorder level (so 0 is always low)."""
        return self.quantity <= self.reorder_level

    @property
    def is_out(self) -> bool:
        return self.quantity == 0

    @property
    def value_cents(self) -> int:
        return self.quantity * self.unit_cost_cents


@dataclass(frozen=True)
class Movement:
    sku: str
    change: int                      # +12, -3
    kind: str                        # RECEIVE, ISSUE, ADJUST or CREATE
    note: str
    at: datetime
    id: int | None = None            # set by the repository


@dataclass(frozen=True)
class Summary:
    items: int = 0
    units: int = 0
    value_cents: int = 0
    low: int = 0


def normalize_sku(text: str) -> str:
    """' elc-101 ' -> 'ELC-101'."""
    return text.strip().upper()


def item_problems(item: Item) -> dict:
    """Every rule the item breaks, as {field: message}. Empty means it's fine."""
    problems = {}
    if not SKU_PATTERN.match(item.sku):
        problems["sku"] = "3 letters, a dash and 3 digits"
    if not item.name.strip():
        problems["name"] = "Give the item a name"
    elif len(item.name) > MAX_NAME:
        problems["name"] = f"At most {MAX_NAME} characters"
    if not item.category.strip():
        problems["category"] = "Choose a category"
    if item.quantity < 0:
        problems["quantity"] = "Stock can't be negative"
    if item.reorder_level < 0:
        problems["reorder_level"] = "Can't be negative"
    if item.unit_cost_cents < 0:
        problems["unit_cost"] = "Can't be negative"
    return problems


def validate_item(item: Item) -> None:
    """Raise ValidationError for the first rule the item breaks (the service uses this)."""
    for field, message in item_problems(item).items():
        raise ValidationError(field, message)
