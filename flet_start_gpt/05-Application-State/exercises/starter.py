from dataclasses import dataclass, field
import flet as ft

@dataclass
class CheckoutState:
    counts: dict[str, int] = field(default_factory=lambda: {"ESP32": 0, "Arduino": 0, "Raspberry Pi": 0})

    @property
    def total(self):
        # TODO: derive the total from counts.
        return 0

    def change(self, name, delta):
        # TODO: enforce nonnegative counts.
        pass

    def reset(self):
        # TODO: restore all counts to zero.
        pass

def main(page: ft.Page):
    state = CheckoutState()
    page.title = "Equipment Checkout"
    page.scroll = ft.ScrollMode.AUTO
    # TODO: build labels and buttons; register shared handlers.
    # TODO: implement render() and call it after every transition.
    page.add(ft.Text("Equipment Checkout — starter"))

if __name__ == "__main__":
    ft.run(main)
