"""
Exercise 06 - Hackathon Team Sign-up
====================================
A sign-up form for a weekend hackathon. The new twist: the number of
fields CHANGES. A team has 2 to 4 members, each with a name and an email,
and you can add and remove member rows.

    PART A - the rules (plain Python, no screen)
        Finish A1-A4. Then check them:
            python exercise/team_signup.py --test
        All 10 checks must PASS before you start Part B.

    PART B - the form
        Finish B1-B5, then run it:
            flet run exercise/team_signup.py

Read the whole file first. TeamForm's provided methods (error_for, set,
touch, submit) work like Example 07's Form. AgreeBox, Confirmation and
TeamScreen are provided too.
"""

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import flet as ft

# Reuse the module's tested validators instead of copying them.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "examples"))
from validators import email, first_error, required  # noqa: E402

TRACKS = ["Web", "Mobile", "AI", "Hardware"]
MIN_MEMBERS = 2
MAX_MEMBERS = 4
TEAM_NAME_PATTERN = re.compile(r"^[A-Za-z0-9 ]+$")


def new_member(member_id: int) -> dict:
    return {"id": member_id, "name": "", "email": ""}


# ===========================================================================
# PART A - the rules
# ===========================================================================


# ---- A1 -------------------------------------------------------------------
def team_name_error(name: str) -> str:
    """Rules, checked in this order, on the name with spaces stripped:
    * empty                   -> "A team name is required"
    * fewer than 3 or more than 24 characters
                              -> "Use 3 to 24 characters"
    * anything except letters, digits and spaces (use TEAM_NAME_PATTERN)
                              -> "Use only letters, digits and spaces"
    * otherwise ""
    """
    # TODO A1
    return ""


# ---- A2 -------------------------------------------------------------------
def member_errors(member: dict, members: list) -> dict:
    """Errors for ONE member, as {"name": message, "email": message}.
    Use "" for no error. `members` is the whole team, for the last rule.
    * name:  required  -> "Name is required"
    * email: required  -> "Email is required"
             validators.email() must pass (use its message)
             must end with ".edu"  -> "Use a school email (.edu)"
             no OTHER member may have the same email (ignore case and
             spaces)       -> "Two members can't share an email"
    """
    # TODO A2
    return {}


@ft.observable
@dataclass
class TeamForm:
    team_name: str = ""
    track: str | None = None
    members: list[dict] = field(default_factory=lambda: [new_member(1), new_member(2)])
    captain: int | None = None  # the captain's member id
    agree: bool = False
    next_id: int = 3  # ids are never reused
    touched: dict = field(default_factory=dict)  # error key -> True once left
    submitted: bool = False

    # ---- A3 -----------------------------------------------------------------
    def check(self) -> dict:
        """ALL errors as one flat dict. Keys:
            "team_name", "track", "captain", "agree",
            f"member-{id}-name", f"member-{id}-email"   for every member
        Values are messages ("" for none).
        * team_name: team_name_error()
        * track:     required -> "Choose a track"
        * captain:   must be the id of a CURRENT member -> "Choose a captain"
        * agree:     must be True -> "Every team must accept the code of conduct"
        * members:   member_errors() for each one
        """
        # TODO A3
        return {}

    # ---- A4 -----------------------------------------------------------------
    def add_member(self):
        """Add an empty member with id next_id, then add 1 to next_id.
        Do nothing if the team already has MAX_MEMBERS."""
        pass  # TODO A4

    def remove_member(self, member_id: int):
        """Remove the member with this id. Do nothing if the team has only
        MIN_MEMBERS. If they were the captain, set captain back to None."""
        pass  # TODO A4

    # ---- provided -----------------------------------------------------------
    @property
    def errors(self) -> dict:
        return {key: message for key, message in self.check().items() if message}

    def error_for(self, key: str):
        """Reward early, punish late (Example 03)."""
        if self.touched.get(key) or self.submitted:
            return self.errors.get(key)
        return None

    def touch(self, key: str):
        self.touched[key] = True

    def set_member(self, member_id: int, part: str, value: str):
        for m in self.members:
            if m["id"] == member_id:
                m[part] = value

    def submit(self) -> bool:
        self.submitted = True
        return not self.errors


# ===========================================================================
# Self-test for Part A (provided):  python exercise/team_signup.py --test
# ===========================================================================
def _test():
    results = []

    def attempt(name, fn):
        try:
            ok = bool(fn())
        except Exception as error:
            name, ok = f"{name}  ({type(error).__name__}: {error})", False
        results.append(ok)
        print(("PASS  " if ok else "FAIL  ") + name)

    def team(*emails):
        form = TeamForm()
        form.members = [{"id": i + 1, "name": "X", "email": e} for i, e in enumerate(emails)]
        form.next_id = len(emails) + 1
        return form

    attempt(
        "A1 team_name_error(): empty, too short, too long",
        lambda: team_name_error("  ") == "A team name is required"
        and team_name_error("ab") == "Use 3 to 24 characters"
        and team_name_error("x" * 25) == "Use 3 to 24 characters",
    )
    attempt(
        "A1 team_name_error(): bad characters / good name",
        lambda: team_name_error("Team #1") == "Use only letters, digits and spaces"
        and team_name_error(" Null Pointers ") == "",
    )
    attempt(
        "A2 member_errors(): name and email required",
        lambda: member_errors(new_member(1), [new_member(1)]) == {"name": "Name is required", "email": "Email is required"},
    )
    attempt(
        "A2 member_errors(): bad address, then not .edu",
        lambda: member_errors({"id": 1, "name": "A", "email": "ada@"}, [])["email"] != ""
        and member_errors({"id": 1, "name": "A", "email": "ada@gmail.com"}, [])["email"] == "Use a school email (.edu)",
    )
    attempt(
        "A2 member_errors(): duplicate email (ignoring case and spaces)",
        lambda: member_errors(team("a@x.edu", " A@X.edu ").members[1], team("a@x.edu", " A@X.edu ").members)["email"]
        == "Two members can't share an email",
    )
    attempt(
        "A2 member_errors(): a good member has no errors",
        lambda: member_errors({"id": 1, "name": "Ada", "email": "ada@x.edu"}, [])
        == {"name": "", "email": ""},
    )

    def t_check():
        form = team("a@x.edu", "b@x.edu")
        errors = form.check()
        return (
            {"team_name", "track", "captain", "agree", "member-1-name", "member-1-email", "member-2-name", "member-2-email"}
            <= set(errors)
            and errors["track"] == "Choose a track"
            and errors["member-1-email"] == ""
        )

    def t_captain():
        form = team("a@x.edu", "b@x.edu", "c@x.edu")
        form.captain = 3
        before = form.check()["captain"]
        form.remove_member(3)
        return before == "" and form.captain is None and form.check()["captain"] == "Choose a captain"

    def t_add():
        form = team("a@x.edu", "b@x.edu")
        form.add_member()
        form.add_member()
        form.add_member()  # a 5th: refused
        return [m["id"] for m in form.members] == [1, 2, 3, 4] and form.next_id == 5

    def t_remove():
        form = team("a@x.edu", "b@x.edu", "c@x.edu")
        form.remove_member(1)
        form.remove_member(2)  # would leave 1: refused
        form.add_member()
        return [m["id"] for m in form.members] == [2, 3, 4]

    attempt("A3 check(): every key present, values right", t_check)
    attempt("A3/A4 removing the captain clears the captain", t_captain)
    attempt("A4 add_member(): new ids, at most 4", t_add)
    attempt("A4 remove_member(): at least 2, ids never reused", t_remove)

    print(f"\n{sum(results)}/{len(results)} checks passed")


# ===========================================================================
# PART B - the form
# ===========================================================================
FormContext = ft.create_context(None)


# ---- B1 -------------------------------------------------------------------
@ft.component
def TeamNameField():
    """A TextField for form.team_name: value, error (form.error_for),
    on_change stores the text, on_blur touches "team_name"."""
    # TODO B1
    return ft.Text("TODO B1: team name field", color=ft.Colors.RED)


# ---- B2 -------------------------------------------------------------------
@ft.component
def TrackPicker():
    """A Dropdown of TRACKS for form.track, with error_text. Picking a
    track also touches "track"."""
    # TODO B2
    return ft.Text("TODO B2: track dropdown", color=ft.Colors.RED)


# ---- B3 -------------------------------------------------------------------
@ft.component
def MemberRow(member: dict, number: int):
    """One member: "Member <number>" heading with a remove IconButton
    (disabled at MIN_MEMBERS), then Name and Email fields. Error keys are
    f"member-{id}-name" and f"member-{id}-email".
    The member dict itself is the prop: don't look it up by id in here.
    A row can re-run once after its member was removed, and the lookup
    would crash."""
    # TODO B3
    return ft.Text("TODO B3: one member row", color=ft.Colors.RED)


# ---- B4 -------------------------------------------------------------------
@ft.component
def MemberList():
    """A MemberRow for every member (key=member["id"]!), numbered 1, 2, 3...,
    then an "Add member" button, disabled at MAX_MEMBERS."""
    # TODO B4
    return ft.Text("TODO B4: the member rows and Add member", color=ft.Colors.RED)


# ---- B5 -------------------------------------------------------------------
@ft.component
def CaptainPicker():
    """A RadioGroup with one Radio per CURRENT member (value = str(id),
    label = their name, or "Member n" while the name is empty). Selecting
    one sets form.captain (an int!) and touches "captain". Show
    form.error_for("captain") as red text underneath."""
    # TODO B5
    return ft.Text("TODO B5: captain picker", color=ft.Colors.RED)


# ---- provided -------------------------------------------------------------
@ft.component
def AgreeBox():
    form = ft.use_context(FormContext)
    message = form.error_for("agree")

    def changed(e):
        form.agree = e.control.value

    return ft.Column(
        spacing=0,
        controls=[
            ft.Checkbox(label="We accept the code of conduct", value=form.agree, error=bool(message), on_change=changed),
            ft.Text(message or "", color=ft.Colors.RED_700, size=12, visible=bool(message)),
        ],
    )


@ft.component
def Confirmation(summary: dict, on_again):
    return ft.Column(
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Icon(ft.Icons.EMOJI_EVENTS, size=64, color=ft.Colors.AMBER),
            ft.Text(f"{summary['team']} is in!", size=24, weight=ft.FontWeight.BOLD),
            ft.Text(f"{summary['track']} track · captain {summary['captain']}"),
            *[ft.Text(f"{name}  <{address}>", size=13) for name, address in summary["members"]],
            ft.TextButton("Sign up another team", on_click=on_again),
        ],
    )


def section(title: str):
    return ft.Text(title, size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.DEEP_PURPLE)


@ft.component
def TeamScreen(on_submit):
    form = ft.use_context(FormContext)
    problems = len(form.errors) if form.submitted else 0
    return ft.Column(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        spacing=12,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Hackathon sign-up", size=24, weight=ft.FontWeight.BOLD),
            section("Team"),
            TeamNameField(),
            TrackPicker(),
            section("Members"),
            MemberList(),
            section("Captain"),
            CaptainPicker(),
            AgreeBox(),
            ft.Button("Sign up", icon=ft.Icons.ROCKET_LAUNCH, height=48, on_click=on_submit),
            ft.Text(
                f"{problems} thing(s) to fix" if problems else "",
                color=ft.Colors.RED_700,
                text_align=ft.TextAlign.CENTER,
            ),
        ],
    )


@ft.component
def App():
    form, set_form = ft.use_state(TeamForm)
    summary, set_summary = ft.use_state(None)

    def submit():
        if form.submit():
            captain = next((m["name"].strip() for m in form.members if m["id"] == form.captain), "?")
            set_summary(
                {
                    "team": form.team_name.strip(),
                    "track": form.track,
                    "captain": captain,
                    "members": [(m["name"].strip(), m["email"].strip().lower()) for m in form.members],
                }
            )

    def again():
        set_form(TeamForm())
        set_summary(None)

    if summary:
        return Confirmation(summary, on_again=again)
    return FormContext(form, lambda: TeamScreen(on_submit=submit))


def main(page: ft.Page):
    page.title = "Hackathon sign-up"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test()
    else:
        ft.run(main)
