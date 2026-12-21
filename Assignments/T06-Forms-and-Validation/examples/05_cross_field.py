"""
Example 05 - Rules Across Fields
================================
Some rules involve MORE THAN ONE field:

    "Confirm password" must equal "New password"
    "New password" must be different from "Current password"

The trap: you change field A, and field B's error should change too.
Type a new password, confirm it, then go back and change the NEW one:
the confirm field turns red, even though you didn't touch it.

There's no extra code for that. All errors are CALCULATED from ALL the
values on every run (derived state, Module 05), so every rule is always
re-checked. If errors were stored per field and updated in that field's
on_change, the confirm error would go stale.

Also here:
  * A live CHECKLIST for the password rules (from validators.PASSWORD_RULES)
    with a strength bar - help before the error, not just after.
  * "Reward early, punish late" (Example 03) for every field, using a
    `touched` dict: field name -> True once the user has left it.

Run it:
    flet run examples/05_cross_field.py
"""

import flet as ft
from validators import PASSWORD_RULES, first_error, matches, password, required

EMPTY = {"current": "", "new": "", "confirm": ""}
STRENGTH = [  # rules passed -> (label, colour)
    ("Too weak", ft.Colors.RED),
    ("Too weak", ft.Colors.RED),
    ("Weak", ft.Colors.ORANGE),
    ("Almost", ft.Colors.AMBER),
    ("Strong", ft.Colors.GREEN),
]


def find_errors(v: dict) -> dict:
    errors = {
        "current": required(v["current"], "Your current password"),
        "new": first_error(
            required(v["new"], "A new password"),
            password(v["new"]),
            "Choose a password you haven't used here" if v["new"] and v["new"] == v["current"] else "",  # cross-field
        ),
        "confirm": first_error(
            "" if v["confirm"] else "Type the password again",
            matches(v["confirm"], v["new"], "The passwords don't match"),  # cross-field
        ),
    }
    return {name: message for name, message in errors.items() if message}


@ft.component
def RuleChecklist(pw: str):
    passed = sum(ok(pw) for _, ok in PASSWORD_RULES)
    label, color = STRENGTH[passed]
    return ft.Column(
        spacing=2,
        controls=[
            ft.Row(
                controls=[
                    ft.ProgressBar(value=passed / len(PASSWORD_RULES), color=color, bgcolor=ft.Colors.GREY_200, expand=True),
                    ft.Text(label, size=12, color=color, width=60),
                ]
            ),
            *[
                ft.Row(
                    spacing=6,
                    controls=[
                        ft.Icon(
                            ft.Icons.CHECK_CIRCLE if ok(pw) else ft.Icons.RADIO_BUTTON_UNCHECKED,
                            size=16,
                            color=ft.Colors.GREEN if ok(pw) else ft.Colors.GREY_500,
                        ),
                        ft.Text(text, size=12, color=ft.Colors.GREY_800 if ok(pw) else ft.Colors.GREY_600),
                    ],
                )
                for text, ok in PASSWORD_RULES
            ],
        ],
    )


@ft.component
def App():
    values, set_values = ft.use_state(EMPTY)
    touched, set_touched = ft.use_state({})
    submitted, set_submitted = ft.use_state(False)
    saved, set_saved = ft.use_state(False)

    errors = find_errors(values)

    def shown(name):  # reward early, punish late
        return errors.get(name) if (touched.get(name) or submitted) else None

    def field(name, label, **extra):
        return ft.TextField(
            label=label,
            value=values[name],
            password=True,
            can_reveal_password=True,
            error=shown(name),
            on_change=lambda e: set_values(lambda v: {**v, name: e.control.value}),
            on_blur=lambda e: set_touched(lambda t: {**t, name: True}),
            **extra,
        )

    def save():
        set_submitted(True)
        if not errors:
            set_saved(True)

    def restart():
        set_values(EMPTY)
        set_touched({})
        set_submitted(False)
        set_saved(False)

    if saved:
        return ft.Column(
            controls=[
                ft.Icon(ft.Icons.LOCK_RESET, size=56, color=ft.Colors.GREEN),
                ft.Text("Password changed", size=22, weight=ft.FontWeight.BOLD),
                ft.TextButton("Do it again", on_click=restart),
            ]
        )

    return ft.Column(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        spacing=14,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Change password", size=24, weight=ft.FontWeight.BOLD),
            field("current", "Current password"),
            field("new", "New password"),
            RuleChecklist(values["new"]),
            field("confirm", "Confirm new password"),
            ft.Button("Save", icon=ft.Icons.SAVE, height=44, on_click=save),
            ft.Text(
                "Try: fill all three correctly, then change the NEW password. "
                "Confirm turns red without being touched.",
                size=12,
                color=ft.Colors.GREY_700,
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "Cross-field rules"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
