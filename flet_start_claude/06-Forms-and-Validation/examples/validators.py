"""
validators.py - Reusable validation functions (no Flet in here)
===============================================================
Examples 02-08 import this file:   from validators import email, required

Every validator follows ONE rule, so they're easy to combine:

    takes a value  ->  returns ""            if the value is fine
                       returns "a message"   saying what to fix

Messages say how to FIX the problem ("Use at least 8 characters"),
not just that something is wrong ("Invalid password").

Because they're plain functions, you can test them without a screen:
    python examples/validators.py
"""

import datetime
import re

# A practical email check: something@something.something, no spaces.
# (A perfect email regex doesn't exist. The real test is sending an email.)
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
USERNAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")


# ---------------------------------------------------------------------------
# Combining
# ---------------------------------------------------------------------------
def first_error(*messages: str) -> str:
    """Return the first non-empty message, or "".

    first_error(required(v, "Email"), email(v))
    -> "Email is required" if v is empty, otherwise email()'s answer.
    """
    for message in messages:
        if message:
            return message
    return ""


# ---------------------------------------------------------------------------
# Text
# ---------------------------------------------------------------------------
def required(value, label: str = "This field") -> str:
    if value is None or (isinstance(value, str) and not value.strip()) or value is False:
        return f"{label} is required"
    return ""


def min_length(value: str, n: int, label: str = "This field") -> str:
    return f"{label} needs at least {n} characters" if len(value.strip()) < n else ""


def max_length(value: str, n: int, label: str = "This field") -> str:
    return f"{label} can have at most {n} characters" if len(value.strip()) > n else ""


def email(value: str) -> str:
    value = value.strip()
    if not value:
        return ""  # emptiness is required()'s job: keep validators single-purpose
    if "@" not in value:
        return "An email address needs an @"
    if not EMAIL_PATTERN.match(value):
        return "Check the email address, e.g. name@example.com"
    return ""


def username(value: str) -> str:
    value = value.strip()
    if not value:
        return ""
    if not 3 <= len(value) <= 16:
        return "Use 3 to 16 characters"
    if not USERNAME_PATTERN.match(value):
        return "Start with a letter; then letters, digits or _"
    return ""


# Each rule: (what the user sees, test). Example 06 shows them as a checklist.
PASSWORD_RULES = [
    ("At least 8 characters", lambda p: len(p) >= 8),
    ("An uppercase letter", lambda p: any(c.isupper() for c in p)),
    ("A lowercase letter", lambda p: any(c.islower() for c in p)),
    ("A digit", lambda p: any(c.isdigit() for c in p)),
]


def password(value: str) -> str:
    for label, ok in PASSWORD_RULES:
        if not ok(value):
            return f"Password needs: {label.lower()}"
    return ""


def matches(value: str, other: str, message: str = "The two values don't match") -> str:
    return message if value != other else ""


# ---------------------------------------------------------------------------
# Numbers: text in, (number, error) out
# ---------------------------------------------------------------------------
def to_int(text: str, label: str = "This field"):
    """Convert text to an int. Returns (number, "") or (None, message)."""
    text = text.strip().replace(",", "")
    if not text:
        return None, f"{label} is required"
    try:
        return int(text), ""
    except ValueError:
        return None, f"{label} must be a whole number"


def to_float(text: str, label: str = "This field"):
    """Convert text to a float. Returns (number, "") or (None, message)."""
    text = text.strip().replace(",", "").lstrip("$")
    if not text:
        return None, f"{label} is required"
    try:
        return float(text), ""
    except ValueError:
        return None, f"{label} must be a number"


def in_range(number, low, high, label: str = "This field") -> str:
    return f"{label} must be between {low} and {high}" if not low <= number <= high else ""


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------
def age_on(birthday: datetime.date, today: datetime.date) -> int:
    """Whole years between birthday and today."""
    had_birthday = (today.month, today.day) >= (birthday.month, birthday.day)
    return today.year - birthday.year - (0 if had_birthday else 1)


def at_least_age(birthday, years: int, today: datetime.date | None = None) -> str:
    if birthday is None:
        return ""
    today = today or datetime.date.today()
    if birthday > today:
        return "That date is in the future"
    return f"You must be at least {years}" if age_on(birthday, today) < years else ""


# ---------------------------------------------------------------------------
# Self-test:  python examples/validators.py
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    checks = [
        (required("  ", "Name"), "Name is required"),
        (required("Ada", "Name"), ""),
        (required(False, "Terms"), "Terms is required"),
        (email(""), ""),
        (email("ada.example.com"), "An email address needs an @"),
        (email("ada@example"), "Check the email address, e.g. name@example.com"),
        (email(" ada@example.com "), ""),
        (username("2cool"), "Start with a letter; then letters, digits or _"),
        (username("ab"), "Use 3 to 16 characters"),
        (username("ada_l"), ""),
        (password("abc"), "Password needs: at least 8 characters"),
        (password("abcdefgh"), "Password needs: an uppercase letter"),
        (password("Abcdefg1"), ""),
        (first_error(required("", "Email"), email("")), "Email is required"),
        (to_int("1,200", "Qty"), (1200, "")),
        (to_int("12.5", "Qty"), (None, "Qty must be a whole number")),
        (to_float("$4.50", "Price"), (4.5, "")),
        (in_range(0, 1, 10, "People"), "People must be between 1 and 10"),
        (age_on(datetime.date(2010, 6, 15), datetime.date(2026, 6, 14)), 15),
        (age_on(datetime.date(2010, 6, 15), datetime.date(2026, 6, 15)), 16),
        (at_least_age(datetime.date(2015, 1, 1), 13, datetime.date(2026, 1, 1)), "You must be at least 13"),
    ]
    failed = 0
    for got, expected in checks:
        if got != expected:
            failed += 1
            print(f"FAIL  got {got!r}, expected {expected!r}")
    print(f"{len(checks) - failed}/{len(checks)} checks passed")
