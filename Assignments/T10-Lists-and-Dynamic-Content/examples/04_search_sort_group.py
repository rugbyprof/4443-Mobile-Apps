"""
Example 04 - Search, Sort, Group
================================
The list on screen is DERIVED from the data: filter it, sort it, group
it, then draw it. None of those steps change the data, and none of them
need state of their own. The only state is what the user chose:

    query, sort_by          (state)
        |
        v
    shown = sorted(c for c in SAMPLE if matches(c, query))     (derived)
    groups = group_by_initial(shown)                           (derived)

Search that forgives
    People type "chloe" for "Chloé" and "MUNOZ" for "Muñoz". fold() makes
    both sides lower case and strips the accents, then every word of the
    query must appear somewhere (name, phone or group), in any order:
    "novak ada" finds Ada Novak, and "work chl" finds the Chloés in Work.

Show WHY it matched
    The matching letters are drawn bold on a coloured background, using
    one Text made of several TextSpans:
        ft.Text(spans=[ft.TextSpan("Chl"), ft.TextSpan("oé", style=HIT), ...])

Group and jump
    Contacts are grouped by first letter, with a header per group. The
    letters down the right edge scroll to that header. scroll_to() finds
    it by its key:
        ft.Container(key=ft.ScrollKey("M"), ...)      the header
        await column.scroll_to(scroll_key="M")        the jump
    This only works in a Column(scroll=...). A ListView builds its rows
    lazily, so a header far down may not exist yet and can't be found.

use_memo
    use_memo(fn, [query, sort_by]) keeps the last result and only runs fn
    again when query or sort_by changes. For 40 contacts it makes no
    difference; for 40,000 it saves real work on every re-render.

Run it:
    flet run examples/04_search_sort_group.py
    python examples/04_search_sort_group.py --test
"""

import sys
import unicodedata
from itertools import groupby

import flet as ft
from contacts import SAMPLE, avatar

HIT = ft.TextStyle(
    weight=ft.FontWeight.BOLD,
    color=ft.Colors.ON_TERTIARY_CONTAINER,
    bgcolor=ft.Colors.TERTIARY_CONTAINER,
)


# ---------------------------------------------------------------- pure helpers
def fold(text):
    """'Chloé MUÑOZ' -> 'chloe munoz': lower case, accents removed."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def matches(contact, query):
    haystack = fold(f"{contact.name} {contact.phone} {contact.group}")
    return all(word in haystack for word in fold(query).split())


def sort_key(contact, sort_by):
    if sort_by == "last":
        return (fold(contact.last), fold(contact.first))
    return (fold(contact.first), fold(contact.last))


def group_by_initial(contacts, sort_by):
    """[(letter, [contacts...]), ...] from an already-sorted list."""
    def letter(c):
        return sort_key(c, sort_by)[0][:1].upper() or "#"
    return [(k, list(g)) for k, g in groupby(contacts, key=letter)]


def match_ranges(text, query):
    """Where the query words appear in text, as (start, end) pairs on the
    ORIGINAL text, so 'oe' in 'Chloé' gives [(3, 5)]."""
    folded, owner = "", []
    for i, ch in enumerate(text):
        f = fold(ch)
        folded += f
        owner += [i] * len(f)
    hits = []
    for word in fold(query).split():
        start = folded.find(word)
        while start != -1:
            hits.append((owner[start], owner[start + len(word) - 1] + 1))
            start = folded.find(word, start + 1)
    merged = []
    for start, end in sorted(hits):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


def highlight(text, query, **text_kwargs):
    spans, pos = [], 0
    for start, end in match_ranges(text, query):
        if start > pos:
            spans.append(ft.TextSpan(text[pos:start]))
        spans.append(ft.TextSpan(text[start:end], style=HIT))
        pos = end
    if pos < len(text):
        spans.append(ft.TextSpan(text[pos:]))
    return ft.Text(spans=spans, **text_kwargs)


# ---------------------------------------------------------------- UI
@ft.component
def ContactRow(contact, query):
    return ft.ListTile(
        leading=avatar(contact),
        title=highlight(contact.name, query),
        subtitle=highlight(f"{contact.phone} · {contact.group}", query),
        trailing=ft.Icon(ft.Icons.STAR, color=ft.Colors.TERTIARY, size=18) if contact.favourite else None,
    )


def section_header(letter):
    return ft.Container(
        key=ft.ScrollKey(letter),
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        padding=ft.Padding.symmetric(horizontal=16, vertical=4),
        content=ft.Text(letter, weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY),
    )


@ft.component
def App():
    query, set_query = ft.use_state("")
    sort_by, set_sort_by = ft.use_state("first")
    column = ft.use_ref(None)

    shown = ft.use_memo(
        lambda: sorted((c for c in SAMPLE if matches(c, query)), key=lambda c: sort_key(c, sort_by)),
        [query, sort_by],
    )
    groups = group_by_initial(shown, sort_by)

    def jump_to(letter):
        async def go(e):
            await column.current.scroll_to(scroll_key=letter, duration=300)
        return go

    search = ft.TextField(
        value=query,
        hint_text="Search name, phone or group",
        prefix_icon=ft.Icons.SEARCH,
        suffix_icon=ft.IconButton(ft.Icons.CLOSE, tooltip="Clear", on_click=lambda: set_query("")) if query else None,
        dense=True,
        border=ft.OutlineInputBorder(border_radius=24),
        on_change=lambda e: set_query(e.control.value),
    )

    if not shown:
        body = ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.SEARCH_OFF, size=56, color=ft.Colors.OUTLINE),
                    ft.Text(f"No one matches “{query}”", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                    ft.TextButton("Clear search", on_click=lambda: set_query("")),
                ],
            ),
        )
    else:
        rows = []
        for letter, people in groups:
            rows.append(section_header(letter))
            rows += [ContactRow(c, query, key=c.id) for c in people]
        body = ft.Row(
            expand=True,
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Column(
                    ref=column,
                    expand=True,
                    spacing=0,
                    scroll=ft.ScrollMode.AUTO,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=rows,
                ),
                ft.Column(  # the A-Z index
                    width=28,
                    spacing=0,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            content=ft.Text(letter, size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY),
                            width=28,
                            height=22,
                            alignment=ft.Alignment.CENTER,
                            on_click=jump_to(letter),
                        )
                        for letter, _ in groups
                    ],
                ),
            ],
        )

    return ft.View(
        route="/",
        padding=0,
        spacing=0,
        appbar=ft.AppBar(title=ft.Text("Find a contact"), center_title=False),
        controls=[
            ft.Container(
                padding=ft.Padding.only(left=16, right=16, top=8, bottom=8),
                content=ft.Column(
                    spacing=8,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        search,
                        ft.Row(
                            controls=[
                                ft.SegmentedButton(
                                    selected=[sort_by],
                                    segments=[
                                        ft.Segment(value="first", label=ft.Text("First name")),
                                        ft.Segment(value="last", label=ft.Text("Last name")),
                                    ],
                                    on_change=lambda e: set_sort_by(e.control.selected[0]),
                                ),
                                ft.Text(f"{len(shown)} of {len(SAMPLE)}", color=ft.Colors.ON_SURFACE_VARIANT),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                    ],
                ),
            ),
            body,
        ],
    )


def main(page: ft.Page):
    page.title = "Search, sort, group"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.GREEN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


def self_test():
    by_name = {c.name: c for c in SAMPLE}
    checks = [
        ("fold strips accents and case", fold("Chloé MUÑOZ") == "chloe munoz"),
        ("'chloe' finds Chloé", matches(by_name["Chloé Castillo"], "chloe")),
        ("words in any order", matches(by_name["Ada Novak"], "novak ada")),
        ("group words match too", matches(by_name["Chloé Castillo"], "work chl")),
        ("every word must match", not matches(by_name["Ada Novak"], "ada patel")),
        ("phone digits match", matches(by_name["Dev Novak"], "0103")),
        ("empty query matches all", all(matches(c, "  ") for c in SAMPLE)),
        ("ranges map back to accents", match_ranges("Chloé", "oe") == [(3, 5)]),
        ("overlapping ranges merge", match_ranges("Banana", "ana nan") == [(1, 6)]),
        ("groups by initial", [k for k, _ in group_by_initial(sorted(SAMPLE[:3], key=lambda c: sort_key(c, "first")), "first")] == ["A", "B", "C"]),
    ]
    for name, ok in checks:
        print("PASS" if ok else "FAIL", name)
    print(f"{sum(ok for _, ok in checks)}/{len(checks)} passed")


if __name__ == "__main__":
    if "--test" in sys.argv:
        self_test()
    else:
        ft.run(main)
