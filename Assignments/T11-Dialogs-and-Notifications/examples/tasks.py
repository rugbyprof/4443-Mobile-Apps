"""
tasks.py - Sample tasks (shared by this module's examples)
==========================================================
A Task is FROZEN (Module 10): to change one, make a new one with
dataclasses.replace() and put it in a new tuple.

    from tasks import Task, sample_tasks, describe_due
    tasks = sample_tasks(datetime.now())
    describe_due(tasks[0].due, datetime.now())     "Due in 3 h"

The sample's due times are relative to "now", so there is always one
task overdue, one due in a few minutes, and so on, whenever you run it.

Check it:
    python examples/tasks.py
"""

import math
from dataclasses import dataclass
from datetime import datetime, timedelta

import flet as ft

PRIORITIES = ("low", "normal", "high")
PRIORITY_ICONS = {
    "low": (ft.Icons.ARROW_DOWNWARD, ft.Colors.OUTLINE),
    "normal": (ft.Icons.REMOVE, ft.Colors.SECONDARY),
    "high": (ft.Icons.PRIORITY_HIGH, ft.Colors.ERROR),
}


@dataclass(frozen=True)
class Task:
    id: int
    title: str
    due: datetime | None = None
    priority: str = "normal"
    done: bool = False


def sample_tasks(now: datetime) -> tuple:
    base = now.replace(second=0, microsecond=0)
    return (
        Task(1, "Book a study room", base + timedelta(minutes=20), "high"),
        Task(2, "Email the project group", base - timedelta(hours=2)),
        Task(3, "Submit the lab report", base + timedelta(hours=3), "high"),
        Task(4, "Read chapter 7", base + timedelta(days=1, hours=1)),
        Task(5, "Buy printer paper", None, "low"),
        Task(6, "Renew library books", base + timedelta(days=4), "low"),
        Task(7, "Pay the phone bill", base - timedelta(days=1), "high", done=True),
    )


def describe_due(due: datetime | None, now: datetime) -> str:
    """A short, human description of a due time, relative to now:
    "No due date", "Overdue by 2 h", "Due in 20 min", "Due today 15:30",
    "Due tomorrow 09:00", "Due Fri 12 Jan"."""
    if due is None:
        return "No due date"
    seconds = (due - now).total_seconds()
    if seconds < 0:
        late = int(-seconds // 60)  # whole minutes late
        if late < 60:
            return f"Overdue by {late} min"
        if late < 24 * 60:
            return f"Overdue by {late // 60} h"
        return f"Overdue by {late // (24 * 60)} d"
    minutes = math.ceil(seconds / 60)  # 19 min 30 s to go counts as 20
    if minutes < 60:
        return f"Due in {minutes} min"
    if due.date() == now.date():
        return f"Due in {round(minutes / 60)} h" if minutes < 6 * 60 else f"Due today {due:%H:%M}"
    if due.date() == (now + timedelta(days=1)).date():
        return f"Due tomorrow {due:%H:%M}"
    return f"Due {due:%a %d %b}"


def priority_icon(task: Task) -> ft.Icon:
    icon, colour = PRIORITY_ICONS[task.priority]
    return ft.Icon(icon, color=colour, size=20, tooltip=f"{task.priority.title()} priority")


if __name__ == "__main__":
    now = datetime(2026, 1, 12, 12, 0)  # a Monday
    checks = [
        ("7 sample tasks, unique ids", len({t.id for t in sample_tasks(now)}) == 7),
        ("frozen", Task.__dataclass_params__.frozen),
        ("no date", describe_due(None, now) == "No due date"),
        ("overdue minutes", describe_due(now - timedelta(minutes=5), now) == "Overdue by 5 min"),
        ("overdue hours", describe_due(now - timedelta(hours=2), now) == "Overdue by 2 h"),
        ("overdue days", describe_due(now - timedelta(days=3), now) == "Overdue by 3 d"),
        ("in minutes", describe_due(now + timedelta(minutes=20), now) == "Due in 20 min"),
        ("in hours", describe_due(now + timedelta(hours=3), now) == "Due in 3 h"),
        ("rounds, not truncates", describe_due(now + timedelta(minutes=19, seconds=30), now) == "Due in 20 min"
         and describe_due(now + timedelta(hours=2, minutes=59), now) == "Due in 3 h"),
        ("later today", describe_due(now.replace(hour=19, minute=30), now) == "Due today 19:30"),
        ("tomorrow", describe_due(now + timedelta(days=1), now) == "Due tomorrow 12:00"),
        ("later", describe_due(now + timedelta(days=4), now) == "Due Fri 16 Jan"),
    ]
    for name, ok in checks:
        print(("PASS  " if ok else "FAIL  ") + name)
    print(f"\n{sum(ok for _, ok in checks)}/{len(checks)} checks passed")
