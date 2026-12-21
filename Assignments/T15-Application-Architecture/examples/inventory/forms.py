"""
forms.py - PRESENTATION helpers: text in, values out (and back)
===============================================================
A text field gives you a string. The service wants an int, or cents.
Turning one into the other is the presentation layer's job: it knows
which field the text came from, so it can say WHICH field is wrong.

    parse_whole("12", "quantity")      -> 12        (FieldError if not)
    parse_money("4.35")                -> 435
    item_from_fields({...})            -> (Item, {field: message for EVERY problem})
    money(435)                         -> "$4.35"

These never import flet either: forms are tested in the terminal too.

Two kinds of checking, on purpose:
    here:        "is this a number?"  (only the form can know what was typed)
    the service: "is this allowed?"   (always enforced, whoever calls it)
"""

from __future__ import annotations

import re
from decimal import Decimal

from .models import Item, item_problems, normalize_sku

PLAIN_NUMBER = re.compile(r"[0-9]+(\.[0-9]+)?")              # ASCII digits only
THOUSANDS = re.compile(r"[0-9]{1,3}(,[0-9]{3})+(\.[0-9]+)?")   # 1,234 or 1,234.56

ITEM_FIELDS = ("sku", "name", "category", "quantity", "reorder_level", "unit_cost")


class FieldError(ValueError):
    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field
        self.message = message


def parse_whole(text: str, field: str, blank: int | None = None) -> int:
    """'12' -> 12. A blank field gives `blank` if that's allowed."""
    text = text.strip()
    if not text and blank is not None:
        return blank
    if not (text.isascii() and text.isdigit()):          # isdigit() alone lets "²" through, and int("²") crashes
        raise FieldError(field, "Enter a whole number")
    return int(text)


def parse_money(text: str, field: str = "unit_cost") -> int:
    """'4.35' -> 435 cents (Decimal, never float). Blank means 0."""
    text = text.strip().lstrip("$")
    if not text:
        return 0
    if THOUSANDS.fullmatch(text):                       # "1,234.56", the way money() writes it
        text = text.replace(",", "")
    if not PLAIN_NUMBER.fullmatch(text):                # refuses "-1", "1e3", "nan", "١٢"
        raise FieldError(field, "Use a number like 4.35")
    value = Decimal(text)
    if value != value.quantize(Decimal("0.01")):
        raise FieldError(field, "At most 2 digits after the point")
    return int(value * 100)


def money(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def item_from_fields(fields: dict) -> tuple[Item, dict]:
    """Every field's text -> (an Item, {field: problem}) with EVERY problem at once:
    numbers that don't parse, and every rule the item breaks (models.item_problems).
    A number that doesn't parse is 0 in the Item; check the errors before using it."""
    errors, values = {}, {}
    for name, parse in [("quantity", lambda t: parse_whole(t, "quantity", blank=0)),
                        ("reorder_level", lambda t: parse_whole(t, "reorder_level", blank=0)),
                        ("unit_cost", parse_money)]:
        try:
            values[name] = parse(fields.get(name, ""))
        except FieldError as e:
            errors[e.field] = e.message
            values[name] = 0
    item = Item(sku=normalize_sku(fields.get("sku", "")), name=fields.get("name", "").strip(),
                category=fields.get("category", "").strip(), quantity=values["quantity"],
                reorder_level=values["reorder_level"], unit_cost_cents=values["unit_cost"])
    return item, {**item_problems(item), **errors}


def fields_from_item(item: Item) -> dict:
    """The other way: an Item -> text for the edit form."""
    return {"sku": item.sku, "name": item.name, "category": item.category, "quantity": str(item.quantity),
            "reorder_level": str(item.reorder_level), "unit_cost": f"{item.unit_cost_cents // 100}.{item.unit_cost_cents % 100:02d}"}
