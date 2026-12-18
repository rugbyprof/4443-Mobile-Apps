"""
Example 06 - Lifting State Up
=============================
In Example 03 each Counter kept its OWN count. That's right when nobody
else needs the number. But in a shop, the product rows, the cart badge
and the total all need the SAME quantities. If each row kept its own count,
the badge couldn't see them.

The fix is called LIFTING STATE UP:

  * Move the state to the closest component that contains everyone who
    needs it (here: App).
  * Pass the VALUES down as props          (qty=...)
  * Pass FUNCTIONS down for changing them  (on_add=add, on_remove=remove)
    and let the child say which item:     on_add("apple")

        App   owns  quantities = {"apple": 2, ...}
         |
         +-- CartBar(count, total)                  reads
         +-- ProductRow(product, qty, on_add, on_remove)   reads + asks to change
         +-- ProductRow(...)

DERIVED values (item count, total) are NOT stored in state. They are
calculated from `quantities` on every run, so they can never be out of date.
Compare that with Example 02, where the badge was its own piece of data.

Not everything should be lifted: whether a row shows its description is
only that row's business, so it stays local (show_info in ProductRow).

Run it:
    flet run examples/06_lifting_state.py
"""

import flet as ft

PRODUCTS = [
    {"id": "apple", "name": "Apple", "price": 0.50, "info": "Crisp, from Washington."},
    {"id": "bread", "name": "Bread", "price": 2.25, "info": "Sourdough, baked today."},
    {"id": "milk", "name": "Milk", "price": 1.80, "info": "One litre, semi-skimmed."},
    {"id": "eggs", "name": "Eggs", "price": 3.10, "info": "A dozen, free range."},
]
PRICE = {p["id"]: p["price"] for p in PRODUCTS}


# ---------------------------------------------------------------------------
# Children: they get values and functions as props. No shared state here.
# ---------------------------------------------------------------------------
@ft.component
def CartBar(count: int, total: float):
    return ft.Container(
        padding=12,
        border_radius=12,
        bgcolor=ft.Colors.GREEN_50 if count else ft.Colors.GREY_100,
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.SHOPPING_CART, badge=ft.Badge(label=str(count), label_visible=count > 0)),
                ft.Text(f"{count} items" if count != 1 else "1 item", expand=True),
                ft.Text(f"${total:.2f}", size=18, weight=ft.FontWeight.BOLD),
            ]
        ),
    )


@ft.component
def ProductRow(product: dict, qty: int, on_add, on_remove):
    show_info, set_show_info = ft.use_state(False)  # LOCAL: nobody else cares

    return ft.Column(
        spacing=0,
        controls=[
            ft.Row(
                controls=[
                    ft.IconButton(
                        ft.Icons.EXPAND_LESS if show_info else ft.Icons.EXPAND_MORE,
                        on_click=lambda: set_show_info(not show_info),
                    ),
                    ft.Text(product["name"], expand=True),
                    ft.Text(f"${product['price']:.2f}", width=50),
                    # The row tells the parent WHICH product: on_add("apple").
                    # `product` is this run's own parameter, so each row's
                    # lambda sees its own product - no loop-variable trap.
                    ft.IconButton(ft.Icons.REMOVE, disabled=qty == 0, on_click=lambda: on_remove(product["id"])),
                    ft.Text(str(qty), width=20, text_align=ft.TextAlign.CENTER),
                    ft.IconButton(ft.Icons.ADD, on_click=lambda: on_add(product["id"])),
                ]
            ),
            ft.Text(product["info"], visible=show_info, color=ft.Colors.GREY_700, italic=True),
        ],
    )


# ---------------------------------------------------------------------------
# The parent owns the shared state and the rules for changing it.
# ---------------------------------------------------------------------------
@ft.component
def App():
    quantities, set_quantities = ft.use_state({})  # product id -> qty

    def add(pid: str):
        # A NEW dict with one value changed (rule 1 from Example 05).
        set_quantities(lambda q: {**q, pid: q.get(pid, 0) + 1})

    def remove(pid: str):
        def one_less(q):
            new = dict(q)
            new[pid] -= 1
            if new[pid] == 0:
                del new[pid]
            return new

        set_quantities(one_less)

    # Derived values: calculated, never stored.
    count = sum(quantities.values())
    total = sum(PRICE[pid] * qty for pid, qty in quantities.items())

    return ft.Column(
        controls=[
            ft.Text("Lifting state up", size=24, weight=ft.FontWeight.BOLD),
            CartBar(count, total),
            ft.Divider(),
            *[
                ProductRow(
                    product=p,
                    qty=quantities.get(p["id"], 0),
                    on_add=add,  # pass the function itself, no brackets
                    on_remove=remove,
                    key=p["id"],
                )
                for p in PRODUCTS
            ],
            ft.Divider(),
            ft.TextButton("Empty cart", icon=ft.Icons.DELETE_OUTLINE, disabled=not quantities, on_click=lambda: set_quantities({})),
        ]
    )


def main(page: ft.Page):
    page.title = "Lifting state up"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
