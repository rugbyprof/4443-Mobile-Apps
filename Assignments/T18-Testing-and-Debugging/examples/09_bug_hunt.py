"""
09_bug_hunt.py - Bill Splitter (with four planted bugs)
=======================================================
Type the bill, pick a tip, set how many people: it shows what each
person pays. It looks fine. It isn't. Four bugs are hiding here, each
found a different way (README 1.11):

    BUG 1  a crash             read the traceback, bottom up
    BUG 2  a wrong amount      a parametrize table of amounts
    BUG 3  a missing cent      a test of a rule ("the shares add up to the total")
    BUG 4  a stale screen      a screen test, then breakpoint() or a log line

    flet run examples/09_bug_hunt.py
    python -m pytest examples/tests/test_09_bug_hunt.py -v      (from the module folder)

tests/test_09_bug_hunt.py already describes the RIGHT behaviour. Those
tests are marked xfail(strict=True): "expected to fail, because of a
bug we know about". When you fix a bug, its test passes, strict turns
that into a failure ("XPASS(strict)"), and you delete the mark. When
every mark is gone, you're done.

Hints, if you want them:
    BUG 1  Tap "-" until something happens.
    BUG 2  Try a $4.35 coffee. What is 4.35 * 100 in Python?
    BUG 3  Split $100.00 three ways and add up the shares.
    BUG 4  Type $100, then tap 20%. Is the total with tip $120.00?
"""

import flet as ft

TIPS = (0, 10, 15, 20)


# --- The arithmetic (no Flet: easy to test) -----------------------------------------

def money(cents: int) -> str:
    return f"${cents // 100:,}.{cents % 100:02d}"


def parse_amount(text: str) -> int:
    """'$12.50' -> 1250 cents. ValueError with a message for the screen if it isn't money."""
    text = text.strip().lstrip("$")
    if not text:
        raise ValueError("Enter the bill total")
    try:
        value = float(text)
    except ValueError:
        raise ValueError("Use a number like 42.50") from None
    if value < 0:
        raise ValueError("The bill can't be negative")
    return int(value * 100)


def with_tip(cents: int, tip_percent: int) -> int:
    """The total plus the tip, rounded to the nearest cent (whole-number maths, no floats)."""
    return (cents * (100 + tip_percent) + 50) // 100


def split(total_cents: int, people: int) -> list[int]:
    """What each person pays. The shares must add up to total_cents exactly."""
    share = total_cents // people
    return [share] * people


# --- The screen ----------------------------------------------------------------------

@ft.component
def BillSplitter():
    total_text, set_total_text = ft.use_state("")
    tip, set_tip = ft.use_state(15)
    people, set_people = ft.use_state(2)
    result, set_result = ft.use_state(None)        # (total with tip, shares) or an error message

    def recalc(total_text=total_text, tip=tip, people=people):
        try:
            total = with_tip(parse_amount(total_text), tip)
        except ValueError as e:
            set_result(str(e) if total_text.strip() else None)
            return
        set_result((total, split(total, people)))

    def on_total(e):
        set_total_text(e.control.value)
        recalc(total_text=e.control.value)

    def on_tip(e):
        set_tip(int(e.control.selected[0]))
        recalc()

    def change_people(by):
        set_people(people + by)
        recalc(people=people + by)

    if isinstance(result, str):
        answer = [ft.Text(result, color=ft.Colors.ERROR)]
    elif result:
        total, shares = result
        answer = [ft.Text(f"Total with tip {money(total)}", size=18, weight=ft.FontWeight.BOLD)]
        answer += [ft.Row([ft.Text(f"Person {n}"), ft.Text(money(s))], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                   for n, s in enumerate(shares, start=1)]
    else:
        answer = [ft.Text("Type the bill to see the split", color=ft.Colors.ON_SURFACE_VARIANT)]

    return ft.SafeArea(
        content=ft.Column(
            spacing=16,
            controls=[
                ft.Text("Bill splitter", size=24, weight=ft.FontWeight.BOLD),
                ft.TextField(label="Bill total", prefix="$", keyboard_type=ft.KeyboardType.NUMBER,
                             value=total_text, on_change=on_total),
                ft.Text("Tip"),
                ft.SegmentedButton(
                    selected=[str(tip)],
                    on_change=on_tip,
                    segments=[ft.Segment(value=str(t), label=ft.Text(f"{t}%")) for t in TIPS],
                ),
                ft.Row([
                    ft.Text("People"),
                    ft.IconButton(ft.Icons.REMOVE, tooltip="One fewer", on_click=lambda e: change_people(-1)),
                    ft.Text(str(people), size=18),
                    ft.IconButton(ft.Icons.ADD, tooltip="One more", on_click=lambda e: change_people(+1)),
                ]),
                ft.Divider(),
                *answer,
            ],
        ),
    )


def main(page: ft.Page):
    page.title = "Bill splitter"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 20
    if not page.web:
        page.window.width = 393
        page.window.height = 700
    page.render(BillSplitter)


if __name__ == "__main__":
    ft.run(main)
