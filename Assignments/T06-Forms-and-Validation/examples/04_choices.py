"""
Example 04 - Choices: Dropdowns, Radios, Checkboxes, Dates
==========================================================
Not every answer is typed. Choosing from a list is faster on a phone and
can't be misspelled, but it still needs checking:

  Dropdown      one of many (long list)       error shown with error_text=
  RadioGroup    one of a few, all visible     no error property: add a Text
  Checkboxes    several of a few              "pick 1 to 3": check the COUNT
  Slider        a number in a range           can't be invalid: no check needed
  Switch        on / off                      can't be invalid either
  DatePicker    a date, in a pop-up           check it (age, not in the future)
  Checkbox      "I agree"                     error=True only turns it red (a
                                              bool, not a message): add a Text

Also here: a CONDITIONAL field. The phone number box only appears (and is
only required) when you choose to be contacted by phone or text.

Choices are complete the moment they're made, so there's no "leave the
field" moment. Errors appear after the first Submit and then update live.

Run it:
    flet run examples/04_choices.py
"""

import datetime

import flet as ft
from validators import at_least_age, first_error, required

YEARS = ["Freshman", "Sophomore", "Junior", "Senior", "Graduate"]
CONTACT = {"email": "Email", "phone": "Phone call", "text": "Text message"}
INTERESTS = ["Games", "Web", "Mobile", "AI", "Robotics", "Security"]

EMPTY = {
    "year": None,
    "contact": None,
    "phone": "",
    "interests": [],
    "hours": 5,
    "newsletter": False,
    "birthday": None,  # a datetime.date
    "agree": False,
}


def find_errors(a: dict) -> dict:
    """Every rule in one place. Returns {field: message} for the problems."""
    errors = {
        "year": required(a["year"], "Your year"),
        "contact": required(a["contact"], "A contact method"),
        "phone": first_error(required(a["phone"], "A phone number"), "" if len(a["phone"]) == 10 else "Use 10 digits")
        if a["contact"] in ("phone", "text")  # only required when it's shown
        else "",
        "interests": "Pick at least 1" if not a["interests"] else ("Pick at most 3" if len(a["interests"]) > 3 else ""),
        "birthday": first_error(required(a["birthday"], "Your date of birth"), at_least_age(a["birthday"], 13)),
        "agree": "" if a["agree"] else "Please accept the rules to continue",
    }
    return {name: message for name, message in errors.items() if message}


def error_text(message: str):
    """A red line under controls that have no error property of their own."""
    return ft.Text(message, color=ft.Colors.RED_700, size=12, visible=bool(message))


@ft.component
def App():
    answers, set_answers = ft.use_state(EMPTY)
    submitted, set_submitted = ft.use_state(False)
    picking_date, set_picking_date = ft.use_state(False)
    done, set_done = ft.use_state(False)

    errors = find_errors(answers)
    shown = errors if submitted else {}  # what the user gets to see

    def put(name, value):
        set_answers(lambda a: {**a, name: value})

    def toggle_interest(item, checked):
        chosen = [i for i in answers["interests"] if i != item]  # a new list
        put("interests", chosen + [item] if checked else chosen)

    def date_chosen(e):
        # The picker gives a datetime in UTC. Convert to local time BEFORE taking
        # the date, or anyone east of London gets the day before.
        put("birthday", e.control.value.astimezone().date())
        set_picking_date(False)

    def submit():
        set_submitted(True)
        if not errors:
            set_done(True)

    def restart():
        set_answers(EMPTY)
        set_submitted(False)
        set_done(False)

    # The date picker is a dialog: use_dialog shows it while picking_date is True.
    ft.use_dialog(
        ft.DatePicker(
            value=answers["birthday"] or datetime.date(2005, 1, 1),
            first_date=datetime.date(1920, 1, 1),
            last_date=datetime.date.today(),
            help_text="Date of birth",
            on_change=date_chosen,
            on_dismiss=lambda e: set_picking_date(False),
        )
        if picking_date
        else None
    )

    if done:
        return ft.Column(
            controls=[
                ft.Icon(ft.Icons.CHECK_CIRCLE, color=ft.Colors.GREEN, size=56),
                ft.Text("Thanks! We got:", size=20, weight=ft.FontWeight.BOLD),
                *[ft.Text(f"{name}: {value}") for name, value in answers.items()],
                ft.TextButton("Start again", on_click=restart),
            ]
        )

    show_phone = answers["contact"] in ("phone", "text")
    birthday = answers["birthday"]

    return ft.Column(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        spacing=10,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Club sign-up", size=24, weight=ft.FontWeight.BOLD),
            # ---- Dropdown --------------------------------------------------
            ft.Dropdown(
                label="Year",
                value=answers["year"],
                options=[ft.DropdownOption(key=y, text=y) for y in YEARS],
                error_text=shown.get("year"),
                expand=True,
                on_select=lambda e: put("year", e.control.value),
            ),
            # ---- RadioGroup + conditional field ---------------------------
            ft.Text("How should we contact you?", weight=ft.FontWeight.W_500),
            ft.RadioGroup(
                value=answers["contact"],
                on_change=lambda e: put("contact", e.control.value),
                content=ft.Row(controls=[ft.Radio(value=k, label=v) for k, v in CONTACT.items()]),
            ),
            error_text(shown.get("contact", "")),
            ft.TextField(
                label="Phone number",
                visible=show_phone,
                value=answers["phone"],
                keyboard_type=ft.KeyboardType.PHONE,
                input_filter=ft.NumbersOnlyInputFilter(),
                max_length=10,
                error=shown.get("phone"),
                on_change=lambda e: put("phone", e.control.value),
            ),
            # ---- Checkboxes: several of a few -----------------------------
            ft.Text("Interests (1 to 3)", weight=ft.FontWeight.W_500),
            ft.Row(
                wrap=True,
                spacing=0,
                controls=[
                    ft.Container(  # width on the Container: on a Checkbox it scales the box
                        width=110,
                        content=ft.Checkbox(
                            label=item,
                            value=item in answers["interests"],
                            on_change=lambda e, item=item: toggle_interest(item, e.control.value),
                        ),
                    )
                    for item in INTERESTS
                ],
            ),
            error_text(shown.get("interests", "")),
            # ---- Slider and Switch: can't be invalid ----------------------
            ft.Text(f"Hours per week: {answers['hours']}", weight=ft.FontWeight.W_500),
            ft.Slider(
                min=0,
                max=20,
                divisions=20,
                value=answers["hours"],
                label="{value}",
                on_change=lambda e: put("hours", int(e.control.value)),
            ),
            ft.Switch(label="Send me the newsletter", value=answers["newsletter"], on_change=lambda e: put("newsletter", e.control.value)),
            # ---- Date picker ----------------------------------------------
            ft.Row(
                controls=[
                    ft.Text(f"Born: {birthday:%B %d, %Y}" if birthday else "Date of birth: not set", expand=True),
                    ft.OutlinedButton("Choose date", icon=ft.Icons.CALENDAR_MONTH, on_click=lambda: set_picking_date(True)),
                ]
            ),
            error_text(shown.get("birthday", "")),
            # ---- Agree checkbox -------------------------------------------
            ft.Checkbox(
                label="I accept the club rules",
                value=answers["agree"],
                error="agree" in shown,  # a bool: turns the box red
                on_change=lambda e: put("agree", e.control.value),
            ),
            error_text(shown.get("agree", "")),
            ft.Button("Submit", icon=ft.Icons.SEND, height=44, on_click=submit),
            ft.Text(
                f"{len(errors)} problem(s) to fix" if submitted and errors else "",
                color=ft.Colors.RED_700,
                text_align=ft.TextAlign.CENTER,
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "Choices"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
