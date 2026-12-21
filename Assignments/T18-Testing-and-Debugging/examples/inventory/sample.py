"""
sample.py - demo data for a makerspace
======================================
Goes through the SERVICE, like a user would, so every rule is checked
and the history has real movements in it.
"""

from __future__ import annotations

from .models import Item
from .service import InventoryService

ITEMS = [
    # sku       name                          category       qty  reorder  cost (cents)
    ("ELC-101", "Arduino Uno",                 "Electronics",  6,    4,     2450),
    ("ELC-102", "Jumper wires (pack of 40)",   "Electronics", 14,    5,      399),
    ("ELC-103", "Breadboard",                  "Electronics",  3,    4,      575),
    ("ELC-104", "Servo motor SG90",            "Electronics", 20,    6,      225),
    ("PRT-201", "PLA filament, black 1 kg",    "3D printing",  2,    3,     2199),
    ("PRT-202", "PLA filament, white 1 kg",    "3D printing",  5,    3,     2199),
    ("SAF-301", "Safety glasses",              "Safety",      12,   10,      499),
    ("SAF-302", "Ear defenders",               "Safety",       4,    4,     1250),
    ("HRD-401", "M3 screws (box of 100)",      "Hardware",     9,    2,      650),
    ("HRD-402", "Zip ties (bag of 50)",        "Hardware",     0,    2,      300),
    ("TLS-501", "Hot glue sticks (pack of 30)", "Tools",       7,    3,      499),
]


def seed(service: InventoryService) -> int:
    """Add the sample items (skipping any that exist) and a few movements."""
    have = {i.sku for i in service.items()}
    added = 0
    for sku, name, category, qty, reorder, cost in ITEMS:
        if sku not in have:
            service.create(Item(sku, name, category, qty, reorder, cost))
            added += 1
    if added:
        service.receive("ELC-101", 4, "Order #1042")
        service.issue("ELC-101", 2, "Robotics club")
        service.issue("PRT-201", 1, "Ender 3 printer")
        service.adjust("SAF-301", 11, "Stock count: one pair broken")
    return added
