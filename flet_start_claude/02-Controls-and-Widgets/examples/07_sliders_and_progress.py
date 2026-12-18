"""
Example 07 - Sliders and Progress Indicators
============================================
  * Slider       - pick a number in a range by dragging      (.value: float)
  * RangeSlider  - pick a low AND high number                 (.start_value, .end_value)
  * ProgressBar / ProgressRing - SHOW progress (display only)
        value between 0.0 and 1.0  -> "determinate" (we know how far along)
        value=None                 -> "indeterminate" (spinning: busy, unknown time)

Run it:
    flet run examples/07_sliders_and_progress.py
"""

import flet as ft


def main(page: ft.Page):
    page.title = "Sliders and Progress"
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

    # ---- 1. A continuous slider driving another control's property ---------
    preview_box = ft.Container(width=120, height=80, bgcolor=ft.Colors.INDIGO, border_radius=12)
    opacity_text = ft.Text("Opacity: 1.00")

    def opacity_changed(e):
        preview_box.opacity = e.control.value
        opacity_text.value = f"Opacity: {e.control.value:.2f}"
        page.update()

    opacity = ft.Slider(min=0, max=1, value=1, on_change=opacity_changed)

    # ---- 2. A discrete slider with a value label ------------------------------
    rating_text = ft.Text("Rating: 3 / 5")

    def rating_changed(e):
        rating_text.value = f"Rating: {int(e.control.value)} / 5"
        page.update()

    rating = ft.Slider(
        min=1,
        max=5,
        divisions=4,  # 4 steps between 1 and 5 -> 1, 2, 3, 4, 5
        value=3,
        label="{value}",  # bubble above the thumb while dragging
        on_change=rating_changed,
    )

    # ---- 3. A range slider ------------------------------------------------------
    price_text = ft.Text("Price: $20 - $60")

    def price_changed(e):
        price_text.value = f"Price: ${e.control.start_value:.0f} - ${e.control.end_value:.0f}"
        page.update()

    price = ft.RangeSlider(
        min=0,
        max=100,
        start_value=20,
        end_value=60,
        divisions=20,
        label="${value}",
        on_change=price_changed,
    )

    # ---- 4. Progress you control with buttons ----------------------------------
    progress_bar = ft.ProgressBar(value=0.0)
    progress_ring = ft.ProgressRing(value=0.0)
    progress_text = ft.Text("0%")

    def set_progress(amount: float):
        amount = max(0.0, min(1.0, amount))  # clamp to 0..1
        progress_bar.value = amount
        progress_ring.value = amount
        progress_text.value = f"{amount:.0%}"
        page.update()

    page.add(
        ft.Text("Slider -> opacity", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        opacity,
        ft.Row([preview_box, opacity_text]),
        ft.Divider(),
        ft.Text("Discrete slider", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        rating,
        rating_text,
        ft.Divider(),
        ft.Text("RangeSlider", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        price,
        price_text,
        ft.Divider(),
        ft.Text("Determinate progress", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        progress_bar,
        ft.Row(
            controls=[
                progress_ring,
                progress_text,
                ft.OutlinedButton("-10%", on_click=lambda e: set_progress(progress_bar.value - 0.1)),
                ft.OutlinedButton("+10%", on_click=lambda e: set_progress(progress_bar.value + 0.1)),
            ]
        ),
        ft.Divider(),
        ft.Text("Indeterminate progress (value=None)", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.ProgressBar(value=None),
        ft.ProgressRing(value=None),
    )


if __name__ == "__main__":
    ft.run(main)
