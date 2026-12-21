"""
Example 08 - Sharing State with Context
=======================================
Lifting state up (Example 06) has a cost in bigger apps. The cart lives in
App, but the + button that changes it sits four levels down:

    App -> Shop -> Aisle -> ProductTile -> AddButton

Passing `cart` through Shop, Aisle and ProductTile, which don't use it
themselves, is called PROP DRILLING. Every new feature means editing every
layer in between.

CONTEXT skips the layers in between:

    CartContext = ft.create_context(None)   # 1. make a context (once, at the top)

    CartContext(cart, lambda: Shop())       # 2. PROVIDE a value to everything
                                            #    that Shop builds, at any depth

    cart = ft.use_context(CartContext)      # 3. any component below READS it

This file uses two contexts:
  * CartContext     - an observable Cart object (Example 07). Components
                      that read it re-run when the cart changes.
  * CurrencyContext - a plain string from App's state. When App's state
                      changes, the new value flows down to every reader.

Use context for things MANY components need (the cart, the signed-in user,
settings). For a value one child needs, a prop is clearer.

Run it:
    flet run examples/08_context.py
"""

from dataclasses import dataclass, field

import flet as ft

AISLES = {
    "Fruit": [("apple", "Apple", 0.50), ("banana", "Banana", 0.25)],
    "Bakery": [("bread", "Bread", 2.25), ("bagel", "Bagel", 1.10)],
    "Dairy": [("milk", "Milk", 1.80), ("cheese", "Cheese", 4.75)],
}
PRICE = {pid: price for items in AISLES.values() for pid, _, price in items}

# currency code -> (symbol, how many of it one US dollar buys)
CURRENCIES = {"USD": ("$", 1.0), "EUR": ("€", 0.92), "GBP": ("£", 0.79)}


def money(dollars: float, currency: str) -> str:
    symbol, rate = CURRENCIES[currency]
    return f"{symbol}{dollars * rate:.2f}"


# ---- Model (a small version of Example 07's) ------------------------------
@ft.observable
@dataclass
class Cart:
    lines: dict[str, int] = field(default_factory=dict)

    @property
    def count(self) -> int:
        return sum(self.lines.values())

    @property
    def total(self) -> float:
        return sum(PRICE[pid] * qty for pid, qty in self.lines.items())

    def add(self, pid: str):
        self.lines[pid] = self.lines.get(pid, 0) + 1

    def clear(self):
        self.lines.clear()


# ---- 1. Create the contexts (the argument is the value used if nobody provides one)
CartContext = ft.create_context(None)
CurrencyContext = ft.create_context("USD")


# ---- Components deep in the tree READ the contexts ------------------------
@ft.component
def CartButton():
    cart = ft.use_context(CartContext)  # 3. read
    return ft.IconButton(
        ft.Icons.SHOPPING_CART,
        badge=ft.Badge(label=str(cart.count), label_visible=cart.count > 0),
        tooltip="Empty the cart",
        on_click=cart.clear,
    )


@ft.component
def AddButton(pid: str):
    cart = ft.use_context(CartContext)
    qty = cart.lines.get(pid, 0)
    return ft.FilledTonalButton(
        f"Add ({qty})" if qty else "Add",
        icon=ft.Icons.ADD_SHOPPING_CART,
        width=112,
        on_click=lambda: cart.add(pid),
    )


@ft.component
def Price(dollars: float):
    currency = ft.use_context(CurrencyContext)
    return ft.Text(money(dollars, currency), width=60)


@ft.component
def CurrencyPicker(on_change):
    currency = ft.use_context(CurrencyContext)  # shows the CURRENT choice
    return ft.SegmentedButton(
        selected=[currency],
        segments=[ft.Segment(value=code, label=ft.Text(code)) for code in CURRENCIES],
        on_change=on_change,
    )


@ft.component
def Total():
    cart = ft.use_context(CartContext)
    currency = ft.use_context(CurrencyContext)
    return ft.Text(f"Total {money(cart.total, currency)}", size=20, weight=ft.FontWeight.BOLD)


# ---- Components in the middle know NOTHING about the cart or the currency --
@ft.component
def ProductTile(pid: str, name: str, price: float):
    return ft.Row([ft.Text(name, expand=True), Price(price), AddButton(pid)])


@ft.component
def Aisle(title: str, items: list):
    return ft.Column(
        spacing=0,
        controls=[
            ft.Text(title, size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_800),
            *[ProductTile(pid, name, price, key=pid) for pid, name, price in items],
        ],
    )


@ft.component
def Shop(on_currency_change):
    return ft.Column(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        controls=[
            ft.Row([ft.Text("Corner Shop", size=24, weight=ft.FontWeight.BOLD, expand=True), CartButton()]),
            CurrencyPicker(on_change=on_currency_change),
            *[Aisle(title, items, key=title) for title, items in AISLES.items()],
            ft.Divider(),
            Total(),
            ft.Text("Tap the cart icon to empty the cart.", size=12, color=ft.Colors.GREY_700),
        ],
    )


# ---- The root OWNS the state and PROVIDES it ------------------------------
@ft.component
def App():
    cart, _ = ft.use_state(Cart)
    currency, set_currency = ft.use_state("USD")

    def currency_changed(e):
        set_currency(e.control.selected[0])

    # 2. provide: everything Shop builds can read both values
    return CartContext(
        cart,
        lambda: CurrencyContext(currency, lambda: Shop(on_currency_change=currency_changed)),
    )


def main(page: ft.Page):
    page.title = "Context"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
