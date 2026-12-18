"""
Example 02 - The Rules, Without a Screen
========================================
A terminal script. It uses the inventory package's DOMAIN, DATA and
SERVICE layers to run a morning at the makerspace: no window, no
clicks, no Flet. Read the output next to the code.

The point: once the rules live in a service instead of in button
handlers, you can run them (and test them) from anywhere. The last
line checks that flet was never even imported.

    service = InventoryService(MemoryRepository(), clock=fixed_clock)

Two things are handed IN to the service (dependency injection):
  * a MemoryRepository: fast, empty, nothing written to disk
  * a fixed clock: every movement is stamped 09:00, so the output is
    the same every time you run it

Run it from the module folder:
    python examples/02_layers_in_terminal.py
"""

import sys
from datetime import datetime

from inventory.errors import InventoryError
from inventory.forms import money, parse_money
from inventory.models import Item
from inventory.repository import MemoryRepository
from inventory.service import InventoryService


def fixed_clock():
    return datetime(2026, 12, 17, 9, 0)


def step(title):
    print(f"\n{'=' * 64}\n{title}\n{'=' * 64}")


def attempt(label, action):
    """Run an action and print what happened, error or not."""
    try:
        result = action()
        print(f"  ✓ {label}: {result}")
    except InventoryError as e:
        print(f"  ✗ {label}: {type(e).__name__}: {e.message}")


service = InventoryService(MemoryRepository(), clock=fixed_clock)

step("1. Create items (the service validates and normalises)")
attempt("Arduino", lambda: service.create(Item(" elc-101 ", "Arduino Uno", "Electronics", 8, 4, 2450)).sku)
attempt("Ear defenders", lambda: service.create(Item("SAF-302", "Ear defenders", "Safety", 4, 4, 1250)).sku)
attempt("Breadboard", lambda: service.create(Item("ELC-103", "Breadboard", "Electronics", 3, 4, 575)).sku)
attempt("bad SKU", lambda: service.create(Item("ARDUINO", "Arduino", "Electronics")))
attempt("no name", lambda: service.create(Item("ELC-104", "  ", "Electronics")))
attempt("same SKU again", lambda: service.create(Item("ELC-101", "Another", "Electronics")))

step("2. Move stock")
attempt("receive 4 Arduinos", lambda: service.receive("ELC-101", 4, "Order #1042").quantity)
attempt("issue 2 Arduinos", lambda: service.issue("ELC-101", 2, "Robotics club").quantity)
attempt("issue 50 Arduinos", lambda: service.issue("ELC-101", 50))
attempt("issue 0 Arduinos", lambda: service.issue("ELC-101", 0))
attempt("count says 9", lambda: service.adjust("ELC-101", 9, "Stock count").quantity)
attempt("count without a reason", lambda: service.adjust("ELC-101", 7, ""))
attempt("receive an unknown SKU", lambda: service.receive("XYZ-999", 1))

step("3. History: every change, with its reason and time")
for m in service.history("ELC-101"):
    print(f"  {m.at:%H:%M}  {m.change:+3d}  {m.kind:8} {m.note}")

step("4. ONE low-stock rule (the monolith had two that disagreed)")
for item in service.items():
    print(f"  {item.sku}  {item.quantity:>2} / reorder at {item.reorder_level}  {'LOW' if item.is_low else ''}")
print(f"  summary().low = {service.summary().low}   (Ear defenders, 4 of 4, counts in BOTH places)")

step("5. ONE money parser (the monolith's edit turned 4.35 into 4.34)")
print(f"  parse_money('4.35') = {parse_money('4.35')} cents   float: int(4.35 * 100) = {int(4.35 * 100)}")
print(f"  stock value: {money(service.summary().value_cents)}")

step("6. Business rules protect the data")
attempt("delete the Arduino (9 in stock)", lambda: service.delete("ELC-101"))
attempt("count Breadboards: 0", lambda: service.adjust("ELC-103", 0, "Lent to the robotics lab").quantity)
attempt("now delete the Breadboard", lambda: service.delete("ELC-103").name)

step("7. Did any of that need Flet?")
print(f"  'flet' in sys.modules: {'flet' in sys.modules}")
print(f"  inventory modules used: {sorted(m for m in sys.modules if m.startswith('inventory'))}")
