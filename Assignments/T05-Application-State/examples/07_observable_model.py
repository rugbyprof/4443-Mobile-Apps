"""
Example 07 - A Model Class with @ft.observable
==============================================
Example 06 kept the cart as a dict in use_state and the rules for changing
it (add, remove) as functions inside App. That gets messy as the rules grow:
a maximum per item, discounts, "remove the line when it reaches 0"...

A cleaner design separates the MODEL from the VIEW:

  * MODEL: a normal Python class that holds the data and the rules.
           It knows nothing about buttons or screens.
  * VIEW:  components that show the model and call its methods.

@ft.observable (another decorator!) makes the model tell Flet when it
changes. Any component that holds it - in use_state, or as a prop -
re-runs after a change. So here, unlike Example 05, CHANGING the object
in place is correct:

    cart.add("apple")      # changes cart.lines -> Flet notices -> redraw

because the observable reports the change itself. No setter needed.

The model is plain Python, so you can test it without a screen:
    python examples/07_observable_model.py --demo

Run the app:
    flet run examples/07_observable_model.py
"""

import sys
from dataclasses import dataclass, field

import flet as ft

PRODUCTS = [
    {"id": "apple", "name": "Apple", "price": 0.50},
    {"id": "bread", "name": "Bread", "price": 2.25},
    {"id": "milk", "name": "Milk", "price": 1.80},
    {"id": "eggs", "name": "Eggs", "price": 3.10},
]
PRICE = {p["id"]: p["price"] for p in PRODUCTS}
MAX_PER_ITEM = 5


# ===========================================================================
# MODEL - data + rules. No Flet controls in here.
# ===========================================================================
@ft.observable
@dataclass
class Cart:
    lines: dict[str, int] = field(default_factory=dict)  # product id -> qty

    # ---- Derived values: properties, calculated when asked -----------------
    @property
    def count(self) -> int:
        return sum(self.lines.values())

    @property
    def total(self) -> float:
        return sum(PRICE[pid] * qty for pid, qty in self.lines.items())

    def qty(self, pid: str) -> int:
        return self.lines.get(pid, 0)

    def can_add(self, pid: str) -> bool:
        return self.qty(pid) < MAX_PER_ITEM

    # ---- Changes: the ONLY places the data is modified ---------------------
    def add(self, pid: str):
        if self.can_add(pid):
            self.lines[pid] = self.qty(pid) + 1

    def remove(self, pid: str):
        if pid in self.lines:
            if self.lines[pid] == 1:
                del self.lines[pid]  # a line never sits at 0
            else:
                self.lines[pid] -= 1

    def clear(self):
        self.lines.clear()


# ===========================================================================
# VIEW - components. They read the model and call its methods.
# ===========================================================================
@ft.component
def CartBar(cart: Cart):
    return ft.Container(
        padding=12,
        border_radius=12,
        bgcolor=ft.Colors.GREEN_50 if cart.count else ft.Colors.GREY_100,
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.SHOPPING_CART, badge=ft.Badge(label=str(cart.count), label_visible=cart.count > 0)),
                ft.Text(f"{cart.count} items" if cart.count != 1 else "1 item", expand=True),
                ft.Text(f"${cart.total:.2f}", size=18, weight=ft.FontWeight.BOLD),
            ]
        ),
    )


@ft.component
def ProductRow(product: dict, cart: Cart):
    pid = product["id"]
    qty = cart.qty(pid)
    return ft.Row(
        controls=[
            ft.Text(product["name"], expand=True),
            ft.Text(f"${product['price']:.2f}", width=50),
            ft.IconButton(ft.Icons.REMOVE, disabled=qty == 0, on_click=lambda: cart.remove(pid)),
            ft.Text(str(qty), width=20, text_align=ft.TextAlign.CENTER),
            ft.IconButton(ft.Icons.ADD, disabled=not cart.can_add(pid), on_click=lambda: cart.add(pid)),
        ]
    )


@ft.component
def App():
    # use_state(Cart): Flet calls Cart() ONCE, on the first run, and keeps
    # the same object after that. We never need the setter, so we ignore it.
    cart, _ = ft.use_state(Cart)

    return ft.Column(
        controls=[
            ft.Text("Observable model", size=24, weight=ft.FontWeight.BOLD),
            CartBar(cart),
            ft.Divider(),
            *[ProductRow(p, cart, key=p["id"]) for p in PRODUCTS],
            ft.Text(f"At most {MAX_PER_ITEM} of each item: the model enforces it.", size=12, color=ft.Colors.GREY_700),
            ft.Divider(),
            ft.TextButton("Empty cart", icon=ft.Icons.DELETE_OUTLINE, disabled=cart.count == 0, on_click=cart.clear),
        ]
    )


def main(page: ft.Page):
    page.title = "Observable model"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


# ===========================================================================
# The model without any screen
# ===========================================================================
def demo():
    cart = Cart()

    def listener(sender, field_name):  # this is how Flet finds out, too
        print(f"    (changed: {field_name})")

    cart.subscribe(listener)  # keep `listener` in a variable: Flet holds it weakly

    for step in ["add apple", "add apple", "add milk", "remove apple", "remove apple"]:
        action, pid = step.split()
        print(step)
        getattr(cart, action)(pid)
    print("lines:", dict(cart.lines), "count:", cart.count, f"total: ${cart.total:.2f}")

    print(f"add eggs x {MAX_PER_ITEM + 2}")
    for _ in range(MAX_PER_ITEM + 2):
        cart.add("eggs")
    print("eggs in cart:", cart.qty("eggs"), "(only 5 changes: the model refused the rest)")


if __name__ == "__main__":
    if "--demo" in sys.argv:
        demo()
    else:
        ft.run(main)
