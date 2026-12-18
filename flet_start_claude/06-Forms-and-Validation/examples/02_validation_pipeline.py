"""
Example 02 - The Validation Pipeline
====================================
Everything a user types arrives as TEXT. Before you can use it, it goes
through four steps:

    1. RAW        exactly what was typed            "  1,200 "
    2. CLEAN      tidy it: strip spaces, lower-case  "1200"
    3. CONVERT    turn text into the type you need   1200     (int)
    4. CHECK      apply the rules                    "Quantity must be between 1 and 999"

Each field below shows all four steps live, so you can watch a value
travel through them. Try:  " ADA@Example.com "   "12.5" in Quantity
"1,200"   "$4.50" in Price   "2cool" in Username

Notice the red errors before you've typed anything. That's on purpose:
this example is about WHAT to check. Example 03 is about WHEN to show it.

The checking functions live in validators.py, next to this file, so
every example (and your exercise) can share them. They're plain
functions: test them with   python examples/validators.py

Run it:
    flet run examples/02_validation_pipeline.py
"""

import flet as ft
from validators import email, first_error, in_range, required, to_float, to_int, username


# ---------------------------------------------------------------------------
# One pipeline per field: raw text -> (clean text, value, error)
# ---------------------------------------------------------------------------
def username_pipeline(raw):
    clean = raw.strip()
    return clean, clean, first_error(required(clean, "Username"), username(clean))


def email_pipeline(raw):
    clean = raw.strip().lower()  # emails aren't case-sensitive: store one form
    return clean, clean, first_error(required(clean, "Email"), email(clean))


def quantity_pipeline(raw):
    clean = raw.strip().replace(",", "")
    value, error = to_int(clean, "Quantity")  # convert: may fail
    if not error:
        error = in_range(value, 1, 999, "Quantity")  # check: only if it converted
    return clean, value, error


def price_pipeline(raw):
    clean = raw.strip().replace(",", "").lstrip("$")
    value, error = to_float(clean, "Price")
    if not error:
        error = in_range(value, 0.01, 10_000, "Price")
    return clean, value, error


FIELDS = [
    ("Username", username_pipeline),
    ("Email", email_pipeline),
    ("Quantity", quantity_pipeline),
    ("Price", price_pipeline),
]


@ft.component
def PipelineField(label: str, pipeline):
    raw, set_raw = ft.use_state("")
    clean, value, error = pipeline(raw)  # derived: recalculated every run

    def step(name, text, color=ft.Colors.GREY_800):
        return ft.Row(
            spacing=6,
            controls=[ft.Text(name, size=12, width=62, color=ft.Colors.GREY_600), ft.Text(text, size=12, color=color)],
        )

    return ft.Column(
        spacing=2,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.TextField(label=label, value=raw, on_change=lambda e: set_raw(e.control.value), error=error or None),
            step("1 raw", repr(raw)),
            step("2 clean", repr(clean)),
            step("3 convert", "-" if error and value is None else f"{value!r}  ({type(value).__name__})"),
            step("4 check", error or "OK", ft.Colors.RED_700 if error else ft.Colors.GREEN_700),
        ],
    )


@ft.component
def App():
    return ft.Column(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        spacing=18,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("The validation pipeline", size=24, weight=ft.FontWeight.BOLD),
            *[PipelineField(label, pipeline, key=label) for label, pipeline in FIELDS],
        ],
    )


def main(page: ft.Page):
    page.title = "Validation pipeline"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
