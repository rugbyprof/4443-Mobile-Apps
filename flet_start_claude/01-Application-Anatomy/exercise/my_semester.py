"""
Exercise 01 - My Semester
=========================
Build a basic application that shows your current semester. Follow the
layout from examples/07_basic_application.py. Full instructions and what to
submit are in the "Exercise" section of README.md.

Run it:
    flet run exercise/my_semester.py
"""

import dataclasses

import flet as ft

# ---- Constants and data -----------------------------------------------------
STUDENT_NAME = "Your Name"  # TODO 1: your name
SEMESTER = "Spring 2027"  # TODO 1: the current semester

# TODO 2: at least THREE courses. Keep the same keys for every course.
COURSES = [
    {"code": "CMPS 0000", "title": "Example Course", "credits": 3, "instructor": "Dr. Example"},
]

MOTIVATION = [
    "You've got this.",
    "One assignment at a time.",
    "Coffee is a valid data structure.",
    # TODO 6: add a few of your own
]


# ---- Building blocks ----------------------------------------------------------
def header() -> ft.Container:
    # TODO 3: return a Container showing STUDENT_NAME and SEMESTER.
    #         Give it padding, a bgcolor and rounded corners.
    return ft.Container(content=ft.Text("TODO: header"))


def course_card(course: dict) -> ft.Card:
    # TODO 4: return a Card for ONE course showing its code, title,
    #         credits and instructor. Use at least one Row and one Column.
    return ft.Card(content=ft.Text(course["title"]))


# ---- main ---------------------------------------------------------------------
def main(page: ft.Page):
    page.title = "My Semester"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO

    # TODO 5: compute the total credit hours FROM COURSES (don't hard-code it)
    #         and show it in a Text.

    # TODO 6: a Text that shows MOTIVATION[0], and a FloatingActionButton that
    #         changes that SAME Text to the next message each time it's pressed
    #         (wrap around at the end).

    # TODO 7: a TextField + "Add note" Button. Each press ADDS a new Text with
    #         the note to a notes Column, then clears the TextField.

    # TODO 8: an AppBar with a title and at least one IconButton action.

    page.add(
        header(),
        *[course_card(c) for c in COURSES],
    )

    # TODO 9: run the app, copy the tree printed in the terminal into
    #         tree.txt, and submit it with your code.
    print(page_tree(page))


# ---- Provided helper (same as examples/04_control_tree.py) - no changes needed
def page_tree(page: ft.Page) -> str:
    def describe(c):
        if isinstance(c, ft.Text) and c.value:
            return f'{type(c).__name__} "{c.value}"'
        return type(c).__name__

    def walk(c, label, depth):
        lines = ["    " * depth + f"{label}: {describe(c)}"]
        for f in dataclasses.fields(c):
            v = getattr(c, f.name, None) if not f.name.startswith("_") else None
            if isinstance(v, ft.Control):
                lines += walk(v, f.name, depth + 1)
            elif isinstance(v, list):
                for i, x in enumerate(v):
                    if isinstance(x, ft.Control):
                        lines += walk(x, f"{f.name}[{i}]", depth + 1)
        return lines

    lines = ["Page"]
    for slot in ("appbar", "floating_action_button", "bottom_appbar"):
        if getattr(page, slot) is not None:
            lines += walk(getattr(page, slot), slot, 1)
    for i, c in enumerate(page.controls):
        lines += walk(c, f"controls[{i}]", 1)
    return "\n".join(lines)


if __name__ == "__main__":
    ft.run(main)
