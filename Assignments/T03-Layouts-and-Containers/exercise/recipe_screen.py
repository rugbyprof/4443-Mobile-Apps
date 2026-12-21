"""
Exercise 03 - Recipe Screen
===========================
Rebuild the screen in target_phone.png and target_full.png (in this folder)
using the layout tools from Module 03.

The file runs as it is. Each building block starts as a grey Placeholder
(a box with an X) or plain text. Replace them one TODO at a time and
re-run (or keep `flet run` open; it hot-reloads when you save).

Run it:
    flet run exercise/recipe_screen.py

Debugging tip: set XRAY = True below to outline every Row, Column,
Container and Stack (see Example 07).

Name(s): ______________________
"""

import flet as ft

# ---- Constants and data (provided - do not change) --------------------------
XRAY = False  # True = outline every layout box while you debug

ACCENT = ft.Colors.DEEP_ORANGE
HERO_HEIGHT = 240

RECIPE = {
    "title": "Fluffy Pancakes",
    "subtitle": "Breakfast · by Campus Kitchen",
    "image": "pancakes.png",  # in exercise/assets/
    "info": [
        {"icon": ft.Icons.TIMER, "value": "25 min", "label": "Time"},
        {"icon": ft.Icons.PEOPLE, "value": "4", "label": "Servings"},
        {"icon": ft.Icons.LOCAL_FIRE_DEPARTMENT, "value": "320", "label": "Calories"},
    ],
    "tags": ["Vegetarian", "Breakfast", "Kid-friendly", "Under 30 min", "Freezer-friendly"],
    "ingredients": [
        ("Plain flour", "1½ cups"),
        ("Milk", "1¼ cups"),
        ("Egg", "1"),
        ("Butter, melted", "3 tbsp"),
        ("Sugar", "1 tbsp"),
        ("Baking powder", "3½ tsp"),
        ("Salt", "¼ tsp"),
    ],
    "steps": [
        "Whisk the flour, sugar, baking powder and salt in a large bowl.",
        "Make a well in the centre. Pour in the milk, egg and melted butter, and mix until just smooth. A few lumps are fine.",
        "Heat a lightly oiled pan over medium heat.",
        "Pour about ¼ cup of batter per pancake. Cook until bubbles form on top, then flip and cook until golden.",
        "Serve warm with syrup, butter and berries.",
    ],
}


# ---- Provided helper ----------------------------------------------------------
def round_icon_button(icon: ft.IconData, **position) -> ft.Container:
    """An icon on a dark see-through circle. Pass left=/top=/right=/bottom= to
    position it inside a Stack, e.g. round_icon_button(ft.Icons.ARROW_BACK, left=8, top=8)."""
    return ft.Container(
        bgcolor=ft.Colors.BLACK_38,
        shape=ft.BoxShape.CIRCLE,
        content=ft.IconButton(icon, icon_color=ft.Colors.WHITE),
        **position,
    )


# ---- Building blocks: your work ---------------------------------------------
def hero(recipe: dict) -> ft.Control:
    """TODO 1: The photo at the top, HERO_HEIGHT tall, as a Stack of:
      - the image (recipe["image"]) filling all four edges, fit=COVER
      - a dark gradient over the bottom part (TRANSPARENT -> BLACK_87),
        so white text is readable
      - the title (white, bold, about size 28) and subtitle (WHITE_70)
        pinned to the bottom-left corner, 16 px in
      - a back button top-left and a favourite button top-right
        (use round_icon_button)
    """
    return ft.Placeholder(fallback_height=HERO_HEIGHT, color=ACCENT)


def info_box(item: dict) -> ft.Control:
    """TODO 2: One of the three boxes under the photo: icon, value (bold),
    label (small, grey), centred in a rounded Container with a light
    background (ORANGE_50 in the target).
    The three boxes must share the row's width EQUALLY on any phone."""
    return ft.Placeholder(fallback_height=80, expand=True, color=ACCENT)


def tag(text: str) -> ft.Control:
    """TODO 3: A small rounded label with an outline (see "Vegetarian", ...)."""
    return ft.Text(text)


def section_header(title: str, note: str) -> ft.Control:
    """TODO 4: A bold title on the LEFT and a grey note on the RIGHT edge,
    e.g. "Ingredients" ........ "7 items". Do it without any fixed widths."""
    return ft.Text(f"{title} ({note})")


def ingredients_card(ingredients: list[tuple[str, str]]) -> ft.Control:
    """TODO 5: An outlined Card listing every ingredient. Each line has the
    name on the left and the amount (bold) on the right, with a Divider
    BETWEEN lines (not above the first or below the last)."""
    return ft.Placeholder(fallback_height=200, color=ACCENT)


def step(number: int, text: str) -> ft.Control:
    """TODO 6: A numbered circle followed by the step text.
    Long steps must WRAP onto several lines, not run off the screen,
    and the circle stays at the TOP when the text is several lines long."""
    return ft.Text(f"{number}. {text}")


def bottom_bar() -> ft.Control:
    """TODO 7: "Add to list" (outlined) and "Start cooking" (filled) buttons,
    sharing the width equally, on a SURFACE_CONTAINER_HIGHEST background."""
    return ft.Placeholder(fallback_height=56, color=ACCENT)


# ---- Debugging tool (copied from Example 07) -----------------------------------
XRAY_COLORS = {ft.Row: ft.Colors.RED, ft.Column: ft.Colors.BLUE, ft.Container: ft.Colors.GREEN, ft.Stack: ft.Colors.PURPLE}


def xray(control: ft.Control) -> ft.Control:
    if isinstance(control, (ft.Row, ft.Column, ft.Stack)):
        control.controls = [xray(child) for child in control.controls]
    elif isinstance(getattr(control, "content", None), ft.Control):
        control.content = xray(control.content)
    color = XRAY_COLORS.get(type(control))
    if color is None:
        return control
    if isinstance(control, ft.Container):
        control.border = ft.Border.all(2, color)
        return control
    wrapper = ft.Container(
        content=control, border=ft.Border.all(2, color), expand=control.expand,
        left=control.left, top=control.top, right=control.right, bottom=control.bottom,
    )
    control.left = control.top = control.right = control.bottom = None  # the wrapper is positioned now
    return wrapper


# ---- main -------------------------------------------------------------------
def main(page: ft.Page):
    page.title = "Recipe"
    page.padding = 0
    page.spacing = 0
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852

    recipe = RECIPE

    details = ft.Container(
        padding=16,
        content=ft.Column(
            spacing=16,
            controls=[
                ft.Row([info_box(item) for item in recipe["info"]]),
                ft.Row(wrap=True, spacing=8, run_spacing=8, controls=[tag(t) for t in recipe["tags"]]),
                section_header("Ingredients", f'{len(recipe["ingredients"])} items'),
                ingredients_card(recipe["ingredients"]),
                section_header("Steps", f'{len(recipe["steps"])} steps'),
                *[step(i, text) for i, text in enumerate(recipe["steps"], start=1)],
            ],
        ),
    )

    # TODO 8: Right now the WHOLE page scrolls, so the bottom bar scrolls
    # away with everything else. Rearrange this so that:
    #   - the bottom bar stays fixed at the bottom of the screen,
    #   - only the hero + details scroll, filling all the height above the bar,
    #   - everything sits inside a SafeArea (away from the notch).
    # Hint: Example 04's "fixed top / scrolling middle / fixed bottom" layout.
    page.scroll = ft.ScrollMode.AUTO
    screen = ft.Column(spacing=0, controls=[hero(recipe), details, bottom_bar()])

    page.add(xray(screen) if XRAY else screen)


if __name__ == "__main__":
    ft.run(main)
