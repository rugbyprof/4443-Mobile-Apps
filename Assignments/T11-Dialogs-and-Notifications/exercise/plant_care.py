"""
Exercise 11 - Plant Care
========================
Plants that need watering every few days, and an app that nags you
about them, politely.

    Each row     the plant and when to water it next; ⋮ for Water now /
                 Edit / Delete
    Banner       "Fern and Basil need water", with Water all / Later
    SnackBar     after watering: "Watered Fern" with Undo
    Dialog       the add / edit form, and "Delete Fern?"

    The strip under the app bar shows the app's date. "Next day" moves it
    forward, so you can watch plants get thirsty without waiting a week.

    PART A - the rules (plain Python, no screen)
        Finish A1-A7. Then check them:
            python exercise/plant_care.py --test
        All 10 checks must PASS before you start Part B.

    PART B - the app
        Finish B1-B5, then run it:
            flet run exercise/plant_care.py

Read the whole file first. The plants, join_names(), the self-test, App
and main are provided. App keeps all the state, and decides WHEN each
dialog shows (use_dialog); your B functions decide what they look like
and what their buttons do.
"""

import asyncio
import sys
from dataclasses import dataclass, replace
from datetime import date, timedelta

import flet as ft

DANGER = ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR)


@dataclass(frozen=True)
class Plant:
    id: int
    name: str
    every: int            # water every this many days
    last_watered: date


def sample_plants(today: date) -> tuple:
    ago = lambda days: today - timedelta(days=days)
    return (
        Plant(1, "Fern", 3, ago(4)),
        Plant(2, "Basil", 2, ago(2)),
        Plant(3, "Cactus", 14, ago(3)),
        Plant(4, "Mint", 2, ago(1)),
        Plant(5, "Peace lily", 7, ago(7)),
        Plant(6, "Aloe", 10, ago(6)),
    )


def join_names(names) -> str:
    """["Fern"] -> "Fern";  ["Fern", "Basil", "Mint"] -> "Fern, Basil and Mint"."""
    names = list(names)
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


# ===========================================================================
# PART A - the rules
# ===========================================================================


# ---- A1 -------------------------------------------------------------------
def next_watering(plant: Plant) -> date:
    """The day the plant should next be watered: last_watered plus
    `every` days. Hint: date + timedelta(days=...)."""
    # TODO A1
    return plant.last_watered


# ---- A2 -------------------------------------------------------------------
def days_left(plant: Plant, today: date) -> int:
    """Whole days from today until next_watering: 0 means today,
    negative means late (-2 = two days late).
    Hint: subtracting two dates gives a timedelta; use its .days."""
    # TODO A2
    return 0


# ---- A3 -------------------------------------------------------------------
def describe(days: int) -> str:
    """What a row says, from days_left():
         3 -> "Water in 3 days"      1 -> "Water tomorrow"
         0 -> "Water today"         -1 -> "1 day late"     -4 -> "4 days late" """
    # TODO A3
    return "?"


# ---- A4 -------------------------------------------------------------------
def thirsty(plants, today: date) -> list:
    """The plants due today or late (days_left <= 0), as a NEW list: the
    latest first, ties in name order.
    Hint: sorted(..., key=lambda p: (days_left(p, today), p.name))"""
    # TODO A4
    return []


# ---- A5 -------------------------------------------------------------------
def banner_text(names) -> str:
    """The banner's message, for the thirsty plants' names (in order):
        []                          ""
        ["Fern"]                    "Fern needs water"
        ["Fern", "Basil"]           "Fern and Basil need water"
        three names                 "Fern, Basil and Mint need water"
        more than three             "Fern, Basil and 2 more need water"
    Use join_names(). Note "needs" for one, "need" for more."""
    # TODO A5
    return ""


# ---- A6 -------------------------------------------------------------------
def water(plants, ids, today: date) -> tuple:
    """A NEW tuple: each plant whose id is in `ids` gets last_watered =
    today (dataclasses.replace); the others are the SAME objects, in the
    same order. The input is left alone (Plants are frozen anyway)."""
    # TODO A6
    return tuple(plants)


# ---- A7 -------------------------------------------------------------------
def check_plant(name: str, every_text: str, taken) -> dict:
    """Check the add/edit form. Returns {field: message} for each problem,
    or {} if all is well. `taken` is the names of the OTHER plants.
        "name":  ""/blank             "Give it a name"
                 over 30 characters   "30 characters at most"
                 already taken        "You already have a Fern"  (ignore case
                                       and spaces around: " fern " is taken)
        "every": not a whole number   "A whole number of days"
                 outside 1-60         "Between 1 and 60 days"
    Hint: "12".isdigit() is True; " 12 ".strip() first."""
    # TODO A7
    return {}


# ===========================================================================
# Self-test for Part A (provided):  python exercise/plant_care.py --test
# ===========================================================================
def _test():
    results = []
    today = date(2026, 3, 10)
    plants = sample_plants(today)
    fern, basil, cactus, mint, lily, aloe = plants

    def attempt(name, fn):
        try:
            ok = bool(fn())
        except Exception as error:
            name, ok = f"{name}  ({type(error).__name__}: {error})", False
        results.append(ok)
        print(("PASS  " if ok else "FAIL  ") + name)

    attempt("A1 next_watering()", lambda: next_watering(fern) == date(2026, 3, 9) and next_watering(cactus) == date(2026, 3, 21))
    attempt("A2 days_left(): future, today, late", lambda: days_left(cactus, today) == 11 and days_left(basil, today) == 0 and days_left(fern, today) == -1)
    attempt("A3 describe(): ahead", lambda: describe(0) == "Water today" and describe(1) == "Water tomorrow" and describe(5) == "Water in 5 days")
    attempt("A3 describe(): late", lambda: describe(-1) == "1 day late" and describe(-4) == "4 days late")
    attempt("A4 thirsty(): due today or late only", lambda: {p.name for p in thirsty(plants, today)} == {"Fern", "Basil", "Peace lily"})
    attempt(
        "A4 thirsty(): latest first, then by name; a new list",
        lambda: [p.name for p in thirsty(plants, today)] == ["Fern", "Basil", "Peace lily"]
        and [p.name for p in thirsty(plants, today + timedelta(days=1))] == ["Fern", "Basil", "Peace lily", "Mint"]
        and isinstance(thirsty(plants, today), list) and thirsty((), today) == [],
    )
    attempt("A5 banner_text(): none, one, two", lambda: banner_text([]) == "" and banner_text(["Fern"]) == "Fern needs water" and banner_text(["Fern", "Basil"]) == "Fern and Basil need water")
    attempt(
        "A5 banner_text(): three, and more than three",
        lambda: banner_text(["Fern", "Basil", "Mint"]) == "Fern, Basil and Mint need water"
        and banner_text(["Fern", "Basil", "Mint", "Aloe", "Cactus"]) == "Fern, Basil and 3 more need water",
    )
    attempt(
        "A6 water(): only those ids; others untouched; a tuple",
        lambda: (w := water(plants, {1, 5}, today))[0].last_watered == today and w[4].last_watered == today
        and w[1] is basil and isinstance(w, tuple) and len(w) == 6 and fern.last_watered == date(2026, 3, 6),
    )
    attempt(
        "A7 check_plant(): every rule",
        lambda: check_plant("Rose", "5", ["Fern"]) == {}
        and check_plant("  ", "5", []) == {"name": "Give it a name"}
        and check_plant("x" * 31, "5", [])["name"] == "30 characters at most"
        and check_plant(" fern ", "5", ["Fern"]) == {"name": "You already have a fern"}
        and check_plant("Rose", "two", [])["every"] == "A whole number of days"
        and check_plant("Rose", "0", [])["every"] == "Between 1 and 60 days"
        and check_plant("Rose", " 60 ", []) == {},
    )
    print(f"\n{sum(results)}/{len(results)} checks passed")


# ===========================================================================
# PART B - the app
# ===========================================================================


# ---- B1 -------------------------------------------------------------------
@ft.component
def PlantRow(plant: Plant, today: date, on_water, on_edit, on_delete):
    """One plant, as a ListTile:
        leading   ft.Icon(ft.Icons.WATER_DROP) in ERROR when days_left < 0,
                  PRIMARY when it's 0 (today); otherwise ft.Icons.LOCAL_FLORIST
                  in OUTLINE
        title     the name
        subtitle  describe(days_left(...)), in ERROR when late, plus
                  "  ·  every N days"
        on_click  on_edit(plant)
        trailing  a PopupMenuButton (icon MORE_VERT) with three items and a
                  divider: "Water now" (WATER_DROP) -> on_water(plant),
                  "Edit" (EDIT_OUTLINED) -> on_edit(plant), divider,
                  "Delete" (DELETE_OUTLINE) -> on_delete(plant)
    Careful: a handler with a defaulted parameter gets the event in it
    (Module 05). Write lambda e: on_water(plant)."""
    # TODO B1
    return ft.ListTile(title=ft.Text(plant.name), subtitle=ft.Text("TODO B1", color=ft.Colors.ERROR))


# ---- B2 -------------------------------------------------------------------
def plant_form(is_new: bool, name: str, every: str, errors: dict, can_save: bool, on_name, on_every, on_save, on_cancel) -> ft.AlertDialog:
    """The add/edit dialog. App shows it with use_dialog while editing,
    and passes the drafts, the errors to SHOW (App hides the error for a
    field that is still empty), whether it can be saved, and the handlers.
        modal=True (a half-typed form shouldn't vanish on a stray tap)
        title     "New plant" or "Edit plant"
        content   a Column(tight=True) with two TextFields:
                    label "Name", value=name, error=errors.get("name"),
                      autofocus=True, on_change -> on_name(e.control.value)
                    label "Water every", suffix="days", value=every,
                      error=errors.get("every"),
                      keyboard_type=ft.KeyboardType.NUMBER,
                      on_change -> on_every(e.control.value)
                  Both: on_submit -> on_save(), but only if can_save.
        actions   TextButton "Cancel" -> on_cancel(); FilledButton "Add" or
                  "Save" -> on_save(), disabled unless can_save
    It's a plain function, not a component: use_dialog needs the dialog."""
    # TODO B2
    return ft.AlertDialog(title=ft.Text("TODO B2: the form", color=ft.Colors.ERROR), actions=[ft.TextButton("Close", on_click=lambda e: on_cancel())])


# ---- B3 -------------------------------------------------------------------
async def confirm(page: ft.Page, question: str, yes: str = "OK") -> bool:
    """Ask a yes/no question and WAIT for the answer (Example 03):
        future = asyncio.get_running_loop().create_future()
        page.show_dialog(ft.AlertDialog(modal=True, title=ft.Text(question),
            actions=[Cancel -> answer False, FilledButton(yes, style=DANGER) -> True]))
        return await future
    Each button sets the future's result (only if not future.done()) and
    calls page.pop_dialog(). Give the dialog on_dismiss too, setting
    False if not done yet, in case it closes some other way."""
    # TODO B3
    return True  # until you write it, Delete doesn't ask


# ---- B4 -------------------------------------------------------------------
def thirsty_banner(names, on_water_all, on_later) -> ft.Banner:
    """The banner App shows while some plants are thirsty:
        leading   ft.Icon(ft.Icons.WATER_DROP, color=ft.Colors.PRIMARY)
        content   ft.Text(banner_text(names))
        actions   TextButton "Later" -> on_later(),
                  TextButton "Water all" -> on_water_all()
    No on_dismiss: it closes when App stops asking for it."""
    # TODO B4
    return ft.Banner(content=ft.Text("TODO B4: the banner", color=ft.Colors.ERROR), actions=[ft.TextButton("Later", on_click=lambda e: on_later())])


# ---- B5 -------------------------------------------------------------------
def water_with_undo(page: ft.Page, plants, ids, today: date, set_plants):
    """Water the plants with these ids (A6), then show a SnackBar:
        one plant      "Watered Fern"
        more           "Watered 3 plants"
    with action="Undo". Undo puts back each watered plant's OLD version,
    and leaves every other change alone:
        before = {p.id: p for p in plants if p.id in ids}
        set_plants(lambda current: tuple(before.get(p.id, p) for p in current))
    (Why not set_plants(plants)? Anything changed since, such as a plant
    added after the SnackBar showed, would vanish too.)"""
    # TODO B5
    return


# ===========================================================================
# Provided: the app
# ===========================================================================


@ft.component
def App():
    page = ft.context.page
    started = ft.use_ref(date.today).current
    skipped, set_skipped = ft.use_state(0)          # "Next day" presses
    today = started + timedelta(days=skipped)

    plants, set_plants = ft.use_state(lambda: sample_plants(started))
    later_on, set_later_on = ft.use_state(None)     # the day "Later" was pressed
    editing, set_editing = ft.use_state(None)       # None, "new" or a Plant
    draft_name, set_draft_name = ft.use_state("")
    draft_every, set_draft_every = ft.use_state("")

    def snack(text):
        page.show_dialog(ft.SnackBar(ft.Text(text)))

    # ---- the form ------------------------------------------------------------
    def open_form(plant):
        set_draft_name("" if plant == "new" else plant.name)
        set_draft_every("7" if plant == "new" else str(plant.every))
        set_editing(plant)

    taken = [p.name for p in plants if editing == "new" or (editing and p.id != editing.id)]
    errors = check_plant(draft_name, draft_every, taken)
    # Don't scold an empty field: Save stays disabled, but no red text yet.
    shown_errors = {k: v for k, v in errors.items() if (draft_name if k == "name" else draft_every).strip()}

    def save():
        if errors:
            return
        name, every = draft_name.strip(), int(draft_every)
        if editing == "new":
            new = Plant(max((p.id for p in plants), default=0) + 1, name, every, today)
            set_plants(lambda current: current + (new,))
            snack(f"Added {name}")
        else:
            changed = replace(editing, name=name, every=every)
            set_plants(lambda current: tuple(changed if p.id == changed.id else p for p in current))
        set_editing(None)

    ft.use_dialog(
        plant_form(
            editing == "new",
            draft_name,
            draft_every,
            shown_errors,
            not errors,
            on_name=set_draft_name,
            on_every=set_draft_every,
            on_save=save,
            on_cancel=lambda: set_editing(None),
        )
        if editing
        else None
    )

    # ---- the banner -------------------------------------------------------------
    dry = thirsty(plants, today)
    dry_ids = {p.id for p in dry}
    ft.use_dialog(
        thirsty_banner(
            [p.name for p in dry],
            on_water_all=lambda: water_with_undo(page, plants, dry_ids, today, set_plants),
            on_later=lambda: set_later_on(today),
        )
        if dry and later_on != today
        else None
    )

    # ---- rows --------------------------------------------------------------------
    async def delete(plant):
        if await confirm(page, f"Delete {plant.name}?", "Delete"):
            set_plants(lambda current: tuple(p for p in current if p.id != plant.id))
            snack(f"Deleted {plant.name}")

    ordered = sorted(plants, key=lambda p: (days_left(p, today), p.name.casefold()))
    rows = [
        PlantRow(
            p,
            today,
            on_water=lambda plant: water_with_undo(page, plants, {plant.id}, today, set_plants),
            on_edit=open_form,
            on_delete=delete,
            key=p.id,
        )
        for p in ordered
    ]
    if rows:
        body = ft.ListView(expand=True, controls=rows)
    else:
        body = ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            content=ft.Text("No plants yet. Tap + to add one.", color=ft.Colors.ON_SURFACE_VARIANT),
        )

    return ft.View(
        route="/",
        padding=0,
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        appbar=ft.AppBar(title=ft.Text("Plant care"), center_title=False),
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD, tooltip="New plant", on_click=lambda: open_form("new")),
        controls=[
            ft.Container(
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                padding=ft.Padding.only(left=16, right=8),
                content=ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.TODAY, size=18, color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text(
                            f"{today:%a %d %b}" + (f"  (demo, +{skipped} d)" if skipped else ""),
                            expand=True,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                        ft.TextButton("Next day", icon=ft.Icons.FAST_FORWARD, on_click=lambda: set_skipped(skipped + 1)),
                    ]
                ),
            ),
            body,
        ],
    )


def main(page: ft.Page):
    page.title = "Plant care"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.GREEN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test()
    else:
        ft.run(main)
