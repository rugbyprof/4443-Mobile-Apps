"""
Example 03 - When to Show Errors
================================
Example 02 decided WHAT is wrong. This one is about WHEN to tell the user.
The four cards below run the SAME check on the SAME email field. Only the
timing differs. Type "ada" in each, move to the next card, then come back
and finish the address ("ada@example.com"). Notice how each one feels.

  1. AS YOU TYPE       Errors from the first keystroke. "ada" is
                       "wrong" only because you haven't finished yet. Rude.
  2. WHEN YOU LEAVE    Checked when the field loses focus (on_blur). Polite,
                       but the error stays on screen while you fix it,
                       until you leave again.
  3. WHEN YOU SUBMIT   Nothing until you press Submit (or Enter). Quiet, but
                       you find all your mistakes at the end.
  4. REWARD EARLY,     Wait until the user LEAVES the field (or submits) to
     PUNISH LATE       complain; after that, re-check on every keystroke, so
                       the error vanishes the moment it's fixed. Most forms
                       should do this, and the rest of this module does.

How 4 works: the error is always CALCULATED from the current value
(derived state, Module 05). Two booleans decide whether to SHOW it:
    touched    - the user has left the field at least once
    submitted  - the user has pressed Submit at least once

Run it:
    flet run examples/03_when_to_show_errors.py
"""

import flet as ft
from validators import email, first_error, required

STRATEGIES = [
    ("1. As you type", "Shown from the first keystroke."),
    ("2. When you leave the field", "Checked on blur; stays until you leave again."),
    ("3. When you submit", "Checked only when you press Submit or Enter."),
    ("4. Reward early, punish late", "Shown after you leave or submit; cleared as soon as it's fixed."),
]


def check(value: str) -> str:
    return first_error(required(value, "Email"), email(value))


@ft.component
def TimedField(number: int, title: str, description: str):
    value, set_value = ft.use_state("")
    dirty, set_dirty = ft.use_state(False)  # typed at least once
    touched, set_touched = ft.use_state(False)  # left the field at least once
    submitted, set_submitted = ft.use_state(False)  # pressed Submit at least once
    snapshot, set_snapshot = ft.use_state("")  # error saved at the last check (cards 2, 3)

    error = check(value)  # always up to date

    def typed(e):
        set_value(e.control.value)
        set_dirty(True)

    def left(e):
        set_touched(True)
        if number == 2:
            set_snapshot(check(e.control.value))

    def submit():
        set_submitted(True)
        if number == 3:
            set_snapshot(error)

    if number == 1:
        shown = error if dirty else ""
    elif number in (2, 3):
        shown = snapshot  # can be out of date: that's the point
    else:
        shown = error if (touched or submitted) else ""

    show_tick = number == 4 and (touched or submitted) and not error

    return ft.Container(
        padding=12,
        border_radius=12,
        bgcolor=ft.Colors.GREEN_50 if number == 4 else ft.Colors.GREY_100,
        content=ft.Column(
            spacing=6,
            controls=[
                ft.Text(title, weight=ft.FontWeight.BOLD),
                ft.Text(description, size=12, color=ft.Colors.GREY_700),
                ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    controls=[
                        ft.TextField(
                            label="Email",
                            value=value,
                            dense=True,
                            expand=True,
                            bgcolor=ft.Colors.WHITE,
                            keyboard_type=ft.KeyboardType.EMAIL,
                            error=shown or None,
                            suffix_icon=ft.Icon(ft.Icons.CHECK_CIRCLE, color=ft.Colors.GREEN) if show_tick else None,
                            on_change=typed,
                            on_blur=left,
                            on_submit=lambda e: submit(),
                        ),
                        ft.OutlinedButton("Submit", on_click=submit),
                    ],
                ),
            ],
        ),
    )


@ft.component
def App():
    return ft.Column(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        spacing=12,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("When to show errors", size=24, weight=ft.FontWeight.BOLD),
            ft.Text('Type "ada", move to the next card, come back, finish the address.', size=13),
            *[TimedField(i + 1, title, text, key=title) for i, (title, text) in enumerate(STRATEGIES)],
        ],
    )


def main(page: ft.Page):
    page.title = "When to show errors"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
