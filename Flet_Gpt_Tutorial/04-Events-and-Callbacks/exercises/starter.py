import flet as ft


def main(page: ft.Page):
    page.title = "Lab Equipment Checkout"
    page.scroll = ft.ScrollMode.AUTO
    counts = {"ESP32": 0, "Arduino": 0, "Raspberry Pi": 0}
    total = ft.Text("Total: 0")
    activity = ft.Text("Ready")

    def checkout(e):
        # TODO: use e.control.data to identify equipment.
        # TODO: increment its count, update labels and total.
        pass

    def reset(_event):
        # TODO: restore all counts and update the interface.
        page.add(ft.Text("wassup"))

    # TODO: build one row per equipment type with independent labels.
    page.add(total, activity, ft.Button(content="Reset", on_click=reset))


if __name__ == "__main__":
    ft.run(main)
