"""
sample.py - two decks for a first start, so the app isn't empty
===============================================================
A new user sees how Recall works before typing anything. The second
deck reviews this course.
"""

from __future__ import annotations

SAMPLE_DECKS = [
    ("Python basics", "Built-in types and everyday syntax", [
        ("What does len([3, 1, 4]) return?", "3"),
        ("Which built-in type is immutable: list, dict or tuple?", "tuple"),
        ("What does 7 // 2 evaluate to?", "3 (floor division)"),
        ("How do you write an f-string that shows the variable name?", 'f"Hello {name}"'),
        ("What is the value of bool([])?", "False: empty containers are falsy"),
        ("What does dict.get(key, default) do when the key is missing?", "Returns default instead of raising KeyError"),
        ("What keyword makes a function a generator?", "yield"),
        ("What does `with open(path) as f:` guarantee?", "The file is closed when the block ends, even after an error"),
    ]),
    ("Flet course review", "Ideas from Modules 05-19", [
        ("What does use_state return?", "The current value and a function that sets a new one"),
        ("Why give list rows key=item.id?", "So a row keeps its own state when rows are added, removed or reordered"),
        ("Where does a route component get shared data from?", "A context (use_context), because route components get no props"),
        ("Why are SQL values passed as ? placeholders?", "So input can never be run as SQL (injection), and quoting is done right"),
        ("What does a repository hide from the rest of the app?", "Where and how data is stored: SQL, files, memory"),
        ("Why should a long network call be async?", "So the screen keeps responding while the app waits"),
        ("What is a fake clock for?", "Tests that give the same answer on any day, without waiting"),
        ("What must stay the same for an Android update to install?", "The bundle id and the signing key"),
    ]),
]


def seed(service) -> int:
    """Add the sample decks through the service (so the same rules apply). Returns the cards added."""
    added = 0
    for name, description, cards in SAMPLE_DECKS:
        deck = service.create_deck(name, description)
        for front, back in cards:
            service.add_card(deck.id, front, back)
            added += 1
    return added
