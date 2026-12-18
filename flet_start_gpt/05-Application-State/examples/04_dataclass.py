from dataclasses import dataclass
import flet as ft

@dataclass
class Cart:
    quantity: int = 0
    unit_cents: int = 250

    @property
    def total_cents(self):
        return self.quantity * self.unit_cents

    def change(self, delta):
        self.quantity = max(0, self.quantity + delta)

def main(page: ft.Page):
    cart = Cart()
    quantity = ft.Text()
    total = ft.Text(size=24)
    minus = ft.Button(content="−1")
    def render():
        quantity.value = f"Quantity: {cart.quantity}"
        total.value = f"Total: ${cart.total_cents / 100:.2f}"
        minus.disabled = cart.quantity == 0
        page.update()
    def change(e):
        cart.change(e.control.data)
        render()
    minus.data = -1
    minus.on_click = change
    page.add(quantity, total, ft.Row([minus, ft.Button(content="+1", data=1, on_click=change)]))
    render()

if __name__ == "__main__":
    ft.run(main)
