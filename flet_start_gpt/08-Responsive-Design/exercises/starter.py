import flet as ft

def main(page: ft.Page):
    page.title = "Responsive Equipment Checkout"
    page.scroll = ft.ScrollMode.AUTO
    counts = {name: 0 for name in ("ESP32", "Arduino", "Raspberry Pi", "Sensors")}
    # TODO: create responsive cards with checkout and return buttons.
    # TODO: update labels and derived total without resetting counts on resize.
    # TODO: wrap actions, add safe area, and test narrow and wide viewports.
    page.add(ft.Text("Equipment Checkout", size=26))

if __name__ == "__main__":
    ft.run(main)
