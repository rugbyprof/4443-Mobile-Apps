"""
Example 08 - Daily Habits: a Light/Dark Mode App (practical application)
========================================================================
A small habit tracker whose Appearance tab lets the user choose:

    Theme    Light / System / Dark   (plus a quick sun/moon button)
    Accent   six seed colours
    Font     Default / Atkinson / Serif
    Corners  Round / Soft / Square

...and REMEMBERS the choices: close the app, open it again, and it looks
the way you left it.

How it fits together:

    Settings (observable)  ->  App: page.theme / dark_theme / theme_mode
        |  to_prefs()            |
        v                        +-> SettingsContext -> every component
    SharedPreferences                 (corners, is_dark for status colours)
        ^
        |  from_prefs()  (in main, BEFORE the first render)

  * Settings is plain data + rules. `from_prefs()` never trusts what it
    loads: a missing key, or a value from an older version of the app,
    falls back to the default. Run `python examples/08_light_dark_app.py
    --demo` to see that without a screen.
  * Nothing on the Today screen picks a colour: roles for everything,
    plus one extended colour (the green "done" card) with a light and a
    dark version, chosen with `settings.is_dark`.
  * Corners are a token (Example 06) that the user controls. It reaches
    cards through context and buttons/fields through the theme
    (Example 05).
  * main() keeps `settings.system_dark` up to date, so "System" knows
    what the device is showing (Example 07).

The habits themselves are NOT saved; that's Module 14 (SQLite).

Run it:
    flet run examples/08_light_dark_app.py
"""

import sys
from dataclasses import dataclass, replace
from datetime import datetime

import flet as ft

GOOGLE_FONTS = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
PAGE_FONTS = {
    "Atkinson": GOOGLE_FONTS + "atkinsonhyperlegible/AtkinsonHyperlegible-Regular.ttf",
    "Crimson": GOOGLE_FONTS + "crimsontext/CrimsonText-Regular.ttf",
}

# ===========================================================================
# Settings: the user's choices, with their rules (no Flet controls in here)
# ===========================================================================
ACCENTS = {
    "Teal": "#00897B",
    "Indigo": "#3949AB",
    "Berry": "#C2185B",
    "Orange": "#EF6C00",
    "Forest": "#2E7D32",
    "Slate": "#546E7A",
}
FONTS = {"Default": None, "Atkinson": "Atkinson", "Serif": "Crimson"}  # label -> page.fonts name
CORNERS = {"Round": 20, "Soft": 10, "Square": 2}  # label -> radius
MODES = ("light", "system", "dark")
DEFAULTS = {"mode": "system", "accent": "Teal", "font": "Default", "corners": "Soft"}
ALLOWED = {"mode": MODES, "accent": ACCENTS, "font": FONTS, "corners": CORNERS}
PREFS_PREFIX = "daily_habits."  # one app's keys shouldn't collide with another's


@ft.observable
@dataclass
class Settings:
    mode: str = DEFAULTS["mode"]
    accent: str = DEFAULTS["accent"]
    font: str = DEFAULTS["font"]
    corners: str = DEFAULTS["corners"]
    system_dark: bool = False  # a FACT about the device, not a choice: never saved

    @classmethod
    def from_prefs(cls, saved: dict) -> "Settings":
        """Build Settings from whatever storage returned. Never trust it."""
        values = {}
        for key, default in DEFAULTS.items():
            value = saved.get(key)
            values[key] = value if value in ALLOWED[key] else default
        return cls(**values)

    def to_prefs(self) -> dict:
        return {key: getattr(self, key) for key in DEFAULTS}

    def reset(self):
        for key, value in DEFAULTS.items():
            setattr(self, key, value)

    @property
    def is_dark(self) -> bool:
        """Is the screen dark RIGHT NOW? (System = whatever the device says.)"""
        return self.mode == "dark" or (self.mode == "system" and self.system_dark)

    @property
    def radius(self) -> int:
        return CORNERS[self.corners]

    def theme(self) -> ft.Theme:
        """One theme for light AND dark: only the mode differs."""
        shape = ft.RoundedRectangleBorder(radius=self.radius)
        return ft.Theme(
            color_scheme_seed=ACCENTS[self.accent],
            font_family=FONTS[self.font],
            filled_button_theme=ft.FilledButtonTheme(style=ft.ButtonStyle(shape=shape)),
            outlined_button_theme=ft.OutlinedButtonTheme(style=ft.ButtonStyle(shape=shape)),
            input_decoration_theme=ft.InputDecorationTheme(border=ft.OutlineInputBorder(border_radius=self.radius)),
        )


async def save(prefs: ft.SharedPreferences, settings: Settings):
    for key, value in settings.to_prefs().items():
        await prefs.set(PREFS_PREFIX + key, value)


SettingsContext = ft.create_context(None)

# ===========================================================================
# Habits (kept in App's state; not saved)
# ===========================================================================
@dataclass(frozen=True)
class Habit:
    id: int
    name: str
    icon: str
    streak: int = 0
    done: bool = False


STARTER = (
    Habit(1, "Drink water", ft.Icons.WATER_DROP, streak=6),
    Habit(2, "Walk 20 minutes", ft.Icons.DIRECTIONS_WALK, streak=3, done=True),
    Habit(3, "Read 10 pages", ft.Icons.MENU_BOOK, streak=12),
    Habit(4, "Stretch", ft.Icons.SELF_IMPROVEMENT),
)

# Extended colour (Example 07): a "done" card, in a light and a dark version.
DONE = {"light": ("#E6F4EA", "#1E6B34"), "dark": ("#16341F", "#8FD9A3")}

# ===========================================================================
# Styled components
# ===========================================================================
@ft.component
def Surface(content: ft.Control, bgcolor=None):
    settings = ft.use_context(SettingsContext)
    return ft.Container(
        content=content,
        padding=16,
        border_radius=settings.radius,
        bgcolor=bgcolor or ft.Colors.SURFACE_CONTAINER_LOW,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
    )


def section(text: str) -> ft.Control:
    return ft.Container(
        padding=ft.Padding.only(top=12),
        content=ft.Text(text, theme_style=ft.TextThemeStyle.TITLE_MEDIUM, color=ft.Colors.PRIMARY),
    )


@ft.component
def ProgressCard(done: int, total: int):
    fraction = done / total if total else 0
    if total and done == total:
        message = "Everything done. Nice!"
    elif done:
        message = f"{total - done} to go"
    else:
        message = "A fresh start"
    return Surface(
        ft.Row(
            spacing=16,
            controls=[
                ft.Stack(
                    width=64,
                    height=64,
                    controls=[
                        ft.ProgressRing(value=fraction, width=64, height=64, stroke_width=7, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST),
                        ft.Container(
                            alignment=ft.Alignment.CENTER,
                            content=ft.Text(f"{round(fraction * 100)}%", theme_style=ft.TextThemeStyle.LABEL_LARGE, color=ft.Colors.ON_SURFACE),
                        ),
                    ],
                ),
                ft.Column(
                    spacing=2,
                    controls=[
                        ft.Text(f"{done} of {total} done", theme_style=ft.TextThemeStyle.TITLE_LARGE, color=ft.Colors.ON_SURFACE),
                        ft.Text(message, color=ft.Colors.ON_SURFACE_VARIANT),
                    ],
                ),
            ],
        )
    )


@ft.component
def HabitCard(habit: Habit, on_toggle):
    """The habit is a PROP (not looked up by id): see Module 06's common mistakes."""
    settings = ft.use_context(SettingsContext)
    bg, fg = DONE["dark" if settings.is_dark else "light"]
    text_color = fg if habit.done else ft.Colors.ON_SURFACE
    return Surface(
        bgcolor=bg if habit.done else None,
        content=ft.Row(
            spacing=12,
            controls=[
                ft.Container(
                    width=40,
                    height=40,
                    border_radius=settings.radius,
                    bgcolor=ft.Colors.PRIMARY_CONTAINER,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Icon(habit.icon, color=ft.Colors.ON_PRIMARY_CONTAINER, size=22),
                ),
                ft.Column(
                    expand=True,
                    spacing=2,
                    controls=[
                        ft.Text(habit.name, theme_style=ft.TextThemeStyle.BODY_LARGE, color=text_color),
                        ft.Row(
                            spacing=4,
                            controls=[
                                ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT, size=16, color=fg if habit.done else ft.Colors.TERTIARY),
                                ft.Text(
                                    f"{habit.streak}-day streak" if habit.streak else "No streak yet",
                                    theme_style=ft.TextThemeStyle.LABEL_MEDIUM,
                                    color=fg if habit.done else ft.Colors.ON_SURFACE_VARIANT,
                                ),
                            ],
                        ),
                    ],
                ),
                ft.IconButton(
                    icon=ft.Icons.CHECK_CIRCLE if habit.done else ft.Icons.RADIO_BUTTON_UNCHECKED,
                    icon_color=fg if habit.done else ft.Colors.OUTLINE,
                    tooltip="Mark not done" if habit.done else "Mark done",
                    on_click=lambda e: on_toggle(habit.id),
                ),
            ],
        ),
    )


@ft.component
def TodayScreen(habits: tuple, on_toggle, on_add):
    draft, set_draft = ft.use_state("")
    done = sum(h.done for h in habits)
    now = datetime.now()
    greeting = "Good morning" if now.hour < 12 else "Good afternoon" if now.hour < 18 else "Good evening"

    def add(e=None):
        if draft.strip():
            on_add(draft.strip())
            set_draft("")

    return ft.Column(
        spacing=10,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text(now.strftime("%A %d %B").upper(), theme_style=ft.TextThemeStyle.LABEL_MEDIUM, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(greeting, theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            ProgressCard(done, len(habits)),
            section("Habits"),
            *[HabitCard(h, on_toggle, key=h.id) for h in habits],
            ft.Row(
                controls=[
                    ft.TextField(
                        expand=True,
                        dense=True,
                        hint_text="New habit",
                        value=draft,
                        max_length=30,
                        counter="",  # hide the 0/30 counter
                        on_change=lambda e: set_draft(e.control.value),
                        on_submit=add,
                    ),
                    ft.FilledButton("Add", icon=ft.Icons.ADD, on_click=add, disabled=not draft.strip()),
                ],
            ),
        ],
    )


@ft.component
def ChoiceRow(options, value: str, on_pick, icons: dict | None = None):
    """A SegmentedButton for picking one of `options`."""
    return ft.SegmentedButton(
        selected=[value],
        show_selected_icon=False,
        on_change=lambda e: on_pick(e.control.selected[0]),
        segments=[
            ft.Segment(
                value=option,
                label=ft.Text(option.title()),
                icon=ft.Icon(icons[option]) if icons else None,
            )
            for option in options
        ],
    )


@ft.component
def AccentDot(name: str, chosen: bool, on_pick):
    return ft.Container(
        width=40,
        height=40,
        border_radius=20,
        bgcolor=ACCENTS[name],
        tooltip=name,
        border=ft.Border.all(3, ft.Colors.ON_SURFACE) if chosen else None,
        alignment=ft.Alignment.CENTER,
        content=ft.Icon(ft.Icons.CHECK, color=ft.Colors.WHITE, size=20) if chosen else None,
        on_click=lambda e: on_pick(name),
    )


@ft.component
def BothModesPreview():
    """Light and dark side by side, using LOCAL themes (Example 02)."""
    settings = ft.use_context(SettingsContext)

    def sample(mode: ft.ThemeMode, label: str) -> ft.Control:
        return ft.Container(
            expand=True,
            theme=settings.theme(),
            dark_theme=settings.theme(),
            theme_mode=mode,
            bgcolor=ft.Colors.SURFACE,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=settings.radius,
            padding=12,
            content=ft.Column(
                spacing=8,
                controls=[
                    ft.Text(label, theme_style=ft.TextThemeStyle.LABEL_LARGE, color=ft.Colors.ON_SURFACE),  # explicit colour: local theme
                    ft.FilledButton("Button"),
                    ft.Row([ft.Switch(value=True, scale=0.8), ft.Icon(ft.Icons.FAVORITE, color=ft.Colors.TERTIARY)], spacing=0),
                ],
            ),
        )

    return ft.Row([sample(ft.ThemeMode.LIGHT, "Light"), sample(ft.ThemeMode.DARK, "Dark")])


@ft.component
def AppearanceScreen(on_change, on_reset):
    settings = ft.use_context(SettingsContext)
    device = "dark" if settings.system_dark else "light"
    return ft.Column(
        spacing=10,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Appearance", theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            section("Theme"),
            ChoiceRow(
                MODES,
                settings.mode,
                lambda m: on_change(mode=m),
                icons={"light": ft.Icons.LIGHT_MODE, "system": ft.Icons.BRIGHTNESS_AUTO, "dark": ft.Icons.DARK_MODE},
            ),
            ft.Text(
                f"Following your device, which is set to {device}." if settings.mode == "system" else "The same on every device.",
                theme_style=ft.TextThemeStyle.BODY_SMALL,
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            section(f"Accent colour · {settings.accent}"),
            ft.Row(
                spacing=10,
                wrap=True,
                controls=[AccentDot(name, name == settings.accent, lambda n: on_change(accent=n)) for name in ACCENTS],
            ),
            section("Font"),
            ChoiceRow(list(FONTS), settings.font, lambda f: on_change(font=f)),
            section("Corners"),
            ChoiceRow(list(CORNERS), settings.corners, lambda c: on_change(corners=c)),
            section("Preview"),
            BothModesPreview(),
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text("Saved on this device.", theme_style=ft.TextThemeStyle.BODY_SMALL, color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.TextButton("Reset to defaults", icon=ft.Icons.RESTART_ALT, on_click=on_reset),
                ],
            ),
        ],
    )


# ===========================================================================
# App
# ===========================================================================
TODAY, APPEARANCE = 0, 1


@ft.component
def App(settings: Settings, prefs: ft.SharedPreferences):
    tab, set_tab = ft.use_state(TODAY)
    habits, set_habits = ft.use_state(STARTER)

    # Settings -> page. Reading settings here also makes App re-render when they change.
    page = ft.context.page
    page.theme = settings.theme()
    page.dark_theme = settings.theme()
    page.theme_mode = ft.ThemeMode(settings.mode)

    async def change(**choices):
        for name, value in choices.items():
            setattr(settings, name, value)  # observable: everything re-renders
        await save(prefs, settings)

    async def reset(e):
        settings.reset()
        await save(prefs, settings)

    async def quick_toggle(e):
        await change(mode="light" if settings.is_dark else "dark")

    def toggle(habit_id: int):
        def flip(h: Habit) -> Habit:
            return replace(h, done=not h.done, streak=max(0, h.streak + (-1 if h.done else 1)))

        set_habits(lambda current: tuple(flip(h) if h.id == habit_id else h for h in current))

    def add(name: str):
        set_habits(lambda current: current + (Habit(max((h.id for h in current), default=0) + 1, name, ft.Icons.STAR),))

    def build_view():
        # Created INSIDE the provider callback, so they can read the context.
        screen = (
            TodayScreen(habits, on_toggle=toggle, on_add=add)
            if tab == TODAY
            else AppearanceScreen(on_change=change, on_reset=reset)
        )
        return ft.View(
            route="/",
            padding=16,
            scroll=ft.ScrollMode.AUTO,
            appbar=ft.AppBar(
                title=ft.Text("Daily Habits"),
                actions=[
                    ft.IconButton(
                        icon=ft.Icons.LIGHT_MODE if settings.is_dark else ft.Icons.DARK_MODE,
                        tooltip="Switch to light" if settings.is_dark else "Switch to dark",
                        on_click=quick_toggle,
                    )
                ],
            ),
            navigation_bar=ft.NavigationBar(
                selected_index=tab,
                on_change=lambda e: set_tab(e.control.selected_index),
                destinations=[
                    ft.NavigationBarDestination(icon=ft.Icons.CHECKLIST, label="Today"),
                    ft.NavigationBarDestination(icon=ft.Icons.PALETTE_OUTLINED, selected_icon=ft.Icons.PALETTE, label="Appearance"),
                ],
            ),
            controls=[screen],
        )

    return SettingsContext(settings, build_view)


async def main(page: ft.Page):
    page.title = "Daily Habits"
    page.fonts = PAGE_FONTS
    if not page.web:
        page.window.width = 393
        page.window.height = 852

    # 1. Load the saved choices BEFORE the first render, so the app never
    #    flashes the wrong theme.
    prefs = ft.SharedPreferences()
    saved = {key: await prefs.get(PREFS_PREFIX + key) for key in DEFAULTS}
    settings = Settings.from_prefs(saved)

    # 2. Keep the device fact up to date (Example 07).
    settings.system_dark = page.platform_brightness == ft.Brightness.DARK

    def brightness_changed(e):
        settings.system_dark = page.platform_brightness == ft.Brightness.DARK

    page.on_platform_brightness_change = brightness_changed

    page.render_views(App, settings, prefs)


def demo():
    """The Settings rules, without a screen."""
    print("Nothing saved yet:      ", Settings.from_prefs({}).to_prefs())
    saved = {"mode": "dark", "accent": "Berry", "font": "Comic Sans", "corners": 12}
    print("Saved by an old version:", saved)
    print("  ...loads as:          ", Settings.from_prefs(saved).to_prefs())
    s = Settings(mode="system")
    s.system_dark = True
    print("System mode, device dark -> is_dark =", s.is_dark)
    s.system_dark = False
    print("System mode, device light -> is_dark =", s.is_dark)
    s.mode = "dark"
    print("Dark mode, device light   -> is_dark =", s.is_dark)


if __name__ == "__main__":
    if "--demo" in sys.argv:
        demo()
    else:
        ft.run(main)
