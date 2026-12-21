"""
Example 09 - Dice Roller (practical application, part 2)
========================================================
Roll up to five dice. Tap a die to HOLD it, so the next roll skips it.

Events used, and what each one does:

    Roll button on_click        start a roll
    Space / Enter key           start a roll
    shaking the phone           start a roll (phones only: ft.ShakeDetector)
    die on_click (data=index)   hold / release that die   (Example 02)
    keys 1-5, Escape            hold / release by keyboard (Example 05)
    SegmentedButton on_change   change how many dice
    die on_animation_end        the spin finished: show the new face

A roll is two events apart: on_click starts the spin and hides the
faces; each die's on_animation_end reveals its value when the spin ends.
The Roll button is disabled in between (Example 07), so a roll can't
start while another is still spinning.

Run it:
    flet run examples/09_dice_roller.py
    flet run --android examples/09_dice_roller.py   # then shake your phone
"""

# 1. ---- Imports -------------------------------------------------------------
import math
import random

import flet as ft

# 2. ---- Constants -----------------------------------------------------------
MAX_DICE = 5
DIE_SIZE = 60
PIP_SIZE = 10
SPIN = ft.Animation(600, ft.AnimationCurve.EASE_OUT)
HISTORY_LENGTH = 8

# Which of the 9 pip positions (3 x 3 grid, numbered 0-8) are filled for each face.
#   0 1 2
#   3 4 5
#   6 7 8
PIPS = {1: [4], 2: [0, 8], 3: [0, 4, 8], 4: [0, 2, 6, 8], 5: [0, 2, 4, 6, 8], 6: [0, 2, 3, 5, 6, 8]}


# 3. ---- Building blocks -----------------------------------------------------
def make_pips() -> list[ft.Container]:
    return [ft.Container(width=PIP_SIZE, height=PIP_SIZE, shape=ft.BoxShape.CIRCLE) for _ in range(9)]


def die_face(pips: list[ft.Container], index: int) -> ft.Container:
    """A rounded square holding a 3 x 3 grid of pips (Module 03 layout)."""
    grid = ft.Column(
        spacing=0,
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            # spacing=0: a Row's default gap (10) would push three pips past the edge
            ft.Row(spacing=0, alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=pips[row * 3 : row * 3 + 3])
            for row in range(3)
        ],
    )
    return ft.Container(
        width=DIE_SIZE,
        height=DIE_SIZE,
        padding=10,
        border_radius=12,
        data=index,  # which die this is, read in the click handler
        rotate=ft.Rotate(0),
        animate_rotation=SPIN,
        content=grid,
    )


# 4. ---- main ----------------------------------------------------------------
def main(page: ft.Page):
    # a. Page setup
    page.title = "Dice Roller"
    page.padding = 20
    page.spacing = 16
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    if not page.web:
        page.window.width = 393
        page.window.height = 800

    # b. Data
    dice_count = 3
    values = [1] * MAX_DICE  # the face each die shows
    held = [False] * MAX_DICE
    spinning = 0  # how many dice are still spinning
    history: list[str] = []

    # c. Controls
    pips = [make_pips() for _ in range(MAX_DICE)]
    faces = [die_face(pips[i], i) for i in range(MAX_DICE)]
    held_labels = [ft.Text("", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.DEEP_ORANGE) for _ in range(MAX_DICE)]
    slots = [
        ft.Column(spacing=4, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[faces[i], held_labels[i]])
        for i in range(MAX_DICE)
    ]
    total_text = ft.Text(size=40, weight=ft.FontWeight.BOLD)
    status = ft.Text(color=ft.Colors.GREY_700)
    roll_button = ft.FilledButton("Roll", icon=ft.Icons.CASINO, width=200, height=48)
    count_picker = ft.SegmentedButton(
        segments=[ft.Segment(value=str(n), label=ft.Text(str(n))) for n in range(1, MAX_DICE + 1)],
        selected=[str(dice_count)],
    )
    history_column = ft.Column(spacing=2, horizontal_alignment=ft.CrossAxisAlignment.CENTER)

    # d. render(): make the screen match the data
    def render(message: str = ""):
        for i in range(MAX_DICE):
            slots[i].visible = i < dice_count
            rolling = faces[i].data == "rolling"
            faces[i].bgcolor = ft.Colors.GREY_300 if rolling else ft.Colors.WHITE
            faces[i].border = ft.Border.all(3, ft.Colors.DEEP_ORANGE if held[i] else ft.Colors.GREY_400)
            for p, pip in enumerate(pips[i]):
                pip.bgcolor = ft.Colors.BLACK if (not rolling and p in PIPS[values[i]]) else ft.Colors.TRANSPARENT
            held_labels[i].value = "HELD" if held[i] else ""
        total_text.value = f"Total {sum(values[:dice_count])}" if spinning == 0 else "Rolling..."
        roll_button.disabled = spinning > 0 or all(held[:dice_count])
        status.value = message
        history_column.controls = [ft.Text(line, size=13, color=ft.Colors.GREY_800) for line in history]
        page.update()

    # e. Actions
    def roll():
        nonlocal spinning
        if spinning or all(held[:dice_count]):
            return
        for i in range(dice_count):
            if not held[i]:
                faces[i].data = "rolling"  # remembered until its spin ends
                faces[i].rotate.angle += 2 * math.pi  # one full turn, animated by the client
                spinning += 1
        render("Rolling...")

    def spin_finished(e):
        """on_animation_end: this die stopped spinning, so give it its new value."""
        nonlocal spinning
        die = e.control
        if die.data != "rolling":
            return
        i = faces.index(die)
        die.data = i
        values[i] = random.randint(1, 6)
        spinning -= 1
        if spinning == 0:
            shown = values[:dice_count]
            history.insert(0, f"{' + '.join(str(v) for v in shown)}  =  {sum(shown)}")
            del history[HISTORY_LENGTH:]
            render("Tap a die to hold it.")
        else:
            render("Rolling...")

    def toggle_hold(i: int):
        if spinning or i >= dice_count:
            return
        held[i] = not held[i]
        render(f"Die {i + 1} {'held' if held[i] else 'released'}.")

    def release_all():
        for i in range(MAX_DICE):
            held[i] = False
        render("All dice released.")

    def set_count(n: int):
        nonlocal dice_count
        dice_count = n
        release_all()

    # f. Event handlers
    roll_button.on_click = lambda e: roll()
    count_picker.on_change = lambda e: set_count(int(count_picker.selected[0]))
    for face in faces:
        face.on_click = lambda e: toggle_hold(e.control.data) if isinstance(e.control.data, int) else None
        face.on_animation_end = spin_finished

    def on_key(e: ft.KeyboardEvent):
        if e.key in (" ", "Enter"):
            roll()
        elif e.key in ("1", "2", "3", "4", "5"):
            toggle_hold(int(e.key) - 1)
        elif e.key == "Escape":
            release_all()

    page.on_keyboard_event = on_key

    if page.platform.is_mobile():
        # Phones only: the detector raises an error on desktop. Creating it inside
        # main() registers it with this page; it calls on_shake when you shake.
        ft.ShakeDetector(minimum_shake_count=1, on_shake=lambda e: roll())

    # g. Assemble
    page.appbar = ft.AppBar(title=ft.Text("Dice Roller"), center_title=True)
    page.add(
        count_picker,
        ft.Container(height=8),
        ft.Row(slots, alignment=ft.MainAxisAlignment.CENTER, spacing=10, vertical_alignment=ft.CrossAxisAlignment.START),
        total_text,
        roll_button,
        status,
        ft.Text("Tap a die to hold · Space rolls · keys 1-5 hold · Esc releases" + (" · shake to roll" if page.platform.is_mobile() else ""),
                size=12, color=ft.Colors.GREY_600, text_align=ft.TextAlign.CENTER),
        ft.Divider(),
        ft.Text("Last rolls", theme_style=ft.TextThemeStyle.TITLE_SMALL),
        history_column,
    )
    render("Press Roll.")


# 5. ---- Run -----------------------------------------------------------------
if __name__ == "__main__":
    ft.run(main)
