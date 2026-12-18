"""
Example 01 - Text Inputs, Controlled
====================================
A gallery of TextField settings that make typing on a phone easier, plus
the idea this whole module is built on: the CONTROLLED input.

  CONTROLLED: the field shows a value from state  (value=values["email"])
              and every keystroke stores the new text  (on_change=...).
              The state is the truth; the field just displays it.

Because the app always has the current text, it can also CHANGE it:
"Fill sample" and "Clear all" just set state, and every field follows.

Settings to look for (each is one line below):
  keyboard_type     which keyboard a phone shows (email has @, phone has digits)
  capitalization    capitalise words/sentences/everything as you type
  input_filter      refuse characters as they're typed (digits only, ...)
  max_length        a limit, with a live counter under the field
  password          dots instead of letters; can_reveal_password adds an eye
  multiline         several lines; min_lines / max_lines set the height
  prefix / suffix   text or icons inside the box ($, @, a clear button)
  helper            a hint under the field

Run it (try it on a phone too, to see the different keyboards):
    flet run examples/01_text_inputs.py
"""

import flet as ft

EMPTY = {"name": "", "email": "", "phone": "", "price": "", "password": "", "bio": ""}
SAMPLE = {
    "name": "Ada Lovelace",
    "email": "ada@example.com",
    "phone": "9405550123",
    "price": "12.50",
    "password": "Engine1843",
    "bio": "Wrote the first published algorithm.",
}


@ft.component
def App():
    values, set_values = ft.use_state(EMPTY)

    # A handler FACTORY (Module 04): change("email") makes the handler for the email field.
    def change(name):
        return lambda e: set_values(lambda v: {**v, name: e.control.value})

    return ft.Column(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        spacing=14,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Text inputs", size=24, weight=ft.FontWeight.BOLD),
            ft.TextField(
                label="Full name",
                value=values["name"],
                on_change=change("name"),
                capitalization=ft.TextCapitalization.WORDS,
                prefix_icon=ft.Icons.PERSON,
            ),
            ft.TextField(
                label="Email",
                value=values["email"],
                on_change=change("email"),
                keyboard_type=ft.KeyboardType.EMAIL,
                prefix_icon=ft.Icons.EMAIL,
                autocorrect=False,
            ),
            ft.TextField(
                label="Phone",
                value=values["phone"],
                on_change=change("phone"),
                keyboard_type=ft.KeyboardType.PHONE,
                input_filter=ft.NumbersOnlyInputFilter(),  # letters can't even be typed
                max_length=10,  # shows a 0/10 counter
                prefix_icon=ft.Icons.PHONE,
                helper="Digits only, 10 of them",
            ),
            ft.TextField(
                label="Price",
                value=values["price"],
                on_change=change("price"),
                keyboard_type=ft.KeyboardType.NUMBER,
                # The WHOLE text must match: digits, at most one dot, two decimals.
                input_filter=ft.InputFilter(regex_string=r"^\d*\.?\d{0,2}$", allow=True),
                prefix="$ ",
            ),
            ft.TextField(
                label="Password",
                value=values["password"],
                on_change=change("password"),
                password=True,
                can_reveal_password=True,  # the eye icon
                prefix_icon=ft.Icons.LOCK,
            ),
            ft.TextField(
                label="Short bio",
                value=values["bio"],
                on_change=change("bio"),
                multiline=True,
                min_lines=2,
                max_lines=4,
                max_length=120,
                capitalization=ft.TextCapitalization.SENTENCES,
            ),
            ft.Row(
                controls=[
                    ft.Button("Fill sample", icon=ft.Icons.AUTO_FIX_HIGH, on_click=lambda: set_values(SAMPLE)),
                    ft.OutlinedButton("Clear all", icon=ft.Icons.CLEAR_ALL, on_click=lambda: set_values(EMPTY)),
                ]
            ),
            ft.Divider(),
            ft.Text("What the app has (state):", weight=ft.FontWeight.BOLD),
            ft.Container(
                padding=10,
                border_radius=8,
                bgcolor=ft.Colors.GREY_100,
                content=ft.Text(
                    "\n".join(f"{name}: {value!r}" for name, value in values.items()),
                    size=13,
                    selectable=True,
                ),
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "Text inputs"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
