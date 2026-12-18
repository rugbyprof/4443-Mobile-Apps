"""
Example 09 - Shopping Cart (practical application)
==================================================
A campus-store app that puts the whole module together:

    MODEL     Cart (@ft.observable dataclass): lines, promo code, and every
              rule - limits, discount, shipping, tax. Totals are properties
              (derived), never stored.                         (Example 07)
    CONTEXT   CartContext gives the cart to any component that needs it,
              without passing it through every layer.          (Example 08)
    LIFTED    App owns which tab is showing and the last order, because
              the navigation bar AND the screens need them.     (Example 06)
    LOCAL     The category filter (ShopScreen) and the promo-code text box
              (PromoBox) are nobody else's business.           (Example 03)
    KEYS      Product cards and cart lines use key=product.id, so state
              follows the product when the list changes.        (Example 05)
    REUSE     QuantityStepper is used on BOTH screens; both stay in sync
              because both read the same cart.

    App ─ owns tab, last_order; provides CartContext
     ├─ ShopScreen ─ owns category
     │   └─ ProductCard ×n ─ Add button or QuantityStepper
     ├─ CartScreen
     │   ├─ CartLine ×n ─ QuantityStepper, delete
     │   ├─ PromoBox ─ owns the text being typed
     │   └─ Summary ─ subtotal, discount, shipping meter, tax, total
     └─ OrderPlaced (after checkout)

Try the codes STUDENT10 and FLET20 (case doesn't matter).

Run it:
    flet run examples/09_shopping_cart.py
"""

from dataclasses import dataclass, field

import flet as ft

# ===========================================================================
# Settings and catalogue
# ===========================================================================
TAX_RATE = 0.0825  # 8.25%: Texas state + local sales tax
FREE_SHIPPING_AT = 50.00
SHIPPING_FEE = 5.99
MAX_PER_ITEM = 9
PROMO_CODES = {"STUDENT10": 0.10, "FLET20": 0.20}  # code -> fraction off


@dataclass(frozen=True)  # frozen: products never change, so they can't by accident
class Product:
    id: str
    name: str
    category: str
    price: float
    icon: ft.IconData
    color: str


PRODUCTS = [
    Product("cable", "USB-C cable", "Tech", 9.99, ft.Icons.CABLE, ft.Colors.BLUE),
    Product("mouse", "Wireless mouse", "Tech", 24.50, ft.Icons.MOUSE, ft.Colors.BLUE),
    Product("buds", "Earbuds", "Tech", 39.00, ft.Icons.HEADPHONES, ft.Colors.BLUE),
    Product("notebook", "Grid notebook", "Study", 4.25, ft.Icons.MENU_BOOK, ft.Colors.ORANGE),
    Product("pens", "Gel pens (5)", "Study", 6.75, ft.Icons.EDIT, ft.Colors.ORANGE),
    Product("calc", "Graphing calculator", "Study", 89.00, ft.Icons.CALCULATE, ft.Colors.ORANGE),
    Product("coffee", "Cold brew", "Snacks", 3.50, ft.Icons.LOCAL_CAFE, ft.Colors.BROWN),
    Product("mix", "Trail mix", "Snacks", 2.95, ft.Icons.GRAIN, ft.Colors.BROWN),
    Product("ramen", "Instant ramen (6)", "Snacks", 5.40, ft.Icons.RAMEN_DINING, ft.Colors.BROWN),
]
BY_ID = {p.id: p for p in PRODUCTS}
CATEGORIES = ["All"] + sorted({p.category for p in PRODUCTS})


def money(amount: float) -> str:
    return f"${amount:,.2f}"


# ===========================================================================
# MODEL - all data and rules. No controls in here.
# ===========================================================================
@ft.observable
@dataclass
class Cart:
    lines: dict[str, int] = field(default_factory=dict)  # product id -> qty
    promo: str = ""  # the applied code, or ""

    # ---- Derived values --------------------------------------------------
    @property
    def count(self) -> int:
        return sum(self.lines.values())

    @property
    def subtotal(self) -> float:
        return sum(BY_ID[pid].price * qty for pid, qty in self.lines.items())

    @property
    def discount(self) -> float:
        return round(self.subtotal * PROMO_CODES.get(self.promo, 0), 2)

    @property
    def shipping(self) -> float:
        if not self.lines or self.subtotal - self.discount >= FREE_SHIPPING_AT:
            return 0.0
        return SHIPPING_FEE

    @property
    def tax(self) -> float:
        return round((self.subtotal - self.discount) * TAX_RATE, 2)

    @property
    def total(self) -> float:
        return self.subtotal - self.discount + self.shipping + self.tax

    @property
    def to_free_shipping(self) -> float:
        """How much more to spend (after discount) for free shipping."""
        return max(0.0, FREE_SHIPPING_AT - (self.subtotal - self.discount))

    def qty(self, pid: str) -> int:
        return self.lines.get(pid, 0)

    def can_add(self, pid: str) -> bool:
        return self.qty(pid) < MAX_PER_ITEM

    # ---- Changes -----------------------------------------------------------
    def add(self, pid: str):
        if self.can_add(pid):
            self.lines[pid] = self.qty(pid) + 1

    def remove_one(self, pid: str):
        if self.qty(pid) <= 1:
            self.delete(pid)
        else:
            self.lines[pid] -= 1

    def delete(self, pid: str):
        self.lines.pop(pid, None)

    def apply_promo(self, code: str) -> str:
        """Apply a code. Returns an error message, or "" if it worked."""
        code = code.strip().upper()
        if code not in PROMO_CODES:
            return f'"{code}" is not a valid code' if code else "Type a code first"
        self.promo = code
        return ""

    def remove_promo(self):
        self.promo = ""

    def clear(self):
        self.lines.clear()
        self.promo = ""


@dataclass(frozen=True)
class Order:
    """A receipt: a SNAPSHOT of the cart at checkout. It doesn't change later."""

    number: int
    lines: tuple  # of (name, qty, line total)
    total: float


CartContext = ft.create_context(None)


# ===========================================================================
# Small reusable components
# ===========================================================================
@ft.component
def ProductIcon(product: Product, size: int = 22):
    return ft.CircleAvatar(
        radius=size,
        bgcolor=ft.Colors.with_opacity(0.15, product.color),
        content=ft.Icon(product.icon, color=product.color, size=size),
    )


@ft.component
def QuantityStepper(pid: str):
    """- qty +   Reads the cart from context, so it works on any screen."""
    cart = ft.use_context(CartContext)
    qty = cart.qty(pid)
    return ft.Row(
        tight=True,
        spacing=0,
        controls=[
            ft.IconButton(
                ft.Icons.DELETE_OUTLINE if qty == 1 else ft.Icons.REMOVE,
                tooltip="Remove one",
                on_click=lambda: cart.remove_one(pid),
            ),
            ft.Text(str(qty), width=24, text_align=ft.TextAlign.CENTER, weight=ft.FontWeight.BOLD),
            ft.IconButton(ft.Icons.ADD, tooltip="Add one", disabled=not cart.can_add(pid), on_click=lambda: cart.add(pid)),
        ],
    )


# ===========================================================================
# Shop screen
# ===========================================================================
@ft.component
def ProductCard(product: Product):
    cart = ft.use_context(CartContext)
    in_cart = cart.qty(product.id) > 0
    return ft.Card(
        content=ft.Container(
            padding=ft.Padding.only(left=12, right=8, top=8, bottom=8),
            content=ft.Row(
                controls=[
                    ProductIcon(product),
                    ft.Column(
                        spacing=0,
                        expand=True,
                        controls=[
                            ft.Text(product.name, weight=ft.FontWeight.W_500),
                            ft.Text(money(product.price), color=ft.Colors.GREY_700),
                        ],
                    ),
                    QuantityStepper(product.id)
                    if in_cart
                    else ft.FilledTonalButton("Add", icon=ft.Icons.ADD, on_click=lambda: cart.add(product.id)),
                ]
            ),
        )
    )


@ft.component
def ShopScreen():
    category, set_category = ft.use_state("All")  # LOCAL: only this screen cares

    # Derived: the visible products are CALCULATED from state, not stored.
    visible = [p for p in PRODUCTS if category in ("All", p.category)]

    return ft.Column(
        expand=True,
        controls=[
            ft.Row(
                scroll=ft.ScrollMode.AUTO,
                controls=[
                    ft.Chip(
                        label=ft.Text(c),
                        selected=c == category,
                        show_checkmark=False,
                        on_select=lambda e, c=c: set_category(c),  # e first: Module 04, Example 02
                    )
                    for c in CATEGORIES
                ],
            ),
            ft.ListView(
                expand=True,
                spacing=4,
                controls=[ProductCard(p, key=p.id) for p in visible],
            ),
        ],
    )


# ===========================================================================
# Cart screen
# ===========================================================================
@ft.component
def CartLine(pid: str, qty: int):
    cart = ft.use_context(CartContext)
    product = BY_ID[pid]
    return ft.Row(
        controls=[
            ProductIcon(product, size=18),
            ft.Column(
                spacing=0,
                expand=True,
                controls=[
                    ft.Text(product.name, weight=ft.FontWeight.W_500),
                    ft.Text(f"{money(product.price)} each · {money(product.price * qty)}", size=12, color=ft.Colors.GREY_700),
                ],
            ),
            QuantityStepper(pid),
            ft.IconButton(ft.Icons.CLOSE, tooltip="Remove from cart", on_click=lambda: cart.delete(pid)),
        ]
    )


@ft.component
def PromoBox():
    cart = ft.use_context(CartContext)
    draft, set_draft = ft.use_state("")  # LOCAL: what's typed so far
    error, set_error = ft.use_state("")

    def typed(e):
        set_draft(e.control.value)
        set_error("")  # an old error is out of date once they type

    def apply():
        message = cart.apply_promo(draft)
        set_error(message)
        if not message:
            set_draft("")

    if cart.promo:
        return ft.Row(
            controls=[
                ft.Icon(ft.Icons.LOCAL_OFFER, color=ft.Colors.GREEN),
                ft.Text(f"{cart.promo} applied", expand=True, color=ft.Colors.GREEN_800),
                ft.TextButton("Remove", on_click=cart.remove_promo),
            ]
        )
    return ft.Row(
        vertical_alignment=ft.CrossAxisAlignment.START,
        controls=[
            ft.TextField(
                label="Promo code",
                value=draft,
                dense=True,
                expand=True,
                error=error or None,
                capitalization=ft.TextCapitalization.CHARACTERS,
                on_change=typed,
                on_submit=apply,
            ),
            ft.OutlinedButton("Apply", on_click=apply),
        ],
    )


@ft.component
def SummaryLine(label: str, value: str, bold: bool = False, color=None):
    weight = ft.FontWeight.BOLD if bold else None
    size = 18 if bold else 14
    return ft.Row(
        controls=[
            ft.Text(label, expand=True, weight=weight, size=size, color=color),
            ft.Text(value, weight=weight, size=size, color=color),
        ]
    )


@ft.component
def Summary():
    cart = ft.use_context(CartContext)
    left = cart.to_free_shipping
    return ft.Column(
        spacing=6,
        controls=[
            SummaryLine("Subtotal", money(cart.subtotal)),
            SummaryLine(f"Discount ({cart.promo})", "−" + money(cart.discount), color=ft.Colors.GREEN_800)
            if cart.discount
            else ft.Container(),
            SummaryLine("Shipping", "Free" if cart.shipping == 0 else money(cart.shipping)),
            ft.ProgressBar(value=1 - left / FREE_SHIPPING_AT, color=ft.Colors.GREEN, bgcolor=ft.Colors.GREY_200),
            ft.Text(
                f"Add {money(left)} more for free shipping" if left else "You get free shipping!",
                size=12,
                color=ft.Colors.GREY_700,
            ),
            SummaryLine(f"Tax ({TAX_RATE:.2%})", money(cart.tax)),
            ft.Divider(height=1),
            SummaryLine("Total", money(cart.total), bold=True),
        ],
    )


@ft.component
def EmptyCart(on_browse):
    return ft.Column(
        expand=True,
        alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Icon(ft.Icons.REMOVE_SHOPPING_CART, size=64, color=ft.Colors.GREY_400),
            ft.Text("Your cart is empty", size=18),
            ft.Button("Browse products", icon=ft.Icons.STOREFRONT, on_click=on_browse),
        ],
    )


@ft.component
def CartScreen(on_browse, on_checkout):
    cart = ft.use_context(CartContext)
    if not cart.lines:
        return EmptyCart(on_browse)
    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            # Own Column for the lines (Example 05, rule 3) + a key for each.
            ft.Column(spacing=4, controls=[CartLine(pid, qty, key=pid) for pid, qty in cart.lines.items()]),
            ft.Divider(),
            PromoBox(),
            Summary(),
            ft.Button(
                f"Checkout · {money(cart.total)}",
                icon=ft.Icons.LOCK,
                height=48,
                bgcolor=ft.Colors.GREEN_700,
                color=ft.Colors.WHITE,
                on_click=on_checkout,
            ),
        ],
    )


@ft.component
def OrderPlaced(order: Order, on_continue):
    return ft.Column(
        expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Icon(ft.Icons.CHECK_CIRCLE, size=72, color=ft.Colors.GREEN),
            ft.Text(f"Order #{order.number} placed", size=22, weight=ft.FontWeight.BOLD),
            ft.Text("Pick it up at the campus store.", color=ft.Colors.GREY_700),
            ft.Divider(),
            *[SummaryLine(f"{qty} × {name}", money(amount)) for name, qty, amount in order.lines],
            ft.Divider(),
            SummaryLine("Paid", money(order.total), bold=True),
            ft.Text("Includes discount, shipping and tax.", size=12, color=ft.Colors.GREY_700),
            ft.Container(height=12),
            ft.Button("Keep shopping", icon=ft.Icons.STOREFRONT, on_click=on_continue),
        ],
    )


# ===========================================================================
# App: owns the shared state, provides the cart
# ===========================================================================
SHOP, CART = 0, 1  # tab numbers


@ft.component
def App():
    cart, _ = ft.use_state(Cart)
    tab, set_tab = ft.use_state(SHOP)
    last_order, set_last_order = ft.use_state(None)  # an Order after checkout
    orders_placed, set_orders_placed = ft.use_state(0)

    def go(new_tab: int):
        set_tab(new_tab)
        set_last_order(None)  # leaving the receipt

    def checkout():
        order = Order(
            number=1001 + orders_placed,
            lines=tuple((BY_ID[pid].name, qty, BY_ID[pid].price * qty) for pid, qty in cart.lines.items()),
            total=cart.total,
        )
        set_orders_placed(orders_placed + 1)
        set_last_order(order)
        cart.clear()

    def build_view():
        # Components must be CREATED inside the provider's callback, or they
        # won't see the context. So the whole screen is built in here.
        if tab == SHOP:
            screen = ShopScreen()
        elif last_order:
            screen = OrderPlaced(last_order, on_continue=lambda: go(SHOP))
        else:
            screen = CartScreen(on_browse=lambda: go(SHOP), on_checkout=checkout)

        return ft.View(
            route="/",
            padding=12,
            appbar=ft.AppBar(
                title=ft.Text("Campus Store"),
                bgcolor=ft.Colors.GREEN_700,
                color=ft.Colors.WHITE,
                actions=[ft.Container(ft.Text(money(cart.total), weight=ft.FontWeight.BOLD), padding=ft.Padding.only(right=16))],
            ),
            navigation_bar=ft.NavigationBar(
                selected_index=tab,
                on_change=lambda e: go(e.control.selected_index),
                destinations=[
                    ft.NavigationBarDestination(icon=ft.Icons.STOREFRONT, label="Shop"),
                    ft.NavigationBarDestination(
                        label="Cart",
                        # the badge goes on an Icon control (a plain icon name can't carry one)
                        icon=ft.Icon(
                            ft.Icons.SHOPPING_CART,
                            badge=ft.Badge(label=str(cart.count), label_visible=cart.count > 0),
                        ),
                    ),
                ],
            ),
            controls=[screen],
        )

    return CartContext(cart, build_view)


def main(page: ft.Page):
    page.title = "Campus Store"
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
