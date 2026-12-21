"""
Example 02 - The Sync Problem (imperative style, on purpose)
============================================================
A tiny shop written the way Modules 01-04 taught: build the controls once,
keep references to the ones that change, and update them in handlers.

The DATA is one dictionary, `cart`. But FIVE controls show something
that depends on it:

    the badge on the cart icon        the "Remove" button of each product
    the list of lines in the cart     the total
    the Checkout button (disabled when empty)

Every handler has to remember to update every one of them. This file has a
deliberate bug: remove_one() forgets the badge. Add two apples, remove one,
and look at the badge.

Module 04 fixed this kind of bug with one render() function. That works,
but YOU had to write it, and it rebuilds everything on every change.
Components (Example 03 onwards) make "the screen follows the data" Flet's job.

Run it:
    flet run examples/02_the_sync_problem.py
"""

import flet as ft

PRODUCTS = {"Apple": 0.50, "Bread": 2.25, "Milk": 1.80}


def main(page: ft.Page):
    page.title = "The sync problem"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852

    cart = {}  # THE DATA: product name -> quantity

    # ---- Every control that shows something about `cart` -------------------
    badge = ft.Badge(label="0")
    cart_icon = ft.Icon(ft.Icons.SHOPPING_CART, size=32, badge=badge)
    lines = ft.Column(spacing=2)
    total_text = ft.Text("Total: $0.00", size=18, weight=ft.FontWeight.BOLD)
    checkout_button = ft.Button("Checkout", icon=ft.Icons.PAYMENT, disabled=True)
    remove_buttons = {}  # product name -> its Remove button

    # ---- Helpers that each update ONE of them --------------------------------
    def update_badge():
        badge.label = str(sum(cart.values()))

    def update_lines():
        lines.controls = [ft.Text(f"{qty} x {name}") for name, qty in cart.items()]

    def update_total():
        total = sum(PRODUCTS[name] * qty for name, qty in cart.items())
        total_text.value = f"Total: ${total:.2f}"

    def update_buttons():
        checkout_button.disabled = not cart
        for name, button in remove_buttons.items():
            button.disabled = name not in cart

    # ---- Handlers: change the data, then remember EVERY helper ---------------
    def add_one(name):
        cart[name] = cart.get(name, 0) + 1
        update_badge()
        update_lines()
        update_total()
        update_buttons()
        page.update()

    def remove_one(name):
        cart[name] -= 1
        if cart[name] == 0:
            del cart[name]
        # BUG: forgot update_badge()  <- easy to do, hard to spot
        update_lines()
        update_total()
        update_buttons()
        page.update()

    def checkout():
        cart.clear()
        update_badge()
        update_lines()
        update_total()
        update_buttons()
        page.update()

    checkout_button.on_click = checkout

    # ---- Build the screen once ----------------------------------------------
    product_rows = []
    for name, price in PRODUCTS.items():
        remove_buttons[name] = ft.OutlinedButton(
            "Remove", disabled=True, on_click=lambda e, n=name: remove_one(n)
        )
        product_rows.append(
            ft.Row(
                controls=[
                    ft.Text(f"{name}  ${price:.2f}", width=120),
                    ft.Button("Add", on_click=lambda e, n=name: add_one(n)),
                    remove_buttons[name],
                ]
            )
        )

    page.add(
        ft.Row([ft.Text("Shop", size=24, weight=ft.FontWeight.BOLD, expand=True), cart_icon]),
        *product_rows,
        ft.Divider(),
        ft.Text("In your cart:", weight=ft.FontWeight.BOLD),
        lines,
        total_text,
        checkout_button,
        ft.Divider(),
        ft.Text(
            "Try: add 2 apples, then remove 1. The list and total say 1, "
            "but the badge still says 2.",
            italic=True,
            color=ft.Colors.GREY_700,
        ),
    )


if __name__ == "__main__":
    ft.run(main)
