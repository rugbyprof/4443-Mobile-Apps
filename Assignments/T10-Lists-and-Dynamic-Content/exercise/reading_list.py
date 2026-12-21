"""
Exercise 10 - Reading List
==========================
A small library of books, and a queue of what to read next.

    Library     search, sort by title / author / year, sections with
                headers, swipe left to delete (with Undo), + to queue a book
    Up next     the queue, in your order: drag to reorder, - to unqueue

    PART A - list helpers (plain Python, no screen)
        Finish A1-A7. Then check them:
            python exercise/reading_list.py --test
        All 10 checks must PASS before you start Part B.

    PART B - the app
        Finish B1-B5, then run it:
            flet run exercise/reading_list.py

Read the whole file first. The books, surname(), the self-test, App and
main are provided. The app's state (books, queue, query, sort) lives in
App, so it survives switching tabs; the tabs get what they need as props.
"""

import sys
import unicodedata
from dataclasses import dataclass
from itertools import groupby

import flet as ft


@dataclass(frozen=True)
class Book:
    id: int
    title: str
    author: str
    year: int


BOOKS = (
    Book(1, "Things Fall Apart", "Chinua Achebe", 1958),
    Book(2, "Pride and Prejudice", "Jane Austen", 1813),
    Book(3, "Jane Eyre", "Charlotte Brontë", 1847),
    Book(4, "The Master and Margarita", "Mikhail Bulgakov", 1967),
    Book(5, "One Hundred Years of Solitude", "Gabriel García Márquez", 1967),
    Book(6, "Frankenstein", "Mary Shelley", 1818),
    Book(7, "The Hobbit", "J. R. R. Tolkien", 1937),
    Book(8, "Nineteen Eighty-Four", "George Orwell", 1949),
    Book(9, "A Wrinkle in Time", "Madeleine L'Engle", 1962),
    Book(10, "Beloved", "Toni Morrison", 1987),
    Book(11, "Kindred", "Octavia E. Butler", 1979),
    Book(12, "Their Eyes Were Watching God", "Zora Neale Hurston", 1937),
    Book(13, "The Remains of the Day", "Kazuo Ishiguro", 1989),
    Book(14, "Dune", "Frank Herbert", 1965),
    Book(15, "Persepolis", "Marjane Satrapi", 2000),
    Book(16, "Norwegian Wood", "Haruki Murakami", 1987),
    Book(17, "Les Misérables", "Victor Hugo", 1862),
    Book(18, "Ficciones", "Jorge Luis Borges", 1944),
    Book(19, "The Name of the Rose", "Umberto Eco", 1980),
    Book(20, "Brave New World", "Aldous Huxley", 1932),
)
SORTS = ("title", "author", "year")


def surname(author: str) -> str:
    """The last word of the name: 'Charlotte Brontë' -> 'Brontë'. (Good
    enough for this list; real names are messier.)"""
    return author.split()[-1]


# ===========================================================================
# PART A - list helpers
# ===========================================================================


# ---- A1 -------------------------------------------------------------------
def fold(text: str) -> str:
    """Lower case with the accents removed, for comparing:
    fold("Les Misérables") == "les miserables".
    Hint: unicodedata.normalize("NFKD", text.casefold()) splits "é" into
    "e" plus an accent mark; drop every ch where unicodedata.combining(ch)."""
    # TODO A1
    return text


# ---- A2 -------------------------------------------------------------------
def title_key(title: str) -> str:
    """How a title SORTS: folded, and without a leading "the ", "a " or
    "an ", the way libraries file them:
        "The Hobbit" -> "hobbit"     "A Wrinkle in Time" -> "wrinkle in time"
    Careful: "Their Eyes..." and "Anna" don't start with an article."""
    # TODO A2
    return title


# ---- A3 -------------------------------------------------------------------
def matches(book: Book, query: str) -> bool:
    """True if EVERY word of the query appears in the title or the author,
    in any order, ignoring case and accents:
        "bronte jane" matches Jane Eyre (Charlotte Brontë).
    A blank query matches every book."""
    # TODO A3
    return False


# ---- A4 -------------------------------------------------------------------
def sort_books(books, by: str) -> list:
    """A NEW sorted list (the input is left alone). `by` is one of SORTS:
        "title"   by title_key
        "author"  by folded surname, then title_key
        "year"    by year, then title_key
    Hint: sorted(books, key=...) with a tuple as the key."""
    # TODO A4
    return list(books)


# ---- A5 -------------------------------------------------------------------
def section_of(book: Book, by: str) -> str:
    """The header a book is listed under:
        "title"   first letter of title_key, upper case   ("The Hobbit" -> "H")
        "author"  first letter of the folded surname      (Brontë -> "B")
        "year"    the decade                              (1847 -> "1840s")"""
    # TODO A5
    return "?"


# ---- A6 -------------------------------------------------------------------
def group_books(books, by: str) -> list:
    """Sort the books, then split them into sections, in order:
        [("B", [Beloved, Brave New World]), ("D", [Dune]), ...]
    Each section is (header, list of books). Hint: itertools.groupby
    groups neighbours with the same key, which is why you sort first."""
    # TODO A6
    return [("All", list(books))]


# ---- A7 -------------------------------------------------------------------
def move(items, old: int, new: int) -> tuple:
    """A NEW tuple with the item at `old` moved to `new`, the way
    ReorderableListView reports a drag (new is already adjusted):
        move(("a", "b", "c"), 0, 2) == ("b", "c", "a")"""
    # TODO A7
    return tuple(items)


# ===========================================================================
# Self-test for Part A (provided):  python exercise/reading_list.py --test
# ===========================================================================
def _test():
    results = []
    by_id = {b.id: b for b in BOOKS}

    def attempt(name, fn):
        try:
            ok = bool(fn())
        except Exception as error:
            name, ok = f"{name}  ({type(error).__name__}: {error})", False
        results.append(ok)
        print(("PASS  " if ok else "FAIL  ") + name)

    def titles(books):
        return [b.title for b in books]

    attempt("A1 fold(): case and accents", lambda: fold("Les Misérables") == "les miserables" and fold("BRONTË") == "bronte")
    attempt("A2 title_key(): drops a leading article", lambda: title_key("The Hobbit") == "hobbit" and title_key("A Wrinkle in Time") == "wrinkle in time" and title_key("An Ode") == "ode")
    attempt("A2 title_key(): only whole words", lambda: title_key("Their Eyes Were Watching God") == "their eyes were watching god" and title_key("Anna") == "anna")
    attempt("A3 matches(): any order, any case, accents", lambda: matches(by_id[3], "bronte jane") and matches(by_id[17], "MISERABLES") and matches(by_id[5], "garcia"))
    attempt("A3 matches(): every word; blank matches all", lambda: not matches(by_id[7], "hobbit orwell") and all(matches(b, "  ") for b in BOOKS))
    attempt("A4 sort_books('title'): articles ignored", lambda: titles(sort_books(BOOKS, "title"))[:6] == ["Beloved", "Brave New World", "Dune", "Ficciones", "Frankenstein", "The Hobbit"])
    attempt(
        "A4 sort_books('author'): by surname; input untouched",
        lambda: (s := sort_books(BOOKS, "author"))[0].author == "Chinua Achebe" and s[-1].author == "J. R. R. Tolkien"
        and isinstance(s, list) and BOOKS[0].id == 1,
    )
    attempt(
        "A4 sort_books('year'): oldest first, ties by title",
        lambda: (s := sort_books(BOOKS, "year"))[0].year == 1813 and s[-1].year == 2000
        and titles(s).index("Beloved") < titles(s).index("Norwegian Wood") and titles(s).index("The Hobbit") < titles(s).index("Their Eyes Were Watching God"),
    )
    attempt(
        "A5/A6 sections and groups",
        lambda: section_of(by_id[7], "title") == "H" and section_of(by_id[3], "author") == "B" and section_of(by_id[3], "year") == "1840s"
        and [h for h, _ in group_books(BOOKS, "year")][:3] == ["1810s", "1840s", "1860s"]
        and group_books(BOOKS, "title")[0] == ("B", [by_id[10], by_id[20]]),
    )
    attempt(
        "A7 move(): down, up, new tuple",
        lambda: move(("a", "b", "c", "d"), 0, 2) == ("b", "c", "a", "d") and move(("a", "b", "c", "d"), 3, 0) == ("d", "a", "b", "c")
        and isinstance(move(["a", "b"], 1, 0), tuple),
    )
    print(f"\n{sum(results)}/{len(results)} checks passed")


# ===========================================================================
# Provided: small pieces of UI
# ===========================================================================


def header(text: str) -> ft.Control:
    return ft.Container(
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        padding=ft.Padding.symmetric(horizontal=16, vertical=4),
        content=ft.Text(text, weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY),
    )


def empty_state(icon, title: str, text: str, button=None) -> ft.Control:
    return ft.Container(
        expand=True,
        alignment=ft.Alignment.CENTER,
        padding=24,
        content=ft.Column(
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(icon, size=56, color=ft.Colors.OUTLINE),
                ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_MEDIUM, text_align=ft.TextAlign.CENTER),
                ft.Text(text, color=ft.Colors.ON_SURFACE_VARIANT, text_align=ft.TextAlign.CENTER),
                *([button] if button else []),
            ],
        ),
    )


# ===========================================================================
# PART B - the app
# ===========================================================================


# ---- B1 -------------------------------------------------------------------
@ft.component
def BookRow(book: Book, queued: bool, on_toggle):
    """One book: a ListTile with
    * leading: ft.Icon(ft.Icons.MENU_BOOK, color=PRIMARY)
    * title: the title; subtitle: "Author · year"
    * trailing: an IconButton: PLAYLIST_ADD_CHECK (icon_color PRIMARY,
      tooltip "Unqueue") if queued, else PLAYLIST_ADD (tooltip "Queue");
      clicking calls on_toggle(book)
    * bgcolor=ft.Colors.SURFACE, so the swipe background stays hidden."""
    # TODO B1
    return ft.ListTile(title=ft.Text(book.title), subtitle=ft.Text("TODO B1", color=ft.Colors.ERROR))


# ---- B2 -------------------------------------------------------------------
def delete_book(book: Book, books: tuple, queue: tuple, set_books, set_queue):
    """Delete `book` from the library AND the queue (queue holds book ids),
    then show a SnackBar 'Deleted “Title”' with an "Undo" action:
        ft.context.page.show_dialog(ft.SnackBar(content=..., action="Undo", on_action=undo))
    Undo puts the book back at the SAME index in books and, if it was
    queued, at the same index in queue.
    * Remember both indexes BEFORE removing anything.
    * Use updater functions (set_books(lambda current: ...)), because Undo
      runs later, when books and queue may have changed.
    * Pressing Undo twice must not add the book twice."""
    # TODO B2
    return


# ---- B3 -------------------------------------------------------------------
@ft.component
def LibraryTab(books, queue, query, set_query, sort_by, set_sort_by, on_delete, on_toggle):
    """The library, top to bottom:
    * a search TextField: value=query, on_change calls set_query,
      prefix_icon SEARCH, hint "Search title or author"
    * a SegmentedButton with one Segment per name in SORTS (labels
      "Title", "Author", "Year"); on_change calls set_sort_by
    * the list: group_books() of the books that match the query, in an
      ft.Column(scroll=AUTO, expand=True, spacing=0,
      horizontal_alignment=STRETCH): header(title) for each section, then
      each book as
          ft.Dismissible(key=book.id, dismiss_direction=END_TO_START,
                         background=<ERROR_CONTAINER with a delete icon>,
                         on_dismiss=lambda e, b=book: on_delete(b),
                         content=BookRow(book, book.id in queue, on_toggle))
    * empty states (use empty_state()): no books at all ("Your library is
      empty"), or nothing matches (with a "Clear search" TextButton).
    Return an ft.Column(expand=True, horizontal_alignment=STRETCH,
    controls=[...]) of all that."""
    # TODO B3
    return ft.Text("TODO B3: the library", color=ft.Colors.ERROR)


# ---- B4 -------------------------------------------------------------------
@ft.component
def UpNextTab(books, queue, on_reorder, on_toggle):
    """The queue, in order. `queue` holds book ids; look each one up in
    `books`. If it's empty, empty_state(PLAYLIST_ADD, "Nothing queued",
    "Tap + on a book in the Library.").
    Otherwise an ft.ReorderableListView(expand=True,
    show_default_drag_handles=False, on_reorder=lambda e:
    on_reorder(e.old_index, e.new_index)) with one ListTile per book:
    * key=book.id
    * leading: ft.ReorderableDragHandle(content=ft.Icon(ft.Icons.DRAG_INDICATOR))
    * title: "1. Title" (its position, counting from 1); subtitle: author
    * trailing: IconButton REMOVE_CIRCLE_OUTLINE, tooltip "Unqueue",
      calls on_toggle(book)"""
    # TODO B4
    return ft.Text("TODO B4: the queue", color=ft.Colors.ERROR)


# ---- B5 -------------------------------------------------------------------
def tab_bar(tab: str, queued: int, on_change) -> ft.Control:
    """A SegmentedButton to switch tabs: segments "library" (label
    "Library", icon LOCAL_LIBRARY) and "next" (label "Up next (N)" with N
    = queued, icon PLAYLIST_PLAY). selected=[tab]; on_change calls
    on_change(<the selected value>). Wrap it in
    ft.Container(padding=ft.Padding.only(left=16, right=16, top=8)) so
    it doesn't touch the edges."""
    # TODO B5
    return ft.Text("TODO B5: the tabs", color=ft.Colors.ERROR)


# ===========================================================================
# Provided: the app
# ===========================================================================


@ft.component
def App():
    books, set_books = ft.use_state(BOOKS)
    queue, set_queue = ft.use_state((14, 3))  # book ids, in reading order
    query, set_query = ft.use_state("")
    sort_by, set_sort_by = ft.use_state("title")
    tab, set_tab = ft.use_state("library")

    def toggle(book):
        set_queue(lambda q: tuple(i for i in q if i != book.id) if book.id in q else q + (book.id,))

    def reorder(old, new):
        set_queue(lambda q: move(q, old, new))

    def delete(book):
        delete_book(book, books, queue, set_books, set_queue)

    if tab == "library":
        body = LibraryTab(books, queue, query, set_query, sort_by, set_sort_by, delete, toggle)
    else:
        body = UpNextTab(books, queue, reorder, toggle)

    return ft.View(
        route="/",
        padding=0,
        spacing=8,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(title=ft.Text("Reading list"), center_title=False),
        controls=[tab_bar(tab, len(queue), set_tab), body],
    )


def main(page: ft.Page):
    page.title = "Reading list"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test()
    else:
        ft.run(main)
