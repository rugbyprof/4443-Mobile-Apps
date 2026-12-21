"""
Exercise 05 - Movie Night Seat Picker
=====================================
Pick seats for a film, see the price add up, and book them.

    PART A - the model (plain Python, no screen)
        Finish the Booking class: A1-A5. Then check it:
            python exercise/seat_picker.py --test
        All 10 checks must PASS before you start Part B.

    PART B - the components
        Finish B1-B5, then run the app:
            flet run exercise/seat_picker.py

Read the whole file first. SeatMap, ScreenBar, Legend and Confirmation are
provided: they show you the patterns you need.
"""

import sys
from dataclasses import dataclass, field

import flet as ft

# ===========================================================================
# Settings (provided)
# ===========================================================================
ROWS = "ABCDEF"
SEATS_PER_ROW = 8
AISLE_AFTER = 4  # a gap between seat 4 and seat 5
MAX_SEATS = 6

# row letter -> (tier name, price)
TIERS = {
    "A": ("Front", 8.00),
    "B": ("Front", 8.00),
    "C": ("Middle", 11.00),
    "D": ("Middle", 11.00),
    "E": ("Back", 13.00),
    "F": ("Back", 13.00),
}

# showtime -> seats already sold to other people
SHOWTIMES = {
    "4:30 PM": frozenset({"A1", "A2", "C4", "C5", "F8"}),
    "7:00 PM": frozenset({"B3", "B4", "C3", "C4", "C5", "C6", "D4", "D5", "E1", "E2", "F4", "F5"}),
    "9:45 PM": frozenset({"E4", "E5", "F1"}),
}
FIRST_SHOWTIME = "7:00 PM"


def seat_price(seat: str) -> float:
    """seat_price("C5") -> 11.0   (the row letter decides the price)"""
    return TIERS[seat[0]][1]


@dataclass(frozen=True)
class Ticket:
    """What book() returns: a snapshot that never changes."""

    showtime: str
    seats: tuple
    total: float


# ===========================================================================
# PART A - the model
# ===========================================================================
@ft.observable
@dataclass
class Booking:
    showtime: str = FIRST_SHOWTIME
    selected: list[str] = field(default_factory=list)  # seats picked, in click order
    message: str = ""  # feedback for the user, "" when all is well
    sold: dict[str, list[str]] = field(default_factory=dict)  # seats booked IN THIS APP, per showtime

    @property
    def taken(self) -> set[str]:
        """Seats nobody can pick for the current showtime (provided)."""
        return set(SHOWTIMES[self.showtime]) | set(self.sold.get(self.showtime, []))

    # ---- A1 ----------------------------------------------------------------
    def status(self, seat: str) -> str:
        """Return "taken", "selected" or "free"."""
        # TODO A1
        return "free"

    # ---- A2 ----------------------------------------------------------------
    def toggle(self, seat: str):
        """Pick or un-pick a seat, following the rules:
        * taken:      don't change anything; message = "<seat> is already taken"
        * selected:   un-pick it; message = ""
        * MAX_SEATS already picked: don't pick it;
                      message = f"You can pick at most {MAX_SEATS} seats"
        * otherwise:  pick it (add to the END of selected); message = ""
        """
        # TODO A2
        pass

    # ---- A3 ----------------------------------------------------------------
    @property
    def count(self) -> int:
        """How many seats are picked. DERIVED: calculate it, don't store it."""
        return 0  # TODO A3

    @property
    def total(self) -> float:
        """The price of the picked seats. DERIVED as well. Use seat_price()."""
        return 0.0  # TODO A3

    # ---- A4 ----------------------------------------------------------------
    def change_showtime(self, showtime: str):
        """Switch showtime. Picked seats belong to the old showtime,
        so clear them, and clear the message."""
        pass  # TODO A4

    # ---- A5 ----------------------------------------------------------------
    def book(self) -> Ticket:
        """Book the picked seats:
        1. make a Ticket (showtime, seats in sorted order as a tuple, total)
        2. add the seats to self.sold for this showtime, so they show as taken
        3. clear the selection and the message
        4. return the Ticket
        """
        # TODO A5
        return None


# ===========================================================================
# Self-test for Part A (provided):  python exercise/seat_picker.py --test
# ===========================================================================
def _test():
    results = []

    def check(name, condition):
        results.append(bool(condition))
        print(("PASS  " if condition else "FAIL  ") + name)

    def attempt(name, fn):
        try:
            check(name, fn())
        except Exception as error:  # a crash counts as a fail, not the end of the test
            check(f"{name}  ({type(error).__name__}: {error})", False)

    def fresh(showtime=FIRST_SHOWTIME):
        return Booking(showtime=showtime)

    def t1():
        b = fresh()
        b.selected.append("A1")
        return (b.status("A1"), b.status("B3"), b.status("A2")) == ("selected", "taken", "free")

    def t2():
        b = fresh()
        b.toggle("A1")
        return b.selected == ["A1"] and b.message == ""

    def t3():
        b = fresh()
        b.toggle("A1")
        b.toggle("A2")
        b.toggle("A1")
        return b.selected == ["A2"]

    def t4():
        b = fresh()
        b.toggle("C4")
        return b.selected == [] and "C4" in b.message

    def t5():
        b = fresh()
        for n in range(1, MAX_SEATS + 2):
            b.toggle(f"A{n}")
        return b.count == MAX_SEATS and str(MAX_SEATS) in b.message and "A7" not in b.selected

    def t6():
        b = fresh()
        b.toggle("C4")  # taken: sets a message
        b.toggle("A1")  # fine: clears it
        return b.message == "" and b.selected == ["A1"]

    def t7():
        b = fresh()
        for seat in ["A1", "C1", "E8"]:
            b.toggle(seat)
        return b.count == 3 and abs(b.total - 32.0) < 0.001

    def t8():
        b = fresh()
        b.toggle("A1")
        b.toggle("C4")
        b.change_showtime("9:45 PM")
        return b.showtime == "9:45 PM" and b.selected == [] and b.message == "" and b.status("C4") == "free"

    def t9():
        b = fresh()
        for seat in ["E8", "A6", "C1"]:
            b.toggle(seat)
        ticket = b.book()
        return (
            isinstance(ticket, Ticket)
            and ticket.seats == ("A6", "C1", "E8")
            and abs(ticket.total - 32.0) < 0.001
            and b.selected == []
        )

    def t10():
        b = fresh()
        b.toggle("A6")
        b.book()
        now_taken = b.status("A6") == "taken"
        b.change_showtime("4:30 PM")
        return now_taken and b.status("A6") == "free"

    attempt("A1 status(): taken / selected / free", t1)
    attempt("A2 toggle(): picks a free seat", t2)
    attempt("A2 toggle(): un-picks a picked seat", t3)
    attempt("A2 toggle(): refuses a taken seat, with a message naming it", t4)
    attempt(f"A2 toggle(): refuses seat {MAX_SEATS + 1}, with a message", t5)
    attempt("A2 toggle(): a good pick clears an old message", t6)
    attempt("A3 count and total are right (8 + 11 + 13 = 32)", t7)
    attempt("A4 change_showtime(): clears picks and message", t8)
    attempt("A5 book(): returns a Ticket with sorted seats and total", t9)
    attempt("A5 book(): booked seats become taken, for that showtime only", t10)

    print(f"\n{sum(results)}/{len(results)} checks passed")


# ===========================================================================
# PART B - the components
# ===========================================================================
BookingContext = ft.create_context(None)

SEAT_COLORS = {  # status -> (background, icon colour)
    "free": (ft.Colors.GREY_200, ft.Colors.GREY_700),
    "selected": (ft.Colors.GREEN_600, ft.Colors.WHITE),
    "taken": (ft.Colors.GREY_500, ft.Colors.GREY_300),
}


# ---- B1 -------------------------------------------------------------------
@ft.component
def Seat(seat_id: str):
    """One seat. Read the booking from BookingContext; colour it by its
    status (SEAT_COLORS); a click calls booking.toggle() - even on a taken
    seat, because the MODEL decides what's allowed (and sets the message).
    Tooltip: seat id and price, e.g. "C5 · $11.00"."""
    # TODO B1: replace this grey box. Start with:
    #     booking = ft.use_context(BookingContext)
    return ft.Container(width=32, height=32, border_radius=6, bgcolor=ft.Colors.GREY_200)


# ---- provided -------------------------------------------------------------
@ft.component
def ScreenBar():
    return ft.Container(
        height=8,
        margin=ft.Margin.only(left=40, right=40, bottom=4),
        border_radius=4,
        bgcolor=ft.Colors.INDIGO_200,
        tooltip="The screen",
    )


@ft.component
def SeatMap():
    rows = []
    for letter in ROWS:
        seats = []
        for n in range(1, SEATS_PER_ROW + 1):
            seat_id = f"{letter}{n}"
            seats.append(Seat(seat_id, key=seat_id))  # key: identity, not position
            if n == AISLE_AFTER:
                seats.append(ft.Container(width=12))  # the aisle
        tier, price = TIERS[letter]
        rows.append(
            ft.Row(
                spacing=4,
                alignment=ft.MainAxisAlignment.CENTER,
                controls=[
                    ft.Text(letter, width=16, weight=ft.FontWeight.BOLD),
                    *seats,
                    ft.Text(f"${price:.0f}", width=28, size=12, color=ft.Colors.GREY_700),
                ],
            )
        )
    return ft.Column(spacing=4, controls=[ScreenBar(), *rows])


@ft.component
def Legend():
    def item(status, label):
        background, icon_color = SEAT_COLORS[status]
        return ft.Row(
            tight=True,
            spacing=4,
            controls=[
                ft.Container(
                    width=18,
                    height=18,
                    border_radius=4,
                    bgcolor=background,
                    content=ft.Icon(ft.Icons.EVENT_SEAT, size=12, color=icon_color),
                ),
                ft.Text(label, size=12),
            ],
        )

    return ft.Row(
        alignment=ft.MainAxisAlignment.CENTER,
        controls=[item("free", "Free"), item("selected", "Yours"), item("taken", "Taken")],
    )


# ---- B2 -------------------------------------------------------------------
@ft.component
def ShowtimePicker():
    """A SegmentedButton with one segment per showtime. It shows the
    booking's CURRENT showtime as selected; changing it calls
    booking.change_showtime(...)."""
    # TODO B2
    return ft.Text("TODO B2: showtime picker", color=ft.Colors.RED)


# ---- B3 -------------------------------------------------------------------
@ft.component
def Summary(on_book):
    """Shows: the message (red, only when there is one), how many seats and
    which ones (sorted), the total, and a Book button that is disabled when
    nothing is picked. The button calls on_book (a prop from App)."""
    # TODO B3
    return ft.Text("TODO B3: summary and Book button", color=ft.Colors.RED)


# ---- provided -------------------------------------------------------------
@ft.component
def Confirmation(ticket: Ticket, on_done):
    return ft.Column(
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Icon(ft.Icons.CONFIRMATION_NUMBER, size=72, color=ft.Colors.INDIGO),
            ft.Text("Enjoy the film!", size=24, weight=ft.FontWeight.BOLD),
            ft.Text(f"{ticket.showtime}  ·  seats {', '.join(ticket.seats)}", size=16),
            ft.Text(f"Paid ${ticket.total:.2f}", size=16),
            ft.Button("Book more seats", icon=ft.Icons.EVENT_SEAT, on_click=on_done),
        ],
    )


# ---- B4 and B5 ------------------------------------------------------------
@ft.component
def App():
    booking, _ = ft.use_state(Booking)

    # TODO B4: add state for the last Ticket (None while picking).

    # TODO B5: book() calls booking.book() and keeps the Ticket it returns.
    #          In build(): while there is a Ticket, show
    #          Confirmation(ticket, on_done=...) instead of the picker;
    #          "Book more seats" goes back to picking.
    def book():
        pass

    def build():
        screen = ft.Column(
            spacing=14,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[ShowtimePicker(), SeatMap(), Legend(), ft.Divider(), Summary(on_book=book)],
        )
        return ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[ft.Text("Movie Night", size=26, weight=ft.FontWeight.BOLD), screen],
        )

    return BookingContext(booking, build)


def main(page: ft.Page):
    page.title = "Movie Night"
    page.padding = 16
    page.theme_mode = ft.ThemeMode.LIGHT
    page.scroll = ft.ScrollMode.AUTO
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test()
    else:
        ft.run(main)
