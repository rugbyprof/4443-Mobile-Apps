"""
sample.py - demo tools and loans
================================
The loans are made through the SERVICE, like real ones, so every rule
is checked. The trick: they happened in the PAST. Each one is made by a
service whose clock is set some days back. A clock is just a function,
so that's one lambda:

    ShedService(repo, clock=lambda: now - timedelta(days=9)).lend("DR-01", "Ana Lopez")

That loan went out 9 days ago, was due 2 days ago, and is overdue now.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from .models import Tool
from .repository import ShedRepository
from .service import ShedService

TOOLS = [
    ("DR-01", "Cordless drill", "Power tools"),
    ("DR-02", "Impact driver", "Power tools"),
    ("SW-01", "Jigsaw", "Power tools"),
    ("SW-02", "Hand saw", "Hand tools"),
    ("HM-01", "Claw hammer", "Hand tools"),
    ("CL-01", "Bar clamps (pair)", "Hand tools"),
    ("EL-01", "Soldering iron", "Electronics"),
    ("EL-02", "Multimeter", "Electronics"),
    ("MS-01", "Tape measure, 8 m", "Measuring"),
    ("MS-02", "Laser level", "Measuring"),
    ("GD-01", "Hedge trimmer", "Garden"),
    ("GD-02", "Wheelbarrow", "Garden"),
]


def seed(repo: ShedRepository, now: datetime) -> None:
    """Add the sample tools, and loans made over the last two weeks."""
    def days_ago(n):
        return ShedService(repo, clock=lambda: now - timedelta(days=n))

    for code, name, category in TOOLS:
        days_ago(14).add_tool(Tool(code, name, category))
    # oldest first, as they happened
    days_ago(13).lend("HM-01", "Ben Okafor")
    days_ago(12).lend("DR-02", "Ben Okafor")
    days_ago(9).lend("DR-01", "Ana Lopez")          # due 2 days ago: overdue now
    days_ago(7).lend("GD-01", "Dev Patel")          # due today
    days_ago(7).renew("HM-01")                      # renewed once: due tomorrow
    days_ago(5).give_back("DR-02")                  # back on its due date
    days_ago(4).lend("MS-02", "Ana Lopez")          # due in 3 days
    days_ago(2).lend("EL-01", "Chloé Martin")       # due in 5 days
