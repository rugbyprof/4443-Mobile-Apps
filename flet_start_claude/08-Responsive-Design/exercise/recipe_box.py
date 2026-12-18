"""
Exercise 08 - Recipe Box
========================
A recipe browser that works on a phone, a tablet and a desktop window.

    compact     bottom NavigationBar; a grid of recipe tiles; tap one to open
                its detail, with a back arrow
    medium      NavigationRail; the grid and the detail SIDE BY SIDE
    expanded+   the rail extended; still side by side, with more columns

    PART A - the layout rules (plain Python, no screen)
        Finish A1-A5. Then check them:
            python exercise/recipe_box.py --test
        All 10 checks must PASS before you start Part B.

    PART B - the app
        Finish B1-B5, then run it and RESIZE THE WINDOW:
            flet run exercise/recipe_box.py

The grid doesn't use ResponsiveRow. It MEASURES its own width
(Example 05) and asks your grid_columns() how many tiles fit, so it's
right in a phone screen and in a side-by-side pane alike.

Read the whole file first. The recipes, `screen.py` (imported from the
examples folder), FavouritesScreen and App are provided.
"""

import sys
from dataclasses import dataclass
from math import floor
from pathlib import Path

import flet as ft

# Reuse the module's Screen and size classes instead of copying them.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "examples"))
from screen import Screen, watch_screen  # noqa: E402


# ===========================================================================
# PART A - the layout rules
# ===========================================================================


# ---- A1 -------------------------------------------------------------------
def grid_columns(width: float, min_tile: float = 150, spacing: float = 12, max_columns: int = 6) -> int:
    """How many tiles fit side by side in `width`?
    n tiles need  n * min_tile + (n - 1) * spacing  pixels.
    Return the LARGEST n that fits, but never less than 1 (a very narrow
    space still shows one tile) and never more than max_columns.
    """
    # TODO A1
    return 1


# ---- A2 -------------------------------------------------------------------
def tile_width(width: float, columns: int, spacing: float = 12) -> float:
    """The width of each tile when `columns` tiles share `width` equally,
    with `spacing` between neighbours (not at the ends)."""
    # TODO A2
    return width


# ---- A3 -------------------------------------------------------------------
def split_widths(width: float, list_share: float = 0.5, min_list: float = 300, max_list: float = 520) -> tuple:
    """Side-by-side panes: (list_width, detail_width).
    * The list gets `list_share` of the width, kept within min_list..max_list.
    * The detail gets the rest, minus 1 (a pixel spare, so rounding the
      measured width can never make the Row overflow).
    """
    # TODO A3
    return width / 2, width / 2


# ---- A4 -------------------------------------------------------------------
def navigation_for(size: str) -> str:
    """"bar" for compact, "rail" for medium, "rail_extended" for expanded
    and large."""
    # TODO A4
    return "bar"


# ---- A5 -------------------------------------------------------------------
def panes_for(size: str, selected: str | None) -> tuple:
    """Which panes to show, left to right:
    * compact: ("detail",) when a recipe is selected, else ("list",)
    * anything wider: ("list", "detail")  (the detail may be empty)
    """
    # TODO A5
    return ("list",)


# ===========================================================================
# Self-test for Part A (provided):  python exercise/recipe_box.py --test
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

    close = lambda a, b: abs(a - b) < 0.01  # noqa: E731

    attempt("A1 grid_columns(): a phone fits 2", lambda: grid_columns(361) == 2 and grid_columns(200) == 1)
    attempt("A1 grid_columns(): an exact fit counts", lambda: grid_columns(312) == 2 and grid_columns(311) == 1 and grid_columns(474) == 3 and grid_columns(800) == 5)
    attempt("A1 grid_columns(): at least 1, at most max_columns", lambda: grid_columns(50) == 1 and grid_columns(0) == 1 and grid_columns(1500) == 6 and grid_columns(1500, max_columns=4) == 4)
    attempt("A2 tile_width(): shares the width", lambda: close(tile_width(361, 2), 174.5) and close(tile_width(100, 1), 100) and close(tile_width(504, 3, spacing=0), 168))
    attempt("A2 tiles + gaps add up to the width", lambda: all(close(c * tile_width(w, c) + 12 * (c - 1), w) for w in (361, 700, 1234) for c in (1, 2, 3, 5)))
    attempt("A3 split_widths(): half, within the limits", lambda: split_widths(900) == (450, 449))
    attempt("A3 split_widths(): clamped to min and max", lambda: split_widths(500) == (300, 199) and split_widths(2000) == (520, 1479))
    attempt("A4 navigation_for(): bar, rail, extended", lambda: [navigation_for(s) for s in ("compact", "medium", "expanded", "large")] == ["bar", "rail", "rail_extended", "rail_extended"])
    attempt("A5 panes_for(): compact shows one pane", lambda: panes_for("compact", None) == ("list",) and panes_for("compact", "soup") == ("detail",))
    attempt("A5 panes_for(): wider shows both", lambda: panes_for("medium", None) == ("list", "detail") and panes_for("large", "soup") == ("list", "detail"))

    print(f"\n{sum(results)}/{len(results)} checks passed")


# ===========================================================================
# Provided: the recipes
# ===========================================================================
@dataclass(frozen=True)
class Recipe:
    id: str
    name: str
    icon: str
    minutes: int
    level: str
    serves: int
    ingredients: tuple
    steps: tuple


RECIPES = [
    Recipe("pancakes", "Fluffy pancakes", ft.Icons.BREAKFAST_DINING, 25, "Easy", 4,
           ("2 cups flour", "2 eggs", "1½ cups milk", "2 tbsp sugar", "1 tbsp baking powder"),
           ("Whisk the dry ingredients.", "Beat in eggs and milk until just smooth.", "Cook ¼ cup at a time on a hot pan, flipping when bubbles appear.")),
    Recipe("soup", "Tomato soup", ft.Icons.SOUP_KITCHEN, 35, "Easy", 4,
           ("1 kg tomatoes", "1 onion", "2 cloves garlic", "500 ml stock", "Basil"),
           ("Soften the onion and garlic.", "Add tomatoes and stock; simmer 20 minutes.", "Blend, season, and add basil.")),
    Recipe("ramen", "Weeknight ramen", ft.Icons.RAMEN_DINING, 30, "Medium", 2,
           ("2 nests noodles", "1 litre broth", "2 eggs", "Spring onions", "Soy sauce"),
           ("Soft-boil the eggs for 6½ minutes.", "Heat the broth with soy sauce.", "Cook noodles, then assemble with egg and onions.")),
    Recipe("pizza", "Margherita pizza", ft.Icons.LOCAL_PIZZA, 90, "Medium", 2,
           ("Pizza dough", "Tomato passata", "Mozzarella", "Basil", "Olive oil"),
           ("Stretch the dough thin.", "Spread passata, add torn mozzarella.", "Bake at the highest heat for 8-10 minutes.")),
    Recipe("tacos", "Bean tacos", ft.Icons.LUNCH_DINING, 20, "Easy", 3,
           ("6 tortillas", "1 can black beans", "1 avocado", "Lime", "Salsa"),
           ("Warm and mash the beans with lime.", "Slice the avocado.", "Fill warm tortillas and top with salsa.")),
    Recipe("curry", "Chickpea curry", ft.Icons.RICE_BOWL, 40, "Medium", 4,
           ("2 cans chickpeas", "1 can coconut milk", "Curry paste", "Spinach", "Rice"),
           ("Fry the curry paste for a minute.", "Add chickpeas and coconut milk; simmer 15 minutes.", "Stir in spinach; serve with rice.")),
    Recipe("salad", "Greek salad", ft.Icons.ECO, 15, "Easy", 2,
           ("Tomatoes", "Cucumber", "Red onion", "Feta", "Olives"),
           ("Chop the vegetables into chunks.", "Add olives and a slab of feta.", "Dress with olive oil and oregano.")),
    Recipe("cake", "Chocolate cake", ft.Icons.CAKE, 75, "Hard", 8,
           ("200 g flour", "200 g sugar", "50 g cocoa", "3 eggs", "200 ml milk"),
           ("Mix dry and wet ingredients separately, then together.", "Bake at 180 °C for 35 minutes.", "Cool completely before icing.")),
    Recipe("icecream", "No-churn ice cream", ft.Icons.ICECREAM, 15, "Easy", 6,
           ("600 ml cream", "1 can condensed milk", "Vanilla"),
           ("Whip the cream to soft peaks.", "Fold in condensed milk and vanilla.", "Freeze for at least 6 hours.")),
]
BY_ID = {r.id: r for r in RECIPES}
LEVEL_TONE = {
    "Easy": (ft.Colors.SECONDARY_CONTAINER, ft.Colors.ON_SECONDARY_CONTAINER),
    "Medium": (ft.Colors.TERTIARY_CONTAINER, ft.Colors.ON_TERTIARY_CONTAINER),
    "Hard": (ft.Colors.ERROR_CONTAINER, ft.Colors.ON_ERROR_CONTAINER),
}
DESTINATIONS = [("Recipes", ft.Icons.MENU_BOOK_OUTLINED, ft.Icons.MENU_BOOK), ("Favourites", ft.Icons.FAVORITE_BORDER, ft.Icons.FAVORITE)]


# ===========================================================================
# PART B - the app
# ===========================================================================


# ---- B1 -------------------------------------------------------------------
@ft.component
def RecipeTile(recipe: Recipe, width: float, selected: bool, on_open):
    """One tile, exactly `width` wide (it's inside a wrapping Row):
    * a 90-tall PRIMARY_CONTAINER block with the recipe's icon (size 40,
      ON_PRIMARY_CONTAINER) in the middle
    * the name (bold), then "25 min · Easy" in ON_SURFACE_VARIANT, size 12
    * background SURFACE_CONTAINER_LOW; a 2-wide PRIMARY border when
      `selected`, otherwise 1-wide OUTLINE_VARIANT; corners 12, clipped
    * clicking calls on_open(recipe.id)
    """
    # TODO B1
    return ft.Text(f"TODO B1: {recipe.name}", color=ft.Colors.ERROR)


# ---- B2 -------------------------------------------------------------------
@ft.component
def RecipeGrid(recipes: list, selected: str | None, on_open):
    """Tiles in as many columns as fit THIS component's width.
    * Measure yourself: a Container with on_size_change storing the width
      (rounded) in use_state.
    * columns = grid_columns(width); each tile is
      floor(tile_width(width, columns)) wide. (Round DOWN: a tile even a
      fraction too wide would wrap onto the next line.)
    * Lay the tiles out in a Row(wrap=True, spacing=12, run_spacing=12).
    * Show a small "{width} px · {columns} columns" caption above it, in
      ON_SURFACE_VARIANT, size 11, so you can watch it work.
    """
    # TODO B2
    return ft.Column(
        controls=[ft.Text("TODO B2: the grid", color=ft.Colors.ERROR)]
        + [RecipeTile(r, 150, r.id == selected, on_open) for r in recipes]
    )


# ---- B3 -------------------------------------------------------------------
@ft.component
def RecipeDetail(recipe: Recipe | None, favourite: bool, on_favourite):
    """The recipe, or (when recipe is None) a centred "Pick a recipe" hint.
    * the name as HEADLINE_SMALL, then a Row(wrap=True) of facts:
      minutes, level (coloured with LEVEL_TONE) and "Serves N"
    * an IconButton: FAVORITE (in ERROR colour) when favourite, else
      FAVORITE_BORDER; clicking calls on_favourite(recipe.id)
    * "Ingredients" (TITLE_MEDIUM) and one "• item" Text per ingredient
    * "Method" (TITLE_MEDIUM) and numbered steps "1. ..."
    * keep lines readable: put it all in a Container with max_width=560
    """
    # TODO B3
    return ft.Text("TODO B3: the recipe", color=ft.Colors.ERROR)


# ---- B4 -------------------------------------------------------------------
@ft.component
def AppNavigation(kind: str, tab: int, on_change, favourites: int):
    """The navigation control for `kind` (from navigation_for()):
    * "bar": a NavigationBar
    * "rail": a NavigationRail with label_type ALL
    * "rail_extended": a NavigationRail with extended=True,
      min_extended_width=200
    Use DESTINATIONS (label, icon, selected icon). selected_index=tab;
    on_change calls on_change(e.control.selected_index). The Favourites
    icon carries a Badge with the count (hidden when it's 0): put the
    badge on an ft.Icon (Module 05's NavigationBar lesson).
    """
    # TODO B4
    # (A placeholder bar, so the app runs before you start.)
    if kind == "bar":
        todo = ft.NavigationBarDestination(icon=ft.Icons.CONSTRUCTION, label="TODO B4")
        return ft.NavigationBar(destinations=[todo, todo])
    return ft.Container(width=80, padding=8, content=ft.Text("TODO B4", color=ft.Colors.ERROR))


# ---- B5 -------------------------------------------------------------------
@ft.component
def BrowseScreen(screen: Screen, recipes: list, selected: str | None, on_open, favourites: tuple, on_favourite):
    """The Recipes tab. Use panes_for(screen.size_class, selected):
    * ("list",):   RecipeGrid
    * ("detail",): RecipeDetail (App's app bar shows the back arrow)
    * ("list", "detail"): a Row (vertical_alignment START) of
        - the grid in a Container of list_width, padding 16 on the right,
          and a 1-wide OUTLINE_VARIANT border on its right side
        - the detail in a Container of detail_width with padding 16
      Get the widths from split_widths() of THIS component's width:
      measure yourself, like B2.
      (Why not a VerticalDivider? Inside a scrolling Column it has no
      height to fill, so it doesn't show.)
    """
    # TODO B5
    return ft.Column(
        controls=[ft.Text("TODO B5: list, detail or both", color=ft.Colors.ERROR), RecipeGrid(recipes, selected, on_open)]
    )


# ===========================================================================
# Provided
# ===========================================================================
@ft.component
def FavouritesScreen(favourites: tuple, on_open):
    if not favourites:
        return ft.Container(
            padding=40,
            alignment=ft.Alignment.CENTER,
            content=ft.Text("No favourites yet. Tap ♡ on a recipe.", color=ft.Colors.ON_SURFACE_VARIANT),
        )
    return RecipeGrid([BY_ID[f] for f in favourites], None, on_open)


@ft.component
def App(screen: Screen):
    tab, set_tab = ft.use_state(0)
    selected, set_selected = ft.use_state(None)  # recipe id
    favourites, set_favourites = ft.use_state(())

    def open_recipe(recipe_id: str):
        set_selected(recipe_id)
        set_tab(0)

    def toggle_favourite(recipe_id: str):
        set_favourites(lambda f: tuple(x for x in f if x != recipe_id) if recipe_id in f else f + (recipe_id,))

    kind = navigation_for(screen.size_class)
    showing_detail_alone = tab == 0 and panes_for(screen.size_class, selected) == ("detail",)

    if tab == 0:
        body = BrowseScreen(screen, RECIPES, selected, open_recipe, favourites, toggle_favourite)
    else:
        body = FavouritesScreen(favourites, open_recipe)
    # STRETCH: the grid must fill the width, or it would measure only its tiles.
    scrolling = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[ft.Container(padding=16, content=body)])

    nav = AppNavigation(kind, tab, set_tab, len(favourites))
    if kind == "bar":
        controls, nav_bar = [scrolling], nav
    else:
        controls = [ft.Row(expand=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.START, controls=[nav, ft.VerticalDivider(width=1), scrolling])]
        nav_bar = None

    return ft.View(
        route="/",
        padding=0,
        appbar=ft.AppBar(
            title=ft.Text(BY_ID[selected].name if showing_detail_alone else "Recipe box"),
            center_title=False,
            leading=ft.IconButton(ft.Icons.ARROW_BACK, tooltip="Back", on_click=lambda e: set_selected(None)) if showing_detail_alone else None,
            actions=[ft.Container(padding=ft.Padding.only(right=16), content=ft.Text(f"{screen.width:.0f} · {screen.size_class}", size=12))],
        ),
        navigation_bar=nav_bar,
        controls=controls,
    )


def main(page: ft.Page):
    page.title = "Recipe box"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.ORANGE)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App, watch_screen(page))


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test()
    else:
        ft.run(main)
