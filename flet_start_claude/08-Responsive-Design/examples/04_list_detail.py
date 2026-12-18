"""
Example 04 - List and Detail
============================
The most common adaptive layout: a list of things, and the details of
the one you picked.

    compact             medium and wider
    ┌──────────┐        ┌──────────┬─────────────────┐
    │ list     │  tap   │ list     │ detail of the   │
    │          │ ─────▶ │ (picked  │ picked course   │
    └──────────┘        │  is lit) │                 │
    ┌──────────┐        └──────────┴─────────────────┘
    │ ← detail │
    └──────────┘

On a phone there's room for one at a time, so tapping opens the detail
and a back arrow returns. With room for both, they sit side by side and
tapping just changes the right pane.

ALL the state lives in App, above the layout switch (Example 03's
lesson): `selected` (which course) and `plan` (courses you've added).
So the layout can change at any moment without losing anything:

  * pick a course on a wide window, then make it narrow: you're on that
    course's detail screen, with a back arrow;
  * add courses to your plan in either layout: the count in the app bar
    keeps up.

Notice the two layouts DERIVE from the same two values. There's no
"current screen" state to keep in sync: on a phone, `selected is None`
means "show the list".

(The Android back button and real routes come in Module 09.)

Run it:
    flet run examples/04_list_detail.py
"""

from dataclasses import dataclass

import flet as ft
from screen import Screen, watch_screen


@dataclass(frozen=True)
class Course:
    code: str
    title: str
    credits: int
    when: str
    about: str


COURSES = [
    Course("CMPS 1044", "Computer Science I", 4, "MWF 09:00", "Problem solving with Python: variables, loops, functions and lists."),
    Course("CMPS 1063", "Data Structures", 3, "TR 11:00", "Stacks, queues, linked lists, trees and hash tables, and when to use each."),
    Course("CMPS 2143", "Object-Oriented Programming", 3, "MWF 13:00", "Classes, inheritance and design patterns in a larger project."),
    Course("CMPS 3013", "Algorithms", 3, "TR 09:30", "Sorting, searching, graphs, and how to reason about running time."),
    Course("CMPS 4143", "Mobile App Development", 3, "MW 15:00", "Cross-platform apps with Python and Flet. You may have heard of it."),
    Course("MATH 1634", "Calculus I", 4, "MTWR 08:00", "Limits, derivatives and the beginnings of integration."),
    Course("MATH 2534", "Discrete Mathematics", 3, "TR 14:00", "Logic, sets, counting and graphs: the maths of computing."),
    Course("ENGL 1123", "Technical Writing", 3, "MWF 10:00", "Writing documentation, reports and READMEs people actually read."),
]
BY_CODE = {c.code: c for c in COURSES}


def info(icon: ft.IconData, text: str) -> ft.Control:
    """A small read-only fact. (Not a Chip: a Chip with no handler looks disabled.)"""
    return ft.Container(
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
        border_radius=8,
        padding=ft.Padding.symmetric(horizontal=10, vertical=6),
        content=ft.Row(
            spacing=6,
            tight=True,
            controls=[ft.Icon(icon, size=16, color=ft.Colors.ON_SURFACE_VARIANT), ft.Text(text, color=ft.Colors.ON_SURFACE)],
        ),
    )


@ft.component
def CourseList(selected: str | None, plan: tuple, on_pick, highlight: bool):
    return ft.ListView(
        expand=True,
        controls=[
            ft.ListTile(
                title=ft.Text(c.title),
                subtitle=ft.Text(f"{c.code} · {c.credits} credits"),
                trailing=ft.Icon(ft.Icons.CHECK_CIRCLE, color=ft.Colors.PRIMARY) if c.code in plan else ft.Icon(ft.Icons.CHEVRON_RIGHT),
                selected=highlight and c.code == selected,  # lit only when the detail is beside it
                selected_tile_color=ft.Colors.SECONDARY_CONTAINER,
                on_click=lambda e, code=c.code: on_pick(code),
            )
            for c in COURSES
        ],
    )


@ft.component
def CourseDetail(course: Course | None, in_plan: bool, on_toggle_plan):
    if course is None:
        return ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                tight=True,
                controls=[
                    ft.Icon(ft.Icons.TOUCH_APP, size=48, color=ft.Colors.OUTLINE),
                    ft.Text("Pick a course", color=ft.Colors.ON_SURFACE_VARIANT),
                ],
            ),
        )
    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=12,
        controls=[
            ft.Text(course.code, theme_style=ft.TextThemeStyle.LABEL_LARGE, color=ft.Colors.PRIMARY),
            ft.Text(course.title, theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            ft.Row(
                wrap=True,
                controls=[
                    info(ft.Icons.SCHOOL, f"{course.credits} credits"),
                    info(ft.Icons.SCHEDULE, course.when),
                ],
            ),
            ft.Text(course.about, theme_style=ft.TextThemeStyle.BODY_LARGE),
            ft.FilledButton(
                "Remove from plan" if in_plan else "Add to plan",
                icon=ft.Icons.REMOVE if in_plan else ft.Icons.ADD,
                on_click=lambda e: on_toggle_plan(course.code),
            ),
        ],
    )


@ft.component
def App(screen: Screen):
    selected, set_selected = ft.use_state(None)  # a course code, or None
    plan, set_plan = ft.use_state(())            # codes of courses in the plan

    def toggle_plan(code: str):
        set_plan(lambda p: tuple(c for c in p if c != code) if code in p else p + (code,))

    course = BY_CODE.get(selected)
    detail = CourseDetail(course, selected in plan, toggle_plan)
    credits = sum(BY_CODE[c].credits for c in plan)
    actions = [ft.Container(padding=ft.Padding.only(right=16), content=ft.Text(f"Plan: {len(plan)} · {credits} cr"))]

    if screen.compact:
        if course is None:
            title, leading, body = "Courses", None, CourseList(selected, plan, set_selected, highlight=False)
        else:
            title = course.code
            leading = ft.IconButton(ft.Icons.ARROW_BACK, tooltip="Back", on_click=lambda e: set_selected(None))
            body = ft.Container(expand=True, padding=16, content=detail)
    else:
        title, leading = "Courses", None
        body = ft.Row(
            expand=True,
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Container(width=320, content=CourseList(selected, plan, set_selected, highlight=True)),
                ft.VerticalDivider(width=1),
                ft.Container(expand=True, padding=24, content=detail),
            ],
        )

    return ft.View(
        route="/",
        padding=0,
        appbar=ft.AppBar(title=ft.Text(title), leading=leading, center_title=False, actions=actions),
        controls=[body],
    )


def main(page: ft.Page):
    page.title = "List and detail"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App, watch_screen(page))


if __name__ == "__main__":
    ft.run(main)
