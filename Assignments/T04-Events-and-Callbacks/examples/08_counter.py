"""
Example 08 - Counter (practical application, part 1)
====================================================
A counter you can drive in many ways. Every way ends up in the same place:

    tap  +  / -               change_by(+step / -step)
    long-press  +  / -        change_by(+10 x step / -10 x step)
    double-tap the number     reset()
    step buttons 1 / 5 / 10   set_step()
    keyboard  ↑ ↓ + - R       the same functions again

Each of those functions changes the DATA (count, step), then calls
render(), the ONE function that makes the screen match the data:
the number, its colour, which buttons are disabled, the status line.

Many events -> a few actions -> one render(). It keeps a screen
consistent however many ways there are to change it.

Run it:
    flet run examples/08_counter.py
    flet run --android examples/08_counter.py   # or --ios
"""

# 1. ---- Imports -------------------------------------------------------------
import flet as ft

# 2. ---- Constants -----------------------------------------------------------
MIN_COUNT = -100
MAX_COUNT = 100
STEPS = [1, 5, 10]
LONG_PRESS_FACTOR = 10


# 3. ---- Building blocks -----------------------------------------------------
def round_button(icon: ft.IconData, tooltip: str) -> ft.IconButton:
    return ft.IconButton(
        icon,
        icon_size=36,
        tooltip=tooltip,
        style=ft.ButtonStyle(shape=ft.CircleBorder(), padding=20),
    )  # render() sets bgcolor


def hint(text: str) -> ft.Text:
    return ft.Text(text, size=12, color=ft.Colors.GREY_700, text_align=ft.TextAlign.CENTER)


# 4. ---- main ----------------------------------------------------------------
def main(page: ft.Page):
    # a. Page setup
    page.title = "Counter"
    page.padding = 24
    page.spacing = 16
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    if not page.web:
        page.window.width = 393
        page.window.height = 760

    # b. Data and the controls that show it
    count = 0
    step = 1

    number = ft.Text(size=96, weight=ft.FontWeight.BOLD)
    status = ft.Text("", color=ft.Colors.GREY_700)
    minus = round_button(ft.Icons.REMOVE, "Tap: -step · Hold: -10 x step")
    plus = round_button(ft.Icons.ADD, "Tap: +step · Hold: +10 x step")
    step_picker = ft.SegmentedButton(
        segments=[ft.Segment(value=str(s), label=ft.Text(f"step {s}")) for s in STEPS],
        selected=["1"],
    )

    # c. The ONE function that makes the screen match the data
    def render(message: str = ""):
        number.value = str(count)
        number.color = ft.Colors.RED if count < 0 else ft.Colors.PRIMARY
        minus.disabled = count <= MIN_COUNT
        plus.disabled = count >= MAX_COUNT
        for button in (minus, plus):  # a disabled button loses its coloured circle
            button.bgcolor = None if button.disabled else ft.Colors.PRIMARY_CONTAINER
        step_picker.selected = [str(step)]
        status.value = message
        page.update()

    # d. Actions: change the data, then render
    def change_by(amount: int, how: str):
        nonlocal count
        new_count = min(max(count + amount, MIN_COUNT), MAX_COUNT)
        if new_count == count:
            render(f"Limit reached ({MIN_COUNT} to {MAX_COUNT})")
            return
        count = new_count
        render(f"{how}: {amount:+d}")

    def reset(how: str):
        nonlocal count
        count = 0
        render(f"{how}: reset")

    def set_step(new_step: int):
        nonlocal step
        step = new_step
        render(f"Step is now {step}")

    # e. Event handlers: translate each event into an action
    minus.on_click = lambda e: change_by(-step, "tap")
    plus.on_click = lambda e: change_by(step, "tap")
    minus.on_long_press = lambda e: change_by(-step * LONG_PRESS_FACTOR, "hold")
    plus.on_long_press = lambda e: change_by(step * LONG_PRESS_FACTOR, "hold")
    step_picker.on_change = lambda e: set_step(int(step_picker.selected[0]))

    def on_key(e: ft.KeyboardEvent):
        if e.key in ("Arrow Up", "+", "="):
            change_by(step, "key")
        elif e.key in ("Arrow Down", "-"):
            change_by(-step, "key")
        elif e.key in ("R", "Escape"):
            reset("key")
        elif e.key in ("1", "2", "3"):
            set_step(STEPS[int(e.key) - 1])

    page.on_keyboard_event = on_key

    # f. Assemble
    page.appbar = ft.AppBar(title=ft.Text("Counter"), center_title=True)
    page.add(
        ft.GestureDetector(
            content=number,
            on_double_tap=lambda e: reset("double tap"),
            mouse_cursor=ft.MouseCursor.CLICK,
        ),
        status,
        ft.Row([minus, plus], alignment=ft.MainAxisAlignment.CENTER, spacing=48),
        step_picker,
        hint("Hold a button for ×10 · double-tap the number to reset\nKeys: ↑ ↓ + − change · R reset · 1 2 3 pick step"),
    )
    render("Ready")


# 5. ---- Run -----------------------------------------------------------------
if __name__ == "__main__":
    ft.run(main)
