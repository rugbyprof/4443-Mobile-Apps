import flet as ft


def metric_card(label, value):
    # TODO: Return a styled Container containing a Column.
    return ft.Text(f"{label}: {value}")


def main(page: ft.Page):
    page.title = "Campus Dashboard"
    page.add(ft.Text("Campus Dashboard", size=26))
    # TODO: Add two rows of reusable metric cards.
    # TODO: Add a scrollable activity section and test at phone widths.


if __name__ == "__main__":
    ft.run(main)
