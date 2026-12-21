"""
Example 04 - Text Input
=======================
TextField is how users type. On a phone, the RIGHT keyboard_type matters a
lot: an email field should show '@', a phone field a number pad.

Every TextField's .value is a STRING - even the age field. Convert it
yourself (int(...)), and expect it to be empty or wrong. Proper validation
is Module 06.

Run it - ideally on your phone to see the different keyboards:
    flet run examples/04_text_input.py
    flet run --android examples/04_text_input.py
"""

import flet as ft


def main(page: ft.Page):
    page.title = "Text Input"
    page.padding = 20
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH  # fields fill the width
    page.scroll = ft.ScrollMode.AUTO

    name = ft.TextField(
        label="Name",
        prefix_icon=ft.Icons.PERSON,
        capitalization=ft.TextCapitalization.WORDS,  # phone keyboard capitalises
        hint_text="Ada Lovelace",
    )
    email = ft.TextField(
        label="Email",
        prefix_icon=ft.Icons.EMAIL,
        keyboard_type=ft.KeyboardType.EMAIL,
        helper="We'll never share it",
    )
    phone = ft.TextField(
        label="Phone",
        prefix_icon=ft.Icons.PHONE,
        keyboard_type=ft.KeyboardType.PHONE,
        expand=True,  # take the Row's spare width (Module 03 explains)
    )
    age = ft.TextField(
        label="Age",
        keyboard_type=ft.KeyboardType.NUMBER,
        input_filter=ft.NumbersOnlyInputFilter(),  # blocks anything but digits
        width=120,
    )
    password = ft.TextField(label="Password", password=True, can_reveal_password=True)
    bio = ft.TextField(
        label="Short bio",
        multiline=True,
        min_lines=3,
        max_lines=5,
        max_length=160,  # shows a 0/160 counter
    )
    submitted = ft.Text()

    # Live preview: rebuilt every time ANY field changes.
    preview = ft.Text()

    def refresh_preview(e=None):
        age_text = f", {age.value}" if age.value else ""
        preview.value = (
            f"{name.value or '(no name)'}{age_text}\n"
            f"{email.value or '(no email)'} · {phone.value or '(no phone)'}\n"
            f"Password is {len(password.value or '')} characters long\n"
            f"{bio.value or '(no bio)'}"
        )
        page.update()

    for field in (name, email, phone, age, password, bio):
        field.on_change = refresh_preview  # fires on every keystroke

    # on_submit fires when the user presses Enter / the keyboard's "done" key.
    def submit(e):
        submitted.value = f"Submitted with Enter: {e.control.value!r}"
        page.update()

    name.on_submit = submit

    refresh_preview()

    page.add(
        name,
        email,
        ft.Row([phone, age], vertical_alignment=ft.CrossAxisAlignment.START),
        password,
        bio,
        submitted,
        ft.Text("Live preview", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.Container(
            padding=12,
            border_radius=8,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            content=preview,
        ),
    )


if __name__ == "__main__":
    ft.run(main)
