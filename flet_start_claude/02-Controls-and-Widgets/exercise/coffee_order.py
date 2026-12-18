"""
Exercise 02 - Campus Coffee
===========================
Build a coffee-ordering screen that uses every family of controls from this
module. Full instructions are in the "Exercise" section of README.md.

Run the app:
    flet run exercise/coffee_order.py

Check your price calculation (no window, just tests):
    python exercise/coffee_order.py --test
"""

import sys

import flet as ft

# ---- Menu data (prices in dollars) --------------------------------------------
DRINKS = {
    "Espresso": 2.50,
    "Latte": 3.75,
    "Cappuccino": 3.50,
    "Mocha": 4.25,
    "Chai Latte": 3.95,
    "Hot Chocolate": 3.00,
}
SIZE_UPCHARGE = {"S": 0.00, "M": 0.50, "L": 1.00}
MILK_UPCHARGE = {"Whole": 0.00, "Oat": 0.60, "Almond": 0.60, "None": 0.00}
EXTRAS = {"Extra shot": 0.75, "Vanilla syrup": 0.50, "Whipped cream": 0.40}
ICED_UPCHARGE = 0.30
OWN_CUP_DISCOUNT = 0.25
SWEETNESS = ["None", "Light", "Regular", "Sweet", "Very sweet"]


# ---- Pure logic: no Flet in here ----------------------------------------------------
def calculate_total(order: dict) -> float:
    """
    Price of one order. `order` looks like:
        {"drink": "Latte", "size": "M", "milk": "Oat",
         "extras": ["Extra shot"], "iced": False, "own_cup": False,
         "quantity": 1, ...}

    price of ONE drink = drink + size + milk + sum(extras)
                         + iced upcharge (if iced) - own cup discount (if own_cup)
    total = price of one drink * quantity, rounded to 2 decimal places
    """
    # TODO 1: implement this, then run:  python exercise/coffee_order.py --test
    return 0.0


# ---- UI -------------------------------------------------------------------------------
def main(page: ft.Page):
    page.title = "Campus Coffee"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH

    # TODO 2: create the input controls (see README for the full list):
    #   name (TextField), drink (Dropdown built from DRINKS),
    #   size (SegmentedButton S/M/L), milk (RadioGroup built from MILK_UPCHARGE),
    #   extras (one Chip per EXTRAS key), iced (Switch), own_cup (Checkbox),
    #   sweetness (discrete Slider over SWEETNESS), quantity (Text + two IconButtons)

    # TODO 3: create the output controls: a total Text, a Place order FilledButton,
    #   a Start over OutlinedButton, and a receipt area (e.g. a Container).

    def read_order() -> dict:
        # TODO 4: return a dict with the current value of every input
        #   (same keys as in calculate_total's docstring, plus "name" and "sweetness").
        return {}

    def refresh(e=None):
        # TODO 5: recalculate the total from read_order(), and enable the
        #   Place order button only when a name AND a drink have been entered.
        page.update()

    # TODO 6: connect every input's change event to refresh
    #   (watch out: Dropdown uses on_select, Chip uses on_select).

    # TODO 7: place_order(e) shows a receipt; start_over(e) resets every input.

    page.appbar = ft.AppBar(title=ft.Text("Campus Coffee"))
    page.add(
        ft.Text("TODO: build the order form"),
    )
    refresh()


# ---- Self-test for calculate_total (provided, don't change) -----------------------------
def _test():
    base = {"name": "Test", "sweetness": "Regular"}
    cases = [
        ({"drink": "Latte", "size": "M", "milk": "Oat", "extras": ["Extra shot"],
          "iced": False, "own_cup": False, "quantity": 1}, 5.60),
        ({"drink": "Espresso", "size": "S", "milk": "None", "extras": [],
          "iced": True, "own_cup": True, "quantity": 2}, 5.10),
        ({"drink": "Mocha", "size": "L", "milk": "Whole", "extras": ["Vanilla syrup", "Whipped cream"],
          "iced": False, "own_cup": False, "quantity": 3}, 18.45),
    ]
    for order, expected in cases:
        got = calculate_total(base | order)
        status = "PASS" if abs(got - expected) < 0.005 else "FAIL"
        print(f"{status}: {order['quantity']} x {order['size']} {order['drink']} -> {got:.2f} (expected {expected:.2f})")


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test()
    else:
        ft.run(main)
