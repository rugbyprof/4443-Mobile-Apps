"""
clubs.py - Campus clubs data (shared by Examples 01-06)
=======================================================
A few student clubs, each with upcoming events. Every club and event has
a short `id` that is safe to put in a route:

    /clubs/chess            the Chess club
    /clubs/chess/events/2   the Chess club's event 2

`find_club` and `find_event` return None for an id that doesn't exist.
Routes come from outside your code (a link, a bookmark, a typed URL),
so a screen must always be ready for an id that isn't there.

Check it:
    python examples/clubs.py
"""

from dataclasses import dataclass

import flet as ft


@dataclass(frozen=True)
class Event:
    id: str
    title: str
    when: str
    where: str


@dataclass(frozen=True)
class Club:
    id: str
    name: str
    icon: ft.IconData
    category: str
    members: int
    meets: str
    about: str
    events: tuple = ()


CLUBS = [
    Club("chess", "Chess Club", ft.Icons.EXTENSION, "Games", 24, "Tuesdays 18:00, Library room 2",
         "Casual and rated games for every level. Boards provided; bring a friend.",
         (Event("1", "Beginners' night", "Tue 14 Jan, 18:00", "Library room 2"),
          Event("2", "Blitz tournament", "Sat 25 Jan, 10:00", "Student centre"))),
    Club("robotics", "Robotics Society", ft.Icons.PRECISION_MANUFACTURING, "Tech", 31, "Thursdays 17:30, Bolin 104",
         "Build, program and race small robots. No experience needed.",
         (Event("1", "Soldering 101", "Thu 16 Jan, 17:30", "Bolin 104"),
          Event("2", "Line-follower race", "Fri 7 Feb, 16:00", "Gym"),
          Event("3", "Arduino workshop", "Thu 20 Feb, 17:30", "Bolin 104"))),
    Club("hiking", "Hiking Club", ft.Icons.HIKING, "Outdoors", 45, "Saturdays, meet at the bus stop 07:30",
         "Day hikes in the hills, with car-sharing. Boots matter more than fitness.",
         (Event("1", "Lake loop (8 km)", "Sat 18 Jan, 07:30", "Bus stop"),)),
    Club("film", "Film Society", ft.Icons.MOVIE, "Arts", 52, "Fridays 19:00, Lecture hall B",
         "A film every week, and a short chat afterwards for anyone who wants one.",
         (Event("1", "Silent comedy night", "Fri 17 Jan, 19:00", "Lecture hall B"),
          Event("2", "Student shorts", "Fri 31 Jan, 19:00", "Lecture hall B"))),
    Club("code", "Code Club", ft.Icons.CODE, "Tech", 38, "Wednesdays 16:00, Bolin 220",
         "Weekly puzzles, hack nights and help with side projects.",
         (Event("1", "Hack night", "Wed 15 Jan, 16:00", "Bolin 220"),
          Event("2", "Flet app jam", "Sat 1 Feb, 10:00", "Bolin 220"))),
]
BY_ID = {club.id: club for club in CLUBS}


def find_club(club_id: str | None) -> Club | None:
    return BY_ID.get(club_id or "")


def find_event(club: Club | None, event_id: str | None) -> Event | None:
    if club is None:
        return None
    return next((e for e in club.events if e.id == event_id), None)


if __name__ == "__main__":
    checks = [
        ("find_club('chess') is the Chess Club", find_club("chess").name == "Chess Club"),
        ("find_club('knitting') is None", find_club("knitting") is None),
        ("find_club(None) is None", find_club(None) is None),
        ("find_event(chess, '2') is the blitz", find_event(find_club("chess"), "2").title == "Blitz tournament"),
        ("find_event(chess, '9') is None", find_event(find_club("chess"), "9") is None),
        ("find_event(None, '1') is None", find_event(None, "1") is None),
        ("ids are unique", len(BY_ID) == len(CLUBS)),
    ]
    for name, ok in checks:
        print(("PASS  " if ok else "FAIL  ") + name)
    print(f"\n{sum(ok for _, ok in checks)}/{len(checks)} checks passed")
