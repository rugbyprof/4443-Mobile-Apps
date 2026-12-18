from dataclasses import dataclass
import re

MAJORS = ("CS", "DS", "OTHER")

@dataclass(frozen=True)
class Registration:
    name: str
    email: str
    credits: int
    major: str


def validate(name, email, credits, major, confirmed):
    """Return (record, errors). Never mutate committed state."""
    errors = {}
    name = (name or "").strip()
    email = (email or "").strip()
    if not name or len(name) > 80:
        errors["name"] = "Enter a name (1–80 characters)."
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or len(email) > 254:
        errors["email"] = "Enter an email address."
    try:
        n = int((credits or "").strip())
        if not 1 <= n <= 18:
            raise ValueError
    except ValueError:
        errors["credits"] = "Enter a whole number from 1 to 18."
    if major not in MAJORS:
        errors["major"] = "Select a major."
    if major == "DS" and "credits" not in errors and n < 3:
        errors["credits"] = "This demo requires at least 3 credits for DS."
    if not confirmed:
        errors["confirmed"] = "Confirm that the information is correct."
    if errors:
        return None, errors
    return Registration(name, email, n, major), {}
