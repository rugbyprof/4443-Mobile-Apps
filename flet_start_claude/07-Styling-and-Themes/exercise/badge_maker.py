"""
Exercise 07 - Badge Maker
=========================
Make a name badge for a conference. The user picks the badge colour; the
app picks a READABLE text colour, and shows how readable it is.

    PART A - colour maths (plain Python, no screen)
        Finish A1-A7. Then check them:
            python exercise/badge_maker.py --test
        All 10 checks must PASS before you start Part B.

    PART B - the app
        Finish B1-B5, then run it:
            flet run exercise/badge_maker.py

Two kinds of colour live in this app, and the difference is the point:

  * The BADGE's colours are CONTENT. The user chose them, the badge gets
    printed, and they must not change with dark mode. Fixed hex values
    are right here.
  * Everything else (the app's own screens) uses ROLES only:
    ft.Colors.PRIMARY, ON_SURFACE, SURFACE_CONTAINER_LOW... so it works in
    light AND dark. No ft.Colors.RED or "#..." outside the badge.

Read the whole file first. The Badge model, NameAndRole, Section and App
are provided.
"""

import re
import sys
from dataclasses import dataclass

import flet as ft

HEX6 = re.compile(r"^[0-9a-fA-F]{6}$")
HEX3 = re.compile(r"^[0-9a-fA-F]{3}$")
BLACK, WHITE = "#000000", "#FFFFFF"


# ===========================================================================
# PART A - colour maths
# ===========================================================================


# ---- A1 -------------------------------------------------------------------
def parse_hex(text: str) -> tuple[int, int, int]:
    """"#1E88E5" -> (30, 136, 229).
    * Ignore spaces around the text, and an optional leading "#".
    * Six hex digits (either case): one pair per channel.
    * Three hex digits are short for six: "#ABC" means "#AABBCC".
    * Anything else: raise ValueError("Use 6 hex digits, like #1E88E5").
    Hint: int("E5", 16) == 229
    """
    # TODO A1
    return (0, 0, 0)


# ---- A2 -------------------------------------------------------------------
def to_hex(rgb) -> str:
    """(30, 136, 229) -> "#1E88E5". Upper case, always 7 characters.
    Round each channel to the nearest int and keep it within 0..255 first:
    (300, -5, 127.6) -> "#FF0080".
    Hint: f"{200:02X}" == "C8"
    """
    # TODO A2
    return "#000000"


# ---- A3 -------------------------------------------------------------------
def mix(color_a: str, color_b: str, amount: float) -> str:
    """Blend two hex colours. amount=0 -> color_a, amount=1 -> color_b,
    0.5 -> halfway. Each channel: a + (b - a) * amount. Return hex (A2).
    Used for tints: mix(colour, WHITE, 0.8) is a pale version of colour.
    """
    # TODO A3
    return color_a


# ---- A4 -------------------------------------------------------------------
def relative_luminance(color: str) -> float:
    """How bright a colour LOOKS, from 0.0 (black) to 1.0 (white). WCAG:
    1. each channel c (0..255) -> s = c / 255
    2. linearise: s / 12.92 if s <= 0.04045, else ((s + 0.055) / 1.055) ** 2.4
    3. L = 0.2126 * R + 0.7152 * G + 0.0722 * B   (of the linear values)
    Green counts most: our eyes are most sensitive to it.
    """
    # TODO A4
    return 0.0


# ---- A5 -------------------------------------------------------------------
def contrast_ratio(color_a: str, color_b: str) -> float:
    """(lighter + 0.05) / (darker + 0.05), using relative luminance.
    1.0 = no contrast (same colour), 21.0 = black on white.
    The order of the arguments must not matter.
    """
    # TODO A5
    return 1.0


# ---- A6 -------------------------------------------------------------------
def grade(ratio: float, large: bool = False) -> str:
    """The WCAG level a contrast ratio reaches:
                      normal text    large text (24+, or 19+ bold)
        "AAA"           >= 7.0          >= 4.5
        "AA"            >= 4.5          >= 3.0
        "Fail"          below           below
    """
    # TODO A6
    return "Fail"


# ---- A7 -------------------------------------------------------------------
def best_text_color(background: str) -> str:
    """BLACK or WHITE, whichever has the higher contrast on `background`.
    (On a tie, BLACK.) Try "#1E88E5": the answer may surprise you.
    """
    # TODO A7
    return BLACK


# ===========================================================================
# Self-test for Part A (provided):  python exercise/badge_maker.py --test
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

    def raises(text):
        try:
            parse_hex(text)
        except ValueError:
            return True
        return False

    close = lambda a, b: abs(a - b) < 0.005  # noqa: E731

    attempt("A1 parse_hex(): six digits", lambda: parse_hex("#1E88E5") == (30, 136, 229) and parse_hex(" 1e88e5 ") == (30, 136, 229))
    attempt("A1 parse_hex(): three-digit short form", lambda: parse_hex("#abc") == (170, 187, 204))
    attempt("A1 parse_hex(): bad input raises ValueError", lambda: all(raises(t) for t in ("", "#12345", "#GGGGGG", "red", "#1234567")))
    attempt("A2 to_hex(): format, rounding and limits", lambda: to_hex((30, 136, 229)) == "#1E88E5" and to_hex((300, -5, 127.6)) == "#FF0080" and to_hex((0, 0, 0)) == BLACK)
    attempt("A3 mix(): ends and middle", lambda: mix(BLACK, WHITE, 0) == BLACK and mix(BLACK, WHITE, 1) == WHITE and mix(BLACK, WHITE, 0.5) == "#808080" and mix("#FF0000", "#0000FF", 0.25) == "#BF0040")
    attempt("A4 relative_luminance(): white, black, mid grey", lambda: close(relative_luminance(WHITE), 1.0) and relative_luminance(BLACK) == 0.0 and close(relative_luminance("#808080"), 0.2159))
    attempt("A5 contrast_ratio(): 21, 1, and order doesn't matter", lambda: close(contrast_ratio(BLACK, WHITE), 21) and close(contrast_ratio("#1E88E5", "#1E88E5"), 1) and contrast_ratio(WHITE, "#1E88E5") == contrast_ratio("#1E88E5", WHITE))
    attempt("A5 contrast_ratio(): the famous #767676 on white", lambda: close(contrast_ratio("#767676", WHITE), 4.54))
    attempt(
        "A6 grade(): normal and large text",
        lambda: [grade(r) for r in (7.0, 6.99, 4.5, 4.49)] == ["AAA", "AA", "AA", "Fail"]
        and [grade(r, large=True) for r in (4.5, 3.0, 2.99)] == ["AAA", "AA", "Fail"],
    )
    attempt("A7 best_text_color(): yellow, navy, and that blue", lambda: best_text_color("#FFEB3B") == BLACK and best_text_color("#1A237E") == WHITE and best_text_color("#1E88E5") == BLACK)

    print(f"\n{sum(results)}/{len(results)} checks passed")


# ===========================================================================
# Provided: the model
# ===========================================================================
SWATCHES = ["#1E88E5", "#1A237E", "#2E7D32", "#C62828", "#F9A825", "#FFEB3B", "#6A1B9A", "#ECEFF1"]
ROLES = ["Speaker", "Attendee", "Volunteer", "Organiser"]
TEXT_CHOICES = {"auto": "Auto", BLACK: "Black", WHITE: "White"}  # value -> label


@ft.observable
@dataclass
class Badge:
    name: str = "Ada Lovelace"
    role: str = "Speaker"
    event: str = "PyCon Prairie 2027"
    background: str = "#1E88E5"
    text_choice: str = "auto"  # "auto", BLACK or WHITE

    @property
    def text_color(self) -> str:
        return best_text_color(self.background) if self.text_choice == "auto" else self.text_choice


BadgeContext = ft.create_context(None)


def chip(label: str, ok: bool) -> ft.Control:
    """A small status chip that doesn't rely on colour alone (icon + word).
    Uses roles: primary_container for good, error_container for bad."""
    return ft.Container(
        bgcolor=ft.Colors.PRIMARY_CONTAINER if ok else ft.Colors.ERROR_CONTAINER,
        border_radius=8,
        padding=ft.Padding.symmetric(horizontal=8, vertical=4),
        content=ft.Row(
            spacing=4,
            tight=True,
            controls=[
                ft.Icon(ft.Icons.CHECK if ok else ft.Icons.CLOSE, size=16, color=ft.Colors.ON_PRIMARY_CONTAINER if ok else ft.Colors.ON_ERROR_CONTAINER),
                ft.Text(label, size=12, color=ft.Colors.ON_PRIMARY_CONTAINER if ok else ft.Colors.ON_ERROR_CONTAINER),
            ],
        ),
    )


# ===========================================================================
# PART B - the app
# ===========================================================================


# ---- B1 -------------------------------------------------------------------
@ft.component
def BadgePreview():
    """The badge itself, about 240 tall, filling the width:
    * background: badge.background; text: badge.text_color (everything on it)
    * a top strip, 36 tall, coloured mix(background, text_color, 0.2), with
      the event name in it (size 12)
    * then the name (size 28, bold) and the role (size 16)
    * corners 16, clipped (clip_behavior) so the strip follows them
    Fixed colours are right HERE: this is content, not app chrome.
    """
    # TODO B1
    return ft.Text("TODO B1: the badge", color=ft.Colors.ERROR)


# ---- B2 -------------------------------------------------------------------
@ft.component
def ContrastReport():
    """One line: "Contrast 5.7 : 1" (one decimal), then two chips (use
    `chip()`): "Text AA" / "Large AAA" style, using grade(). A chip is ok
    unless its grade is "Fail". Roles only, no fixed colours."""
    # TODO B2
    return ft.Text("TODO B2: contrast report", color=ft.Colors.ERROR)


# ---- B3 -------------------------------------------------------------------
@ft.component
def ColorPicker():
    """Choose badge.background:
    * a row (wrap=True) of 36x36 round swatches, one per SWATCHES colour;
      clicking one sets badge.background. The chosen one has a 3-wide
      border in ON_SURFACE.
    * a TextField "Hex colour" with its OWN text in use_state. On change:
      keep the text; if parse_hex() accepts it, set badge.background to
      to_hex(parse_hex(text)). Show parse_hex's error message (error=)
      only when the text isn't empty and isn't valid.
    """
    # TODO B3
    return ft.Text("TODO B3: colour picker", color=ft.Colors.ERROR)


# ---- B4 -------------------------------------------------------------------
@ft.component
def TextColorPicker():
    """A SegmentedButton for badge.text_choice with TEXT_CHOICES
    (Auto / Black / White). Try White on yellow: the report should fail."""
    # TODO B4
    return ft.Text("TODO B4: text colour picker", color=ft.Colors.ERROR)


# ---- B5 -------------------------------------------------------------------
MODE_ICONS = {"light": ft.Icons.LIGHT_MODE, "dark": ft.Icons.DARK_MODE, "system": ft.Icons.BRIGHTNESS_AUTO}
NEXT_MODE = {"light": "dark", "dark": "system", "system": "light"}


@ft.component
def ThemeModeButton(mode: str, on_change):
    """An IconButton for the app bar. Shows MODE_ICONS[mode]; its tooltip
    says the current mode ("Theme: dark"); clicking calls
    on_change(NEXT_MODE[mode])."""
    # TODO B5
    return ft.Text("TODO B5", color=ft.Colors.ERROR)


# ===========================================================================
# Provided
# ===========================================================================
@ft.component
def NameAndRole():
    badge = ft.use_context(BadgeContext)

    def role_picked(e):
        badge.role = e.control.value

    return ft.Column(
        spacing=8,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.TextField(label="Name", value=badge.name, max_length=24, dense=True, on_change=lambda e: setattr(badge, "name", e.control.value)),
            ft.Dropdown(
                label="Role",
                value=badge.role,
                dense=True,
                expand=True,
                on_select=role_picked,
                options=[ft.dropdown.Option(r) for r in ROLES],
            ),
        ],
    )


def Section(title: str, *controls: ft.Control) -> ft.Control:
    return ft.Column(
        spacing=6,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_SMALL, color=ft.Colors.PRIMARY), *controls],
    )


@ft.component
def App():
    badge = ft.use_ref(Badge).current  # one Badge for the life of the app
    mode, set_mode = ft.use_state("light")
    ft.context.page.theme_mode = ft.ThemeMode(mode)

    def build_view():
        return ft.View(
            route="/",
            padding=16,
            scroll=ft.ScrollMode.AUTO,
            appbar=ft.AppBar(title=ft.Text("Badge maker"), actions=[ThemeModeButton(mode, set_mode)]),
            controls=[
                ft.Column(
                    spacing=16,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        BadgePreview(),
                        ContrastReport(),
                        Section("Who", NameAndRole()),
                        Section("Badge colour", ColorPicker()),
                        Section("Text colour", TextColorPicker()),
                    ],
                )
            ],
        )

    return BadgeContext(badge, build_view)


def main(page: ft.Page):
    page.title = "Badge maker"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    page.dark_theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test()
    else:
        ft.run(main)
