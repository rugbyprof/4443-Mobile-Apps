"""
forms.py - from what was typed to values, with a message per field
==================================================================
Every form in Recall goes through here (Module 06). Each function takes
the text of the fields and returns (values, errors): errors is a dict
{field: message}, empty when everything is fine, with EVERY problem in
it at once, so the user fixes them all in one go.

The limits are here too, in one place, so the screens can show them
(max_length=) and the tests can check them on the line and one past it.
"""

from __future__ import annotations

NAME_MAX = 40
DESCRIPTION_MAX = 120
FRONT_MAX = 200
BACK_MAX = 500
NEW_PER_DAY_MAX = 100


def clean(text) -> str:
    """Trim the ends and turn every run of spaces, tabs or newlines inside into ONE space."""
    return " ".join(str(text or "").split())


def deck_fields(fields: dict) -> tuple[dict, dict]:
    """{'name', 'description'} -> ({'name', 'description'}, errors)."""
    name, description = clean(fields.get("name")), clean(fields.get("description"))
    errors = {}
    if not name:
        errors["name"] = "Give the deck a name"
    elif len(name) > NAME_MAX:
        errors["name"] = f"At most {NAME_MAX} characters ({len(name)} now)"
    if len(description) > DESCRIPTION_MAX:
        errors["description"] = f"At most {DESCRIPTION_MAX} characters ({len(description)} now)"
    return {"name": name, "description": description}, errors


def card_fields(fields: dict) -> tuple[dict, dict]:
    """{'front', 'back'} -> ({'front', 'back'}, errors). Line breaks in the answer are kept."""
    front = clean(fields.get("front"))
    back = "\n".join(clean(line) for line in str(fields.get("back") or "").strip().splitlines()).strip()
    errors = {}
    if not front:
        errors["front"] = "Write the question"
    elif len(front) > FRONT_MAX:
        errors["front"] = f"At most {FRONT_MAX} characters ({len(front)} now)"
    if not back:
        errors["back"] = "Write the answer"
    elif len(back) > BACK_MAX:
        errors["back"] = f"At most {BACK_MAX} characters ({len(back)} now)"
    return {"front": front, "back": back}, errors


def settings_fields(fields: dict) -> tuple[dict, dict]:
    """{'new_per_day', 'library_url'} -> ({'new_per_day': int, 'library_url': str}, errors)."""
    errors, values = {}, {}
    text = clean(fields.get("new_per_day"))
    if not (text.isascii() and text.isdigit()):
        errors["new_per_day"] = f"A whole number from 0 to {NEW_PER_DAY_MAX}"
    elif int(text) > NEW_PER_DAY_MAX:
        errors["new_per_day"] = f"At most {NEW_PER_DAY_MAX} a day"
    else:
        values["new_per_day"] = int(text)
    url = clean(fields.get("library_url")).rstrip("/")
    if url and not url.lower().startswith(("http://", "https://")):
        errors["library_url"] = "Start with https:// (or http:// for a test server)"
    elif " " in url:
        errors["library_url"] = "An address can't contain spaces"
    else:
        values["library_url"] = url
    return values, errors
