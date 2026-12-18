"""
Example 06 - The Submit Flow
============================
What happens between "the user presses Submit" and "it worked":

  1. ENTER MOVES ON      on_submit of each field focuses the next one; the
                         last one submits. On a phone, text_input_action
                         puts "Next" / "Done" on the keyboard's Enter key.
  2. CHECK EVERYTHING    submitted = True makes every error visible.
  3. GO TO THE PROBLEM   focus the FIRST field with an error, so the user
                         doesn't have to hunt for it.
  4. BUSY                lock the form and show progress while waiting.
                         The disabled button also stops a double tap
                         sending it twice.
  5. SERVER SAYS NO      the server can reject things the app can't know
                         (here: the username is taken). Show its message ON
                         the field, and clear it once that field changes.
  6. DONE                show the result.

Focusing a field needs a REFERENCE to the actual control. ft.Ref() is a
box that Flet fills with the control you pass it to (ref=...). use_ref
keeps the SAME boxes across re-runs. focus() is async, so we await it.

Taken usernames on our pretend server: admin, ada, grace, root.

Run it:
    flet run examples/06_submit_flow.py
"""

import asyncio

import flet as ft
from validators import email, first_error, password, required, username

FIELDS = ["username", "email", "password"]  # in screen order
LABELS = {"username": "Username", "email": "Email", "password": "Password"}
EMPTY = {name: "" for name in FIELDS}
TAKEN = {"admin", "ada", "grace", "root"}


async def pretend_server(values: dict) -> dict:
    """Stands in for a real server (Module 12). Returns {field: error}."""
    await asyncio.sleep(1.5)  # the network is slow
    if values["username"].strip().lower() in TAKEN:
        return {"username": "That username is taken. Try another."}
    return {}


def find_errors(v: dict) -> dict:
    errors = {
        "username": first_error(required(v["username"], "Username"), username(v["username"])),
        "email": first_error(required(v["email"], "Email"), email(v["email"])),
        "password": first_error(required(v["password"], "Password"), password(v["password"])),
    }
    return {name: message for name, message in errors.items() if message}


@ft.component
def App():
    values, set_values = ft.use_state(EMPTY)
    touched, set_touched = ft.use_state({})
    submitted, set_submitted = ft.use_state(False)
    busy, set_busy = ft.use_state(False)
    server_errors, set_server_errors = ft.use_state({})
    created, set_created = ft.use_state("")

    # One ft.Ref per field. use_ref(function) builds the dict ONCE and keeps it.
    refs = ft.use_ref(lambda: {name: ft.Ref() for name in FIELDS}).current

    errors = {**find_errors(values), **server_errors}  # the app's checks + the server's

    def shown(name):
        return errors.get(name) if (touched.get(name) or submitted or name in server_errors) else None

    def typed(name, text):
        set_values(lambda v: {**v, name: text})
        if name in server_errors:  # the server's answer was about the OLD text
            set_server_errors(lambda s: {k: m for k, m in s.items() if k != name})

    async def focus(name):
        await refs[name].current.focus()

    async def enter_pressed(name):
        position = FIELDS.index(name)
        if position + 1 < len(FIELDS):
            await focus(FIELDS[position + 1])  # 1. Enter moves on
        else:
            await submit()

    async def submit():
        set_submitted(True)  # 2. show every error
        problems = find_errors(values)
        if problems:
            await focus(next(name for name in FIELDS if name in problems))  # 3. go to the first one
            return
        set_busy(True)  # 4. busy (the screen updates now, during the wait)
        answer = await pretend_server(values)
        set_busy(False)
        if answer:
            set_server_errors(answer)  # 5. the server said no
            await focus(next(iter(answer)))
        else:
            set_created(values["username"].strip())  # 6. done

    def restart():
        set_values(EMPTY)
        set_touched({})
        set_submitted(False)
        set_server_errors({})
        set_created("")

    if created:
        return ft.Column(
            controls=[
                ft.Icon(ft.Icons.CELEBRATION, size=56, color=ft.Colors.GREEN),
                ft.Text(f"Welcome, {created}!", size=22, weight=ft.FontWeight.BOLD),
                ft.TextButton("Create another", on_click=restart),
            ]
        )

    def field(name, **extra):
        last = name == FIELDS[-1]
        return ft.TextField(
            ref=refs[name],
            label=LABELS[name],
            value=values[name],
            error=shown(name),
            # read_only, not disabled: a disabled field can't take focus, and
            # focus() right after busy ends could reach it before it's re-enabled.
            read_only=busy,
            text_input_action=ft.TextInputAction.DONE if last else ft.TextInputAction.NEXT,
            on_change=lambda e: typed(name, e.control.value),
            on_blur=lambda e: set_touched(lambda t: {**t, name: True}),
            on_submit=lambda e: enter_pressed(name),
            **extra,
        )

    return ft.Column(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        spacing=14,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Create account", size=24, weight=ft.FontWeight.BOLD),
            field("username", autofocus=True, autocorrect=False, prefix_icon=ft.Icons.PERSON),
            field("email", keyboard_type=ft.KeyboardType.EMAIL, prefix_icon=ft.Icons.EMAIL),
            field("password", password=True, can_reveal_password=True, prefix_icon=ft.Icons.LOCK),
            ft.Button(
                "Creating account..." if busy else "Create account",
                icon=None if busy else ft.Icons.PERSON_ADD,
                height=44,
                disabled=busy,  # no double submits
                on_click=submit,
            ),
            ft.ProgressBar(visible=busy),
            ft.Text("Press Enter to move between fields. Try the username ada.", size=12, color=ft.Colors.GREY_700),
        ],
    )


def main(page: ft.Page):
    page.title = "Submit flow"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
