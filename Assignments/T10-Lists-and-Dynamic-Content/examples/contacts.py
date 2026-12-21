"""
contacts.py - Sample contacts (shared by this module's examples)
================================================================
Forty made-up people. The phone numbers use 555-0100 to 555-0199, a
range set aside for fiction, and the emails use example.com, a domain
set aside for examples. None of them reach anyone. A few names have
accents (Chloé, Inès, Muñoz) so that search can be tested (Example 04).

Each Contact is FROZEN: you never change one in place. To "edit" a
contact, make a new one with dataclasses.replace(), and put it in a new
tuple. Module 05 explained why: state changes must be NEW values, or the
screen can't tell anything changed.

    from contacts import SAMPLE, Contact
    SAMPLE[0].name          "Ada Patel"
    SAMPLE[0].initials      "AP"

Check it:
    python examples/contacts.py
"""

import unicodedata
from dataclasses import dataclass

import flet as ft

GROUPS = ("Family", "Friends", "Work", "Class")

FIRST = ["Ada", "Ben", "Chloé", "Dev", "Elena", "Femi", "Grace", "Hiro", "Inès", "Jonah",
         "Kai", "Lena", "Mateo", "Nadia", "Omar", "Priya", "Quinn", "Rosa", "Sam", "Tara"]
LAST = ["Okafor", "Lindqvist", "Moreau", "Patel", "Novak", "Adeyemi", "Kim", "Tanaka",
        "Silva", "Brennan", "Haddad", "Fischer", "Muñoz", "Ivanova", "Farouk", "Nair",
        "O'Neill", "Castillo", "Weber", "Mensah"]


@dataclass(frozen=True)
class Contact:
    id: int
    first: str
    last: str
    phone: str
    email: str
    group: str
    favourite: bool = False

    @property
    def name(self) -> str:
        return f"{self.first} {self.last}".strip()

    @property
    def initials(self) -> str:
        return "".join(part[0] for part in (self.first, self.last) if part).upper()


def _ascii(text: str) -> str:
    """'Muñoz' -> 'munoz', "O'Neill" -> 'oneill' (for the made-up emails)."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return plain.lower().replace("'", "")


def _make_sample() -> tuple:
    people = []
    for i in range(40):
        first = FIRST[i % 20]
        last = LAST[(i * 7 + 3 + i // 20) % 20]
        people.append(
            Contact(
                id=i + 1,
                first=first,
                last=last,
                phone=f"+1 940 555 01{i:02d}",
                email=f"{_ascii(first)}.{_ascii(last)}@example.com",
                group=GROUPS[i % 4],
                favourite=i in (2, 9, 17, 26),
            )
        )
    return tuple(people)


SAMPLE = _make_sample()

# Theme-safe avatar colours: (background, text) pairs of colour ROLES (Module 07).
AVATAR_COLOURS = [
    (ft.Colors.PRIMARY_CONTAINER, ft.Colors.ON_PRIMARY_CONTAINER),
    (ft.Colors.SECONDARY_CONTAINER, ft.Colors.ON_SECONDARY_CONTAINER),
    (ft.Colors.TERTIARY_CONTAINER, ft.Colors.ON_TERTIARY_CONTAINER),
]


def avatar(contact: Contact, radius: int = 20) -> ft.CircleAvatar:
    """A circle with the contact's initials. The colour comes from the name,
    so the same person always gets the same colour. (Python's hash() changes
    between runs, so add up the character codes instead.)"""
    bg, fg = AVATAR_COLOURS[sum(map(ord, contact.name)) % len(AVATAR_COLOURS)]
    return ft.CircleAvatar(content=ft.Text(contact.initials, color=fg, weight=ft.FontWeight.BOLD), bgcolor=bg, radius=radius)


def _is_frozen() -> bool:
    try:
        SAMPLE[0].first = "X"
    except AttributeError:  # dataclasses.FrozenInstanceError is an AttributeError
        return True
    return False


if __name__ == "__main__":
    checks = [
        ("40 contacts", len(SAMPLE) == 40),
        ("ids are unique", len({c.id for c in SAMPLE}) == 40),
        ("names are unique", len({c.name for c in SAMPLE}) == 40),
        ("all phones are in the fictional 555-01xx range", all(" 555 01" in c.phone for c in SAMPLE)),
        ("all emails are plain-ASCII @example.com", all(c.email.endswith("@example.com") and c.email.isascii() for c in SAMPLE)),
        ("initials", Contact(0, "Ada", "Okafor", "", "", "Work").initials == "AO" and Contact(0, "Cher", "", "", "", "Friends").initials == "C"),
        ("frozen: can't change in place", _is_frozen()),
    ]
    for name, ok in checks:
        print(("PASS  " if ok else "FAIL  ") + name)
    print(f"\n{sum(ok for _, ok in checks)}/{len(checks)} checks passed")
    print("e.g.", SAMPLE[0])
