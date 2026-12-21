"""
Example 07 - A Reusable Form Model
==================================
Examples 05 and 06 repeated the same bookkeeping for every field:
values, touched, submitted, "should this error show yet?", on_change,
on_blur... This file writes that ONCE:

  MODEL   Form: an @ft.observable class (Module 05, Example 07) that holds
          values, touched and submitted, and knows when an error should
          show. A real form SUBCLASSES it and writes just one method,
          check(), with its rules.

  VIEW    FormTextField / FormDropdown / FormCheckbox: components that
          read the form from a context (Module 05, Example 08) and wire
          up value, error, on_change and on_blur themselves.

Adding a field is now one rule in check() and one line in the layout.

The model is plain Python, so it can be tested without a screen:
    python examples/07_form_model.py --demo

Run the app:
    flet run examples/07_form_model.py
"""

import sys
from dataclasses import dataclass, field

import flet as ft
from validators import email, first_error, max_length, min_length, required

TOPICS = ["Question", "Bug report", "Feedback"]


# ===========================================================================
# MODEL - reusable for any form
# ===========================================================================
@ft.observable
@dataclass
class Form:
    values: dict
    touched: dict = field(default_factory=dict)  # name -> True once the user has left it
    submitted: bool = False

    def check(self) -> dict:
        """Return {name: message} for every problem. Subclasses write this."""
        return {}

    @property
    def errors(self) -> dict:  # derived, always current
        return {name: message for name, message in self.check().items() if message}

    def error_for(self, name: str):
        """The message to SHOW for a field: reward early, punish late."""
        if self.touched.get(name) or self.submitted:
            return self.errors.get(name)
        return None

    def set(self, name: str, value):
        self.values[name] = value

    def touch(self, name: str):
        self.touched[name] = True

    def submit(self) -> bool:
        """Mark as submitted (shows every error). True if there are none."""
        self.submitted = True
        return not self.errors

    def reset(self, values: dict):
        self.values = dict(values)
        self.touched = {}
        self.submitted = False


# ---- One real form: just the starting values and the rules ----------------
EMPTY_CONTACT = {"name": "", "email": "", "topic": None, "message": "", "copy_me": True}


class ContactForm(Form):
    def check(self) -> dict:
        v = self.values
        return {
            "name": required(v["name"], "Your name"),
            "email": first_error(required(v["email"], "Email"), email(v["email"])),
            "topic": required(v["topic"], "A topic"),
            "message": first_error(
                required(v["message"], "A message"),
                min_length(v["message"], 10, "The message"),
                max_length(v["message"], 500, "The message"),
            ),
        }


# ===========================================================================
# VIEW - reusable field components
# ===========================================================================
FormContext = ft.create_context(None)


@ft.component
def FormTextField(name: str, label: str, **extra):
    form = ft.use_context(FormContext)
    return ft.TextField(
        label=label,
        value=form.values[name],
        error=form.error_for(name),
        on_change=lambda e: form.set(name, e.control.value),
        on_blur=lambda e: form.touch(name),
        **extra,  # anything else: keyboard_type, multiline, ...
    )


@ft.component
def FormDropdown(name: str, label: str, options: list):
    form = ft.use_context(FormContext)

    def selected(e):
        form.set(name, e.control.value)
        form.touch(name)  # a choice is finished the moment it's made

    return ft.Dropdown(
        label=label,
        value=form.values[name],
        expand=True,
        options=[ft.DropdownOption(key=o, text=o) for o in options],
        error_text=form.error_for(name),
        on_select=selected,
    )


@ft.component
def FormCheckbox(name: str, label: str):
    form = ft.use_context(FormContext)
    return ft.Checkbox(label=label, value=form.values[name], on_change=lambda e: form.set(name, e.control.value))


# ===========================================================================
# The screen
# ===========================================================================
@ft.component
def ContactScreen(on_sent):
    form = ft.use_context(FormContext)
    problems = len(form.errors) if form.submitted else 0

    def send():
        if form.submit():
            on_sent(dict(form.values))

    return ft.Column(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        spacing=14,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Contact us", size=24, weight=ft.FontWeight.BOLD),
            FormTextField("name", "Your name", capitalization=ft.TextCapitalization.WORDS),
            FormTextField("email", "Email", keyboard_type=ft.KeyboardType.EMAIL),
            FormDropdown("topic", "Topic", TOPICS),
            FormTextField("message", "Message", multiline=True, min_lines=3, max_lines=6, max_length=500),
            FormCheckbox("copy_me", "Email me a copy"),
            ft.Button("Send", icon=ft.Icons.SEND, height=44, on_click=send),
            ft.Text(
                f"{problems} field(s) need attention" if problems else "",
                color=ft.Colors.RED_700,
                text_align=ft.TextAlign.CENTER,
            ),
        ],
    )


@ft.component
def App():
    form, _ = ft.use_state(lambda: ContactForm(values=dict(EMPTY_CONTACT)))
    sent, set_sent = ft.use_state(None)  # a copy of the values once sent

    def send_another():
        form.reset(EMPTY_CONTACT)
        set_sent(None)

    if sent:
        return ft.Column(
            controls=[
                ft.Icon(ft.Icons.MARK_EMAIL_READ, size=56, color=ft.Colors.GREEN),
                ft.Text(f"Thanks, {sent['name']}!", size=22, weight=ft.FontWeight.BOLD),
                ft.Text(f"We'll answer your {sent['topic'].lower()} at {sent['email']}."),
                ft.TextButton("Send another", on_click=send_another),
            ]
        )
    return FormContext(form, lambda: ContactScreen(on_sent=set_sent))


def main(page: ft.Page):
    page.title = "Form model"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


# ===========================================================================
# The model without a screen
# ===========================================================================
def demo():
    form = ContactForm(values=dict(EMPTY_CONTACT))
    print("errors at the start:", form.errors)
    print("shown for email before anything:", form.error_for("email"))
    form.set("email", "ada@")
    form.touch("email")
    print("shown for email after leaving it:", form.error_for("email"))
    print("submit ->", form.submit(), "| now shown for name:", form.error_for("name"))
    for name, value in [("name", "Ada"), ("email", "ada@example.com"), ("topic", "Question"), ("message", "How do forms work?")]:
        form.set(name, value)
    print("after filling in: errors =", form.errors, "| submit ->", form.submit())


if __name__ == "__main__":
    if "--demo" in sys.argv:
        demo()
    else:
        ft.run(main)
