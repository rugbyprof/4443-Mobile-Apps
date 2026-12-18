"""
tokens.py - Design tokens for Example 06
========================================
A DESIGN TOKEN is a named design decision: "small spacing is 8",
"cards have 16-pixel corners", "the brand colour is teal". Screens use
the NAMES (t.space_m, t.radius_card), never the raw numbers.

Why bother?
  * Consistency: there are only five spacings, so screens can't drift
    into 13 here and 15 there.
  * Change in one place: edit a token and every screen follows.
  * Swappable sets: this file has three complete sets. Example 06
    switches between them at run time.

This file is plain Python (no Flet), so it's easy to read and test:
    python examples/tokens.py
"""

from dataclasses import dataclass


@dataclass(frozen=True)  # frozen: tokens are decisions, not state; nobody changes them at run time
class Tokens:
    name: str
    seed: str          # the theme's seed colour
    # spacing scale, smallest to largest
    space_xs: int
    space_s: int
    space_m: int
    space_l: int
    space_xl: int
    # shape
    radius_small: int  # chips, small buttons
    radius_card: int   # cards and panels
    # depth
    card_border: bool  # outline cards with a border...
    card_shadow: int   # ...or lift them with a shadow (blur radius; 0 = none)
    font: str | None = None  # None = the platform's default font


CALM = Tokens(
    name="Calm",
    seed="#00897B",
    space_xs=4, space_s=8, space_m=16, space_l=24, space_xl=32,
    radius_small=8, radius_card=16,
    card_border=True, card_shadow=0,
)

COMPACT = Tokens(
    name="Compact",
    seed="#455A64",
    space_xs=2, space_s=4, space_m=8, space_l=12, space_xl=16,
    radius_small=4, radius_card=6,
    card_border=True, card_shadow=0,
)

PLAYFUL = Tokens(
    name="Playful",
    seed="#D81B60",
    space_xs=4, space_s=10, space_m=18, space_l=28, space_xl=36,
    radius_small=20, radius_card=28,
    card_border=False, card_shadow=14,
    font="Atkinson",
)

ALL = [CALM, COMPACT, PLAYFUL]


def check(t: Tokens) -> list[str]:
    """Problems with a token set; [] means it's fine."""
    problems = []
    scale = [t.space_xs, t.space_s, t.space_m, t.space_l, t.space_xl]
    if scale != sorted(set(scale)):
        problems.append(f"{t.name}: the spacing scale must strictly increase: {scale}")
    if t.radius_small > t.radius_card:
        problems.append(f"{t.name}: small radius is bigger than the card radius")
    if not (t.seed.startswith("#") and len(t.seed) == 7):
        problems.append(f"{t.name}: seed must look like #RRGGBB")
    return problems


if __name__ == "__main__":
    for t in ALL:
        print(f"{t.name:8} {check(t) or 'ok'}")
