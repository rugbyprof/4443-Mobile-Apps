"""
Example 08 - Registration Form (practical application)
======================================================
A sign-up form for a campus app that uses everything in this module:

    validators.py      every rule is a shared, tested function     (Ex 02)
    reward early,      errors appear after you leave a field, then
    punish late        clear the moment they're fixed              (Ex 03)
    choices            radio, date picker, checkbox, switch        (Ex 04)
    conditional        Student ID only appears (and is only
                       required) for students                      (Ex 04)
    cross-field        confirm password; checklist                 (Ex 05)
    submit flow        Enter moves on, focus the first problem,
                       busy state, server can still say no         (Ex 06)
    form model         Form class + Form* field components         (Ex 07)

New here:
    ASYNC CHECK        when you leave the Username field, a pretend
                       server checks whether it's free (spinner, then
                       a tick or an error). Answers are stored BY
                       USERNAME, so a slow answer about an old name can
                       never be shown as the answer for the new one.
    PROGRESS           "5 of 8 done" is derived from the errors.

Taken usernames: admin, ada, grace, root, alan.

Run it:
    flet run examples/08_registration_form.py
"""

import asyncio
import datetime
from dataclasses import dataclass, field

import flet as ft
from validators import (
    PASSWORD_RULES,
    at_least_age,
    email,
    first_error,
    matches,
    password,
    required,
    username,
)

TAKEN = {"admin", "ada", "grace", "root", "alan"}
ROLES = {"student": "Student", "faculty": "Faculty", "staff": "Staff"}
TEXT_FIELDS = ["username", "email", "password", "confirm", "full_name", "student_id"]  # focus order

EMPTY = {
    "username": "",
    "email": "",
    "password": "",
    "confirm": "",
    "full_name": "",
    "birthday": None,
    "role": None,
    "student_id": "",
    "newsletter": False,
    "terms": False,
}


# ===========================================================================
# Pretend server (Module 12 replaces this with a real one)
# ===========================================================================
async def server_username_free(name: str) -> bool:
    await asyncio.sleep(0.8)
    return name not in TAKEN


async def server_register(values: dict) -> dict:
    """The server checks again: never trust the app alone. Returns {field: error}."""
    await asyncio.sleep(1.2)
    if values["username"].strip().lower() in TAKEN:
        return {"username": False}
    return {}


# ===========================================================================
# MODEL - Example 07's Form, plus what this form needs
# ===========================================================================
@ft.observable
@dataclass
class Form:
    values: dict
    touched: dict = field(default_factory=dict)
    submitted: bool = False

    def check(self) -> dict:
        return {}

    @property
    def errors(self) -> dict:
        return {name: message for name, message in self.check().items() if message}

    def error_for(self, name: str):
        if self.touched.get(name) or self.submitted:
            return self.errors.get(name)
        return None

    def set(self, name: str, value):
        self.values[name] = value

    def touch(self, name: str):
        self.touched[name] = True

    def submit(self) -> bool:
        self.submitted = True
        return not self.errors


@dataclass
class RegistrationForm(Form):
    checking: str = ""  # the username the server is checking right now
    availability: dict = field(default_factory=dict)  # username -> True (free) / False (taken)
    busy: bool = False

    @property
    def is_student(self) -> bool:
        return self.values["role"] == "student"

    def clean_username(self) -> str:
        return self.values["username"].strip().lower()

    def check(self) -> dict:
        v = self.values
        name = self.clean_username()
        return {
            "username": first_error(
                required(name, "Username"),
                username(name),
                "That username is taken" if self.availability.get(name) is False else "",
            ),
            "email": first_error(required(v["email"], "Email"), email(v["email"])),
            "password": first_error(required(v["password"], "A password"), password(v["password"])),
            "confirm": first_error(
                "" if v["confirm"] else "Type the password again",
                matches(v["confirm"], v["password"], "The passwords don't match"),
            ),
            "full_name": required(v["full_name"], "Your name"),
            "birthday": first_error(required(v["birthday"], "Your date of birth"), at_least_age(v["birthday"], 13)),
            "role": required(v["role"], "Your role"),
            "student_id": first_error(
                required(v["student_id"], "Your student ID"),
                "" if len(v["student_id"]) == 9 else "A student ID has 9 digits",
            )
            if self.is_student
            else "",
            "terms": "" if v["terms"] else "You need to accept the terms",
        }

    @property
    def required_fields(self) -> list:
        fields = ["username", "email", "password", "confirm", "full_name", "birthday", "role", "terms"]
        return fields + (["student_id"] if self.is_student else [])

    async def check_username(self):
        """Ask the server whether the username is free (on leaving the field)."""
        name = self.clean_username()
        if username(name) or not name or name in self.availability:
            return  # badly formed, empty, or we already know
        self.checking = name
        free = await server_username_free(name)
        self.availability[name] = free  # stored BY NAME: can't be mixed up
        if self.checking == name:
            self.checking = ""


FormContext = ft.create_context(None)


# ===========================================================================
# VIEW - field components (Example 07's, plus a few more)
# ===========================================================================
@ft.component
def FormTextField(name: str, label: str, on_enter=None, **extra):
    form = ft.use_context(FormContext)
    return ft.TextField(
        label=label,
        value=form.values[name],
        error=form.error_for(name),
        read_only=form.busy,
        on_change=lambda e: form.set(name, e.control.value),
        on_blur=lambda e: form.touch(name),
        on_submit=on_enter,
        **extra,
    )


@ft.component
def UsernameField(ref, on_enter):
    form = ft.use_context(FormContext)
    name = form.clean_username()
    if form.checking and form.checking == name:
        status = ft.ProgressRing(width=16, height=16, stroke_width=2)
    elif form.availability.get(name) and not form.errors.get("username"):
        status = ft.Icon(ft.Icons.CHECK_CIRCLE, color=ft.Colors.GREEN, size=20)
    else:
        status = None

    async def left(e):
        form.touch("username")
        await form.check_username()

    return ft.TextField(
        ref=ref,
        label="Username",
        value=form.values["username"],
        error=form.error_for("username"),
        helper="3-16 letters, digits or _",
        read_only=form.busy,
        autocorrect=False,
        prefix_icon=ft.Icons.ALTERNATE_EMAIL,
        suffix=status,  # suffix (not suffix_icon): keeps the ring small
        text_input_action=ft.TextInputAction.NEXT,
        on_change=lambda e: form.set("username", e.control.value),
        on_blur=left,
        on_submit=on_enter,
    )


@ft.component
def PasswordChecklist():
    form = ft.use_context(FormContext)
    pw = form.values["password"]
    return ft.Row(
        wrap=True,
        spacing=12,
        run_spacing=0,
        controls=[
            ft.Row(
                tight=True,
                spacing=4,
                controls=[
                    ft.Icon(
                        ft.Icons.CHECK if ok(pw) else ft.Icons.CLOSE,
                        size=14,
                        color=ft.Colors.GREEN if ok(pw) else ft.Colors.GREY_500,
                    ),
                    ft.Text(text, size=12, color=ft.Colors.GREY_700),
                ],
            )
            for text, ok in PASSWORD_RULES
        ],
    )


@ft.component
def FormDateField(name: str, label: str):
    form = ft.use_context(FormContext)
    picking, set_picking = ft.use_state(False)
    value = form.values[name]

    def chosen(e):
        form.set(name, e.control.value.astimezone().date())  # UTC -> local, then the date
        form.touch(name)
        set_picking(False)

    ft.use_dialog(
        ft.DatePicker(
            value=value or datetime.date(2005, 1, 1),
            first_date=datetime.date(1920, 1, 1),
            last_date=datetime.date.today(),
            help_text=label,
            on_change=chosen,
            on_dismiss=lambda e: set_picking(False),
        )
        if picking
        else None
    )
    return ft.TextField(
        label=label,
        value=f"{value:%B %d, %Y}" if value else "",
        read_only=True,  # typed dates are error-prone: use the picker
        error=form.error_for(name),
        prefix_icon=ft.Icons.CAKE,
        suffix_icon=ft.Icons.CALENDAR_MONTH,
        on_click=lambda e: None if form.busy else set_picking(True),
    )


@ft.component
def FormRadio(name: str, choices: dict):
    form = ft.use_context(FormContext)
    message = form.error_for(name)

    def changed(e):
        form.set(name, e.control.value)
        form.touch(name)

    return ft.Column(
        spacing=0,
        controls=[
            ft.RadioGroup(
                value=form.values[name],
                on_change=changed,
                content=ft.Row([ft.Radio(value=k, label=v) for k, v in choices.items()]),
            ),
            ft.Text(message or "", color=ft.Colors.RED_700, size=12, visible=bool(message)),
        ],
    )


@ft.component
def FormCheckbox(name: str, label: str):
    form = ft.use_context(FormContext)
    message = form.error_for(name)
    return ft.Column(
        spacing=0,
        controls=[
            ft.Checkbox(
                label=label,
                value=form.values[name],
                error=bool(message),  # a bool: just turns it red
                on_change=lambda e: form.set(name, e.control.value),
            ),
            ft.Text(message or "", color=ft.Colors.RED_700, size=12, visible=bool(message)),
        ],
    )


@ft.component
def Progress():
    form = ft.use_context(FormContext)
    needed = form.required_fields
    done = sum(1 for name in needed if name not in form.errors)
    return ft.Column(
        spacing=4,
        controls=[
            ft.Text(f"{done} of {len(needed)} required fields done", size=12, color=ft.Colors.GREY_700),
            ft.ProgressBar(value=done / len(needed), color=ft.Colors.INDIGO, bgcolor=ft.Colors.GREY_200),
        ],
    )


def section(title: str):
    return ft.Text(title, size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.INDIGO)


# ===========================================================================
# The screens
# ===========================================================================
@ft.component
def RegistrationScreen(on_done):
    form = ft.use_context(FormContext)
    refs = ft.use_ref(lambda: {name: ft.Ref() for name in TEXT_FIELDS}).current

    async def focus(name):
        if refs[name].current:
            await refs[name].current.focus()

    def next_field(name):
        """on_submit handler for a field: Enter moves to the next visible text field."""
        order = [n for n in TEXT_FIELDS if n != "student_id" or form.is_student]

        async def go(e):
            later = order[order.index(name) + 1 :]
            if later:
                await focus(later[0])

        return go

    async def submit():
        if not form.submit():
            first = next((n for n in TEXT_FIELDS if n in form.errors), None)
            if first:
                await focus(first)
            return
        form.busy = True
        answer = await server_register(dict(form.values))
        form.busy = False
        if "username" in answer:  # the server knows better than our cache
            form.availability[form.clean_username()] = answer["username"]
            await focus("username")
        else:
            on_done(dict(form.values))

    problems = len(form.errors) if form.submitted else 0

    return ft.Column(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        spacing=12,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Create your account", size=24, weight=ft.FontWeight.BOLD),
            Progress(),
            section("Account"),
            UsernameField(ref=refs["username"], on_enter=next_field("username")),
            FormTextField(
                "email",
                "Email",
                ref=refs["email"],
                on_enter=next_field("email"),
                keyboard_type=ft.KeyboardType.EMAIL,
                prefix_icon=ft.Icons.EMAIL,
                text_input_action=ft.TextInputAction.NEXT,
            ),
            FormTextField(
                "password",
                "Password",
                ref=refs["password"],
                on_enter=next_field("password"),
                password=True,
                can_reveal_password=True,
                prefix_icon=ft.Icons.LOCK,
                text_input_action=ft.TextInputAction.NEXT,
            ),
            PasswordChecklist(),
            FormTextField(
                "confirm",
                "Confirm password",
                ref=refs["confirm"],
                on_enter=next_field("confirm"),
                password=True,
                can_reveal_password=True,
                prefix_icon=ft.Icons.LOCK_OUTLINE,
                text_input_action=ft.TextInputAction.NEXT,
            ),
            section("About you"),
            FormTextField(
                "full_name",
                "Full name",
                ref=refs["full_name"],
                on_enter=next_field("full_name"),
                capitalization=ft.TextCapitalization.WORDS,
                prefix_icon=ft.Icons.BADGE,
            ),
            FormDateField("birthday", "Date of birth"),
            ft.Text("I am", weight=ft.FontWeight.W_500),
            FormRadio("role", ROLES),
            FormTextField(
                "student_id",
                "Student ID",
                ref=refs["student_id"],
                visible=form.is_student,  # conditional field
                keyboard_type=ft.KeyboardType.NUMBER,
                input_filter=ft.NumbersOnlyInputFilter(),
                max_length=9,
                prefix_icon=ft.Icons.NUMBERS,
            ),
            section("Finally"),
            ft.Switch(
                label="Send me campus news",
                value=form.values["newsletter"],
                on_change=lambda e: form.set("newsletter", e.control.value),
            ),
            FormCheckbox("terms", "I accept the terms of use"),
            ft.Button(
                "Creating account..." if form.busy else "Create account",
                icon=None if form.busy else ft.Icons.PERSON_ADD,
                height=48,
                disabled=form.busy,
                on_click=submit,
            ),
            ft.ProgressBar(visible=form.busy),
            ft.Text(
                f"{problems} field(s) need attention" if problems else "",
                color=ft.Colors.RED_700,
                text_align=ft.TextAlign.CENTER,
            ),
        ],
    )


@ft.component
def Welcome(values: dict, on_again):
    role = ROLES[values["role"]]
    rows = [
        ("Username", "@" + values["username"].strip().lower()),
        ("Email", values["email"].strip().lower()),
        ("Name", values["full_name"].strip()),
        ("Born", f"{values['birthday']:%B %d, %Y}"),
        ("Role", role + (f" ({values['student_id']})" if values["role"] == "student" else "")),
        ("Campus news", "Yes" if values["newsletter"] else "No"),
    ]
    return ft.Column(
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Icon(ft.Icons.VERIFIED_USER, size=64, color=ft.Colors.INDIGO),
            ft.Text(f"Welcome, {values['full_name'].split()[0]}!", size=24, weight=ft.FontWeight.BOLD),
            ft.Card(
                content=ft.Container(
                    padding=16,
                    content=ft.Column(
                        controls=[
                            ft.Row([ft.Text(k, width=100, color=ft.Colors.GREY_700), ft.Text(v, expand=True)])
                            for k, v in rows
                        ]
                    ),
                )
            ),
            ft.Text("The password is never shown again, not even here.", size=12, color=ft.Colors.GREY_700),
            ft.TextButton("Register someone else", on_click=on_again),
        ],
    )


@ft.component
def App():
    form, set_form = ft.use_state(lambda: RegistrationForm(values=dict(EMPTY)))
    registered, set_registered = ft.use_state(None)

    def again():
        set_form(RegistrationForm(values=dict(EMPTY)))  # a brand-new form object
        set_registered(None)

    if registered:
        return Welcome(registered, on_again=again)
    return FormContext(form, lambda: RegistrationScreen(on_done=set_registered))


def main(page: ft.Page):
    page.title = "Registration"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
