"""
Example 04 - The Control Tree
=============================
A screen is a TREE of controls. Controls hold other controls in one of two
ways:

    content=  ONE child      (Container, Card, BottomAppBar ...)
    controls= a LIST         (Column, Row, and the page body itself)

This example builds a small profile screen, then prints its tree to the
terminal AND shows it on screen, so you can compare code -> tree -> pixels.

Run it:
    flet run examples/04_control_tree.py
"""

import dataclasses

import flet as ft


# ---------------------------------------------------------------------------
# Tree printer. You do not need to understand every line yet: it walks the
# properties of each control and follows any that hold other controls.
# ---------------------------------------------------------------------------
def describe(control: ft.Control) -> str:
    name = type(control).__name__
    if isinstance(control, ft.Text) and control.value:
        return f'{name} "{control.value}"'
    if isinstance(control, ft.Icon):
        return f"{name} {getattr(control.icon, 'name', control.icon)}"  # e.g. SCHOOL
    return name


def child_controls(control: ft.Control):
    """Yield (label, child) for every control held by `control`."""
    for field in dataclasses.fields(control):
        if field.name.startswith("_"):
            continue
        value = getattr(control, field.name, None)
        if isinstance(value, ft.Control):
            yield field.name, value
        elif isinstance(value, list):
            for i, item in enumerate(value):
                if isinstance(item, ft.Control):
                    yield f"{field.name}[{i}]", item


def tree_lines(control: ft.Control, label: str = "", depth: int = 0) -> list[str]:
    prefix = "    " * depth + (f"{label}: " if label else "")
    lines = [prefix + describe(control)]
    for child_label, child in child_controls(control):
        lines += tree_lines(child, child_label, depth + 1)
    return lines


def page_tree(page: ft.Page) -> str:
    lines = ["Page"]
    for slot in ("appbar", "floating_action_button", "bottom_appbar"):
        control = getattr(page, slot)
        if control is not None:
            lines += tree_lines(control, slot, 1)
    for i, control in enumerate(page.controls):
        lines += tree_lines(control, f"controls[{i}]", 1)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# The screen. Read the indentation of the code: it mirrors the tree.
# ---------------------------------------------------------------------------
def main(page: ft.Page):
    page.title = "Control Tree"
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

    page.appbar = ft.AppBar(title=ft.Text("Directory"))

    profile = ft.Card(  # Card holds ONE child ...
        content=ft.Container(  # ... a Container (adds padding) ...
            padding=16,
            content=ft.Column(  # ... which holds ONE child: a Column ...
                controls=[  # ... which holds a LIST.
                    ft.Text("Ada Lovelace", size=24, weight=ft.FontWeight.BOLD),
                    ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.SCHOOL),
                            ft.Text("Computer Science"),
                        ]
                    ),
                    ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.EMAIL),
                            ft.Text("ada@example.edu"),
                        ]
                    ),
                ]
            ),
        )
    )
    page.add(profile)

    # Build the tree text AFTER the screen is assembled, then show it.
    tree_text = page_tree(page)
    print(tree_text)

    page.add(
        ft.Text("The tree of this screen:", weight=ft.FontWeight.BOLD),
        ft.Container(
            bgcolor=ft.Colors.BLACK,
            padding=12,
            border_radius=8,
            content=ft.Text(
                tree_text,
                font_family="monospace",
                color=ft.Colors.GREEN_ACCENT,
                size=12,
                selectable=True,
            ),
        ),
    )


if __name__ == "__main__":
    ft.run(main)
