<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T07-Styling-and-Themes
name: T07-Styling-and-Themes
title: Styling and Themes
description: Colour roles, seed colour schemes, light/dark/system modes, the type
  scale and fonts, shape and depth, control styles and component themes, design tokens,
  accessible colour; build a light/dark mode app that remembers its settings.
category: Assignments
date_due:
  month: 2
  day: 22
  year: 2027
  hour: 2359
```

</details>

# Module 07: Styling and Themes

<center><img src="./images/progress-07.svg" width="600"></center>

**Practical application:** Light/dark mode application

> **Time:** 3–4 hours
> **You need:** Module 05 (components, `use_state`, `@ft.observable` models, context) and Module 06 (controlled inputs, validators). Until now, every example picked its colours one control at a time (`color=ft.Colors.GREY_700`). This module replaces that with a theme.

---

## Learning objectives

By the end of this module you can:

1. Explain why fixed colours break in dark mode, and use **colour roles** instead.
2. Build a whole **colour scheme** from one seed colour, and read its role pairs (`primary` / `on_primary`).
3. Switch between **light, dark and system** modes from a component, and tell which one is actually showing.
4. Use the **type scale** (`theme_style=`) and custom **fonts**.
5. Shape controls with corners, borders, shadows, gradients and clipping.
6. Style one control with `style=`, or **every** control of a kind with a component theme.
7. Collect design decisions into **design tokens** and styled components.
8. Check **contrast**, avoid relying on colour alone, and size tap targets.
9. **Remember** the user's appearance choices between runs.

---

## 1. Background

### 1.1 The dark-mode bug

Turn on dark mode in an app built with fixed colours and this happens:

```text
  bgcolor=ft.Colors.WHITE  +  text with no colour set
      light mode:  dark text on white      ✓
      dark mode:   WHITE text on white     ✗  (the theme's text colour flipped; the card didn't)

  color=ft.Colors.BLACK on the page
      dark mode:   black text on near-black ✗
```

A **fixed colour** (`ft.Colors.WHITE`, `"#1565C0"`) is the same in every theme. A **colour role** (`ft.Colors.SURFACE`, `ft.Colors.ON_SURFACE`) is a *job*, such as "the colour of text on a surface". The theme supplies a colour for each role, one for light and one for dark. Code that uses only roles is right in both modes, with no `if dark:` anywhere. [Example 01](#example-01-the-dark-mode-bug) shows the same card both ways.

The earlier modules used fixed greys for hint text (`ft.Colors.GREY_700`). From this module on, that's `ft.Colors.ON_SURFACE_VARIANT`.

### 1.2 One seed colour, a whole scheme

```python
page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
```

From one **seed colour**, Material 3 generates about 45 roles. Each comes in a light and a dark version, chosen so that text stays readable. The important families:

| Role (background)                    | Its partner (text/icons on it) | Use it for                                          |
| ------------------------------------ | ------------------------------ | --------------------------------------------------- |
| `PRIMARY`                            | `ON_PRIMARY`                   | The main action: filled buttons, the selected tab   |
| `PRIMARY_CONTAINER`                  | `ON_PRIMARY_CONTAINER`         | A softer highlight: avatars, selected chips, badges |
| `SECONDARY(_CONTAINER)`              | `ON_SECONDARY(_CONTAINER)`     | Less prominent accents: filter chips, tags          |
| `TERTIARY(_CONTAINER)`               | `ON_TERTIARY(_CONTAINER)`      | A contrasting accent, used sparingly                |
| `ERROR(_CONTAINER)`                  | `ON_ERROR(_CONTAINER)`         | Errors and destructive actions                      |
| `SURFACE`                            | `ON_SURFACE`                   | The page background, and normal text                |
| `SURFACE_CONTAINER_LOW` … `_HIGHEST` | `ON_SURFACE`                   | Cards and panels, from barely raised to most raised |
| (text only)                          | `ON_SURFACE_VARIANT`           | Secondary text: captions, hints, metadata           |
| `OUTLINE` / `OUTLINE_VARIANT`        | —                              | Borders: strong / subtle (dividers, card edges)     |

**Use them in pairs.** If the background is `X`, the text is `ON_X`. A `PRIMARY_CONTAINER` avatar gets `ON_PRIMARY_CONTAINER` initials. The scheme guarantees each pair is readable; mixing pairs (`ON_PRIMARY` text on a `SURFACE` card) has no such promise.

Two surprises you'll see in [Example 02](#example-02-the-colour-scheme):
- The seed isn't `primary`. It's a starting point, and the scheme picks a tone of it that works.
- Dark isn't light inverted. `primary` gets *lighter* in dark mode, and surfaces become dark greys, not black.

### 1.3 Light, dark and system

```python
page.theme = ft.Theme(color_scheme_seed=seed)        # used in light mode
page.dark_theme = ft.Theme(color_scheme_seed=seed)   # used in dark mode
page.theme_mode = ft.ThemeMode.SYSTEM                # LIGHT, DARK or SYSTEM
```

`SYSTEM` follows the device's setting, and changes live when the user changes it. The two themes usually share a seed; Flet builds the light and dark scheme from it.

**From a component**, keep the choice in state and copy it onto the page every time the component runs:

```python
@ft.component
def App():
    dark, set_dark = ft.use_state(False)
    ft.context.page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT
    ...
```

This is the only page property the examples set while rendering, and it's safe: the same state always copies the same value.

**Is the screen dark right now?** With `SYSTEM`, it depends on the device. `page.platform_brightness` says what the device is set to, and `page.on_platform_brightness_change` fires when that changes. [Example 07](#example-07-status-colours-and-accessibility) keeps the fact in an observable, so components re-render:

```python
is_dark = mode == "dark" or (mode == "system" and device.system_dark)
```

You need `is_dark` for your own **extended colours** (1.8). The theme's roles adapt by themselves.

### 1.4 Typography

Instead of `size=22, weight=BOLD`, name what the text *is*:

```python
ft.Text("Welcome back", theme_style=ft.TextThemeStyle.HEADLINE_SMALL)
```

| Group    | Sizes (L / M / S) | For                                       |
| -------- | ----------------- | ----------------------------------------- |
| Display  | 57 / 45 / 36      | Huge numbers, splash text                 |
| Headline | 32 / 28 / 24      | Screen titles                             |
| Title    | 22 / 16 / 14      | Card and section titles                   |
| Body     | 16 / 14 / 12      | Paragraphs, the text people actually read |
| Label    | 14 / 12 / 11      | Buttons, chips, captions                  |

A screen usually needs only three or four of these. **Hierarchy** means the important thing is biggest, and only one thing is shouting.

**Fonts.** Register a font once, by name, then use the name:

```python
page.fonts = {"Atkinson": "https://…/AtkinsonHyperlegible-Regular.ttf"}   # or an assets/ path
page.theme = ft.Theme(font_family="Atkinson")        # every text in the app
ft.Text("Just this one", font_family="Atkinson")     # one text
```

Until a font has loaded, Flet draws the default font, so the text may jump once. A URL needs the internet; Module 19 bundles fonts with the app. Use one or two families at most.

**Overriding one style** goes in the theme's `text_theme`:

```python
ft.Theme(text_theme=ft.TextTheme(
    headline_small=ft.TextStyle(font_family="Pacifico", color=ft.Colors.ON_SURFACE)))
```

> ⚠️ **Verified in Flet 1.1.4:** an overridden style without `color=` turns **black in dark mode**. Always give it one.

### 1.5 Shape and depth

```python
ft.Container(
    border_radius=16,                                   # round corners
    border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT), # an edge
    shadow=ft.BoxShadow(blur_radius=12, offset=ft.Offset(0, 4),
                        color=ft.Colors.with_opacity(0.3, ft.Colors.SHADOW)),
    gradient=ft.LinearGradient(colors=[ft.Colors.PRIMARY, ft.Colors.TERTIARY]),
    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,           # children obey the corners
)
```

- `border_radius` rounds the Container's own background and border, **not its children**. A coloured strip inside pokes out of the corners until you add `clip_behavior`.
- Shadows nearly vanish on dark surfaces. In dark mode, depth comes from **lighter surfaces** (`SURFACE_CONTAINER_HIGH`) more than from shadows.
- A border *or* a shadow is usually enough. Both at once looks fussy.

### 1.6 Styling controls: one, or all of a kind

**One control:** `style=ft.ButtonStyle(...)`. Most settings take a single value or a dict **by state**:

```python
ft.ButtonStyle(
    bgcolor={ft.ControlState.PRESSED: ft.Colors.ERROR,
             ft.ControlState.HOVERED: ft.Colors.TERTIARY,
             ft.ControlState.DEFAULT: ft.Colors.PRIMARY},   # everything else
    shape=ft.RoundedRectangleBorder(radius=8),
)
```

List the more specific state first: while you press a button with a mouse, it's hovered too.

**Every control of a kind:** put the style in the theme, and the controls need no `style=` at all.

| Theme setting                                                                                                 | Styles                                                                                   |
| ------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| `filled_button_theme=ft.FilledButtonTheme(style=ft.ButtonStyle(...))`                                         | every `FilledButton` (also `outlined_button_theme`, `text_button_theme`, `button_theme`) |
| `input_decoration_theme=ft.InputDecorationTheme(filled=True, border=ft.OutlineInputBorder(border_radius=24))` | every TextField and Dropdown                                                             |
| `card_theme=ft.CardTheme(shape=…, elevation=…, color=…)`                                                      | every `Card`                                                                             |
| `chip_theme`, `checkbox_theme`, `switch_theme`, …                                                             | about 40 more                                                                            |

**Theme first; `style=` only for the one control that really is different**, such as a red "Delete".

### 1.7 Design tokens

A **design token** is a named design decision: "medium spacing is 16", "cards have 16-pixel corners". Screens use the *name* (`t.space_m`), never the number.

```text
  tokens.py          styled components                  screens
  space_m = 16  ──▶  Surface: padding=t.space_m    ──▶  StudyScreen: Surface(...), Pill(...)
  radius_card=16     Pill:    radius=t.radius_small      (no numbers, no colours)
  seed = "#00897B"   (they read tokens from context)
```

Change a token and every screen follows. Swap the whole set and the app changes character, as in [Example 06](#example-06-design-tokens-and-styled-components). Tokens also stop drift: with five spacings to choose from, nobody uses 13 here and 15 there.

### 1.8 Accessible colour

**Contrast.** How readable text is depends on the *contrast ratio* between its colour and its background:

```text
  ratio = (L_lighter + 0.05) / (L_darker + 0.05)        L = relative luminance, 0 (black) to 1 (white)
  1 : 1  invisible        4.5 : 1  WCAG AA for normal text        21 : 1  black on white
```

| WCAG level            | Normal text | Large text (24 px+, or 19 px+ bold) |
| --------------------- | ----------- | ----------------------------------- |
| AA (the usual target) | 4.5 : 1     | 3 : 1                               |
| AAA                   | 7 : 1       | 4.5 : 1                             |

Relative luminance weights green most and blue least, because that's how eyes work. You'll implement it in the exercise. The scheme's role pairs are built to pass; **your own colours are your job.**

**Extended colours.** Material has `error`, but no "success", "warning" or "info". Pick each one yourself, in a light **and** a dark version, and check both. Example 07's pairs:

| Status  | Light (bg / text)     | Ratio | Dark (bg / text)      | Ratio |
| ------- | --------------------- | ----- | --------------------- | ----- |
| Passing | `#E6F4EA` / `#1E6B34` | 5.8   | `#16341F` / `#8FD9A3` | 8.2   |
| Flaky   | `#FFF4D6` / `#7A5200` | 6.3   | `#3D2E05` / `#F5C451` | 8.1   |
| Failing | `#FDE7E7` / `#A8201A` | 6.2   | `#4A1513` / `#F5A3A0` | 7.6   |
| Running | `#E3EEFD` / `#1D4F91` | 6.9   | `#13294A` / `#9DC2F5` | 7.9   |

**Don't rely on colour alone.** About 1 in 12 men and 1 in 200 women have some colour-vision deficiency, and bright sun washes colour out. Say it with an icon and a word as well: ✓ Passing, ✗ Failing.

**Tap targets.** Material's guideline is 48 × 48 for anything you tap; WCAG 2.2's minimum is 24 × 24. `IconButton` pads its icon out to 48, while an `Icon` with `on_click` is only as big as the icon.

**Fonts and size.** Some fonts are designed for readability (Atkinson Hyperlegible was made for low-vision readers). Body text below 14 is hard work on a phone.

### 1.9 Remembering the choice

A theme setting the app forgets on restart is annoying. `ft.SharedPreferences` stores small values (str, int, float, bool, list of str) on the device:

```python
async def main(page):
    prefs = ft.SharedPreferences()
    mode = await prefs.get("daily_habits.mode")        # None if never saved
    ...
    await prefs.set("daily_habits.mode", "dark")       # in a handler
```

- **Load before the first render**, in `main`, so the app never flashes the wrong theme.
- **Never trust what you load.** It may be missing, or written by an older version of the app. Check it against the allowed values and fall back to the default.
- **Prefix your keys**, so two apps (or two examples) don't overwrite each other.

On the web, preferences live in the browser's storage. Module 14 covers storing real data (SQLite).

### 1.10 New tools in this module

| Tool                                                                                                  | What it's for                                             |
| ----------------------------------------------------------------------------------------------------- | --------------------------------------------------------- |
| `page.theme`, `page.dark_theme`, `page.theme_mode`                                                    | The app's themes, and which one shows                     |
| `ft.Theme(color_scheme_seed=…, font_family=…, text_theme=…)`                                          | A theme from a seed, with a font and text style overrides |
| `ft.Colors.PRIMARY`, `ON_SURFACE`, `SURFACE_CONTAINER_LOW`, …                                         | Colour **roles**, resolved by the nearest theme           |
| `ft.Container(theme=…, dark_theme=…, theme_mode=…)`                                                   | A **local** theme for one part of the screen              |
| `page.platform_brightness`, `page.on_platform_brightness_change`                                      | What the device is set to, and when it changes            |
| `ft.Text(theme_style=ft.TextThemeStyle.TITLE_LARGE)`                                                  | A named style from the type scale                         |
| `page.fonts = {"Name": url_or_asset}`                                                                 | Register a font                                           |
| `border_radius`, `border`, `shadow=ft.BoxShadow(…)`, `gradient=ft.LinearGradient(…)`, `clip_behavior` | Shape and depth                                           |
| `style=ft.ButtonStyle(bgcolor={ft.ControlState.HOVERED: …})`                                          | Style one button, by state                                |
| `filled_button_theme`, `input_decoration_theme`, `card_theme`, …                                      | Style every control of a kind                             |
| `ft.SegmentedButton(selected=[…], segments=[ft.Segment(…)])`                                          | Pick one of a few options (`e.control.selected[0]`)       |
| `ft.SharedPreferences()` with `await .get(key)` / `await .set(key, value)`                            | Remember small settings                                   |

---

## 2. The examples

Run each from this module's folder with the venv active, e.g. `flet run examples/01_fixed_vs_roles.py`. Examples 03, 04, 06 and 08 load fonts from Google Fonts, so they need the internet; without it they fall back to the default font.

| #   | File                                                                   | Topic                                                                       |
| --- | ---------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| 01  | [`examples/01_fixed_vs_roles.py`](examples/01_fixed_vs_roles.py)       | The dark-mode bug: fixed colours vs roles, side by side                     |
| 02  | [`examples/02_color_scheme.py`](examples/02_color_scheme.py)           | One seed → every role, in light and dark at once                            |
| 03  | [`examples/03_typography.py`](examples/03_typography.py)               | The type scale, custom fonts, overriding headings                           |
| 04  | [`examples/04_shape_and_depth.py`](examples/04_shape_and_depth.py)     | A card builder: corners, border, shadow, gradient, clipping, with live code |
| 05  | [`examples/05_control_styles.py`](examples/05_control_styles.py)       | `style=` by state, button shapes, and component themes                      |
| —   | [`examples/tokens.py`](examples/tokens.py)                             | Three sets of design tokens (`python examples/tokens.py` checks them)       |
| 06  | [`examples/06_design_tokens.py`](examples/06_design_tokens.py)         | Styled components that read tokens from context                             |
| 07  | [`examples/07_status_and_access.py`](examples/07_status_and_access.py) | Extended status colours, greyscale test, tap targets, `is_dark`             |
| 08  | [`examples/08_light_dark_app.py`](examples/08_light_dark_app.py)       | **Daily Habits**: a light/dark app that remembers its look                  |

---

### Example 01: The dark-mode bug

Two copies of a profile card. Flip the switch: the **Before** card, built with fixed colours, breaks in three numbered places. The **After** card, built with roles, is right in both modes.

- Read `BeforeCard` and `AfterCard` side by side. They differ only in their colour arguments.
- Notice bug 1: the name has **no** colour, which is fine on its own. The bug is the white card underneath it, which doesn't change.
- `App` shows the pattern from 1.3: `dark` in state, copied onto `page.theme_mode` on every run.

---

### Example 02: The colour scheme

Pick a seed (or type a hex colour) and see every role, in a light column and a dark column. Each swatch's text uses that role's `ON_` partner.

- Compare the **seed** swatch with **primary (generated)** above the columns: they're related, not equal.
- Try Amber or Grey: even awkward seeds give a usable, readable scheme.
- Each column is a `Container` with its own `theme`, `dark_theme` and `theme_mode`: a **local theme**.

> ⚠️ Inside a local-theme Container, a plain `ft.Text` keeps the **page's** text colour (verified in 1.1.4). Text in there needs an explicit role, such as `color=ft.Colors.ON_SURFACE`.

---

### Example 03: Typography

A sample article card, a text field, and all 15 styles of the type scale.

- **Font** (Default / Atkinson / Crimson) changes one setting, `ft.Theme(font_family=…)`, and *every* text follows, including the button and the text field.
- **Fancy headings** overrides only the headline and title styles in `text_theme`. Turn on Dark too: the headings stay readable because the override sets `color=ft.Colors.ON_SURFACE`. Delete that and look again.
- `SampleCard` contains no sizes or weights, only style names.

---

### Example 04: Shape and depth

A card builder: sliders for corner radius, border, shadow and padding; switches for clip, gradient and dark mode. Under the card is the code that makes it, updated live.

- **Clip off + radius 40:** the banner's square corners poke out.
- **Shadow up, then Dark:** the shadow nearly disappears.
- The code panel uses a monospace font registered from Google Fonts: `font_family="monospace"` had no effect on the web build in our tests.

---

### Example 05: Styling controls

**Part 1:** a button with a different colour for hovered and pressed, five button shapes, and a red Delete button (the "one control that's different").

**Part 2:** switch between **Default**, **Rounded** and **Sharp**. Read `FormPreview`: its fields, chips, checkbox, card and buttons have no `style=` at all. Everything changes because `rounded_theme()` and `sharp_theme()` set component themes.

---

### Example 06: Design tokens and styled components

A student dashboard built from five styled components (`Surface`, `SectionTitle`, `Pill`, `StatTile`, `TaskRow`). Switch **Calm / Compact / Playful**:

- Spacing, corners, borders vs shadows, colour and font all change.
- `StudyScreen` didn't change: it has no numbers and no colours, only components.
- Tick a task first: it stays ticked across the switch, because state lives in the components, not in the tokens.
- Tokens reach the components through `TokensContext` (Module 05, Example 08).

`tokens.py` is plain Python with a small `check()` that a token set is consistent: `python examples/tokens.py`.

---

### Example 07: Status colours and accessibility

- **Light / System / Dark:** the line under the buttons shows which mode is *actually* showing. Pick System, then change your computer's appearance setting.
- **Greyscale:** the colour-only list on the left becomes guesswork; the icon + word list on the right still reads. Status colours are extended colours with light and dark versions (table in 1.8), chosen with `is_dark`.
- **Show tap areas:** red outlines show how small the bare icons' targets are next to `IconButton`'s 48 × 48.

---

### Example 08: Daily Habits (practical application)

A habit tracker with two tabs. **Today** has a progress ring, habit cards (tap the circle to mark a habit done) and an Add box. **Appearance** has theme mode, accent colour, font and corner style, plus a light/dark preview. The sun/moon button in the app bar is a shortcut between light and dark.

```text
  async main():  prefs.get(...)  ──▶  Settings.from_prefs()  ──▶  page.render_views(App, settings, prefs)
                 platform_brightness ──▶ settings.system_dark (kept up to date)

  App:  settings ──▶ page.theme / dark_theme / theme_mode
        SettingsContext(settings) ──▶ cards read settings.radius and settings.is_dark
        change(**choices): set fields (observable: everything re-renders), then save to prefs
```

- `Settings` holds the rules: `from_prefs()` (never trusts saved data), `to_prefs()`, `is_dark`, `radius`, `theme()`. See them without a screen: `python examples/08_light_dark_app.py --demo`.
- Corner style is a **token the user controls**. It reaches cards through context and buttons/fields through component themes in `theme()`.
- A finished habit turns green: an extended colour with a light and a dark version. It deliberately does *not* follow the accent colour, because green means "done" whichever accent you pick.
- `HabitCard` gets its habit as a prop (Module 06's `StopIteration` lesson) and is keyed by id.

**Try:**
1. Choose Dark, Berry, Serif, Round. Close the app and run it again: it looks the same. (The habits reset; saving those is Module 14.)
2. Choose System and change your computer's appearance setting. The app and the "device is set to…" line follow.
3. Add a seventh accent colour. Only `ACCENTS` changes.
4. Add a "Text size" setting (Normal / Large) that sets `text_theme` sizes. Remember 1.4's warning about colour.

---

## 3. Common mistakes

| Symptom                                          | Cause                                                                                       | Fix                                                                                       |
| ------------------------------------------------ | ------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| Text vanishes in dark mode                       | Fixed background (`WHITE`) with theme text, or fixed text (`BLACK`) on the theme background | Roles for both: `SURFACE_CONTAINER_LOW` + `ON_SURFACE`                                    |
| Hint text is too dark (or too light) in one mode | `ft.Colors.GREY_700`                                                                        | `ft.Colors.ON_SURFACE_VARIANT`                                                            |
| Text on a coloured box is hard to read           | Mismatched pair (`ON_PRIMARY` on `SURFACE`)                                                 | Match the pair: `X` with `ON_X`                                                           |
| Overridden headline is black in dark mode        | `text_theme` style without a colour                                                         | `ft.TextStyle(..., color=ft.Colors.ON_SURFACE)`                                           |
| Text inside a local dark Container is dark       | Plain `Text` keeps the page's text colour                                                   | Give it `color=ft.Colors.ON_SURFACE`                                                      |
| The seed colour doesn't appear exactly           | The seed only *generates* the scheme                                                        | That's intended; for an exact brand colour, use it as content (like the exercise's badge) |
| A child pokes out of rounded corners             | `border_radius` doesn't clip children                                                       | `clip_behavior=ft.ClipBehavior.ANTI_ALIAS`                                                |
| App flashes light, then turns dark               | Saved theme loaded *after* the first render                                                 | `await prefs.get(...)` in `main`, before `render`                                         |
| App crashes or misbehaves after an update        | Trusting a saved value (`"Comic Sans"`)                                                     | Check against allowed values; fall back to the default                                    |
| A Chip looks greyed out                          | A Chip with no handler is drawn as disabled                                                 | Give it `on_select` (or `on_click`)                                                       |
| A custom font doesn't show                       | Not in `page.fonts`, wrong name, or no internet for a URL                                   | Register it; the name in `font_family` must match the key                                 |
| Status shown only by a coloured dot              | Relies on colour alone                                                                      | Add an icon and a word                                                                    |

---

## 4. Exercise: Badge maker

**Goal:** a name-badge maker for a conference. The user picks the badge colour; the app picks a **readable** text colour and reports how readable it is.

```text
  ┌──────────────────────────────┐
  │      PyCon Prairie 2027      │   ← strip: mix(background, text, 0.2)
  │                              │
  │        Ada Lovelace          │   ← text colour: best_text_color(background)
  │          SPEAKER             │
  └──────────────────────────────┘
  Contrast 5.7 : 1   ✓ Text AA   ✓ Large AAA
  Badge colour  ● ● ● ● ● ● ● ●   [ Hex colour ]
  Text colour   ( Auto | Black | White )                 app bar: ☀ / ☾ / Ⓐ
```

Start from [`exercise/badge_maker.py`](exercise/badge_maker.py). It **runs as it is**, with red TODO labels.

Two kinds of colour live in this app, and telling them apart is part of the exercise:
- The **badge's** colours are **content**: the user chose them, and the badge gets printed. They must not change in dark mode, so fixed hex values are right.
- **Everything else** uses **roles only**. No `ft.Colors.RED` or `"#…"` outside the badge.

### Part A: Colour maths, without a screen

| TODO | What                                                                                                                              |
| ---- | --------------------------------------------------------------------------------------------------------------------------------- |
| A1   | `parse_hex(text)`: `"#1E88E5"` → `(30, 136, 229)`; also `"1e88e5"` and the short form `"#ABC"`; anything else raises `ValueError` |
| A2   | `to_hex(rgb)`: back to `"#1E88E5"`, rounding and keeping channels within 0–255                                                    |
| A3   | `mix(a, b, amount)`: blend two colours (0 → a, 1 → b)                                                                             |
| A4   | `relative_luminance(color)`: the WCAG formula in the docstring                                                                    |
| A5   | `contrast_ratio(a, b)`: 1 to 21, order doesn't matter                                                                             |
| A6   | `grade(ratio, large=False)`: `"AAA"`, `"AA"` or `"Fail"` (table in 1.8)                                                           |
| A7   | `best_text_color(background)`: black or white, whichever contrasts more                                                           |

```bash
python exercise/badge_maker.py --test
```

All 10 checks must **PASS** before Part B.

### Part B: The app

```bash
flet run exercise/badge_maker.py
```

| TODO | What                                                             | Skills                                                       |
| ---- | ---------------------------------------------------------------- | ------------------------------------------------------------ |
| B1   | `BadgePreview()`: the badge, with a clipped top strip            | content colours, `mix()`, `clip_behavior` (Example 04)       |
| B2   | `ContrastReport()`: the ratio and two grade chips                | `contrast_ratio()`, `grade()`, not colour alone (Example 07) |
| B3   | `ColorPicker()`: swatches plus a validated hex field             | Module 06 controlled input + `parse_hex()` as the validator  |
| B4   | `TextColorPicker()`: Auto / Black / White                        | `SegmentedButton` (Examples 03, 08)                          |
| B5   | `ThemeModeButton(mode, on_change)`: cycles light → dark → system | theme modes (1.3)                                            |

The `Badge` model, `chip()`, `NameAndRole`, `Section` and `App` are provided. Read them first.

### What to submit

1. `badge_maker.py`
2. The output of `python exercise/badge_maker.py --test` (10/10)
3. Three screenshots: the default badge in light mode, the same badge in dark mode, and white text on the yellow swatch (failing)
4. Short answers:
   - **a.** Many apps put white text on `#1E88E5`, but your `best_text_color()` picks black. What are the two contrast ratios, and what does that say about choosing text colour by eye?
   - **b.** The badge keeps its colours in dark mode, while the rest of the app changes. Why is that right for the badge and wrong for the app bar?
   - **c.** Your contrast chips use an icon and a word, not only colour. Who does that help?

### Grading checklist

- [ ] `--test` passes 10/10
- [ ] Auto text colour is always the readable one; Black/White override it
- [ ] The report updates with every change, and Fail shows on white-on-yellow
- [ ] Swatches and a valid hex both change the badge; a bad hex shows the message and leaves the badge alone
- [ ] The theme button cycles light → dark → system, with a matching icon and tooltip
- [ ] In dark mode the app is fully readable and the badge is unchanged
- [ ] No fixed colours in your Part B code outside `BadgePreview` (search it for `"#` and for `ft.Colors.` followed by a colour name like `RED`)
- [ ] Written answers

**Stretch (optional):**
- **Suggest a fix:** when the grade is Fail, offer a darker or lighter version of the badge colour that passes, using `mix()` with black or white in steps.
- **Remember the badge** with `SharedPreferences` (Example 08), and load it in `main`.
- **Role colours:** give each role a default badge colour, applied when the role changes but not when the user has picked a colour themselves.

---

## 5. Review questions

1. What's the difference between a fixed colour and a colour role? Give an example of each.
2. A card uses `bgcolor=ft.Colors.PRIMARY_CONTAINER`. Which colour should its text use, and why?
3. Why isn't the seed colour the same as `primary`?
4. `ThemeMode.SYSTEM` is selected. How can the app find out whether the screen is dark right now?
5. Name the five groups of the type scale and say what each is for.
6. Why does a coloured strip poke out of a rounded Container, and how do you fix it?
7. When would you use `style=` on one button rather than `filled_button_theme`?
8. What problem do design tokens solve? Why are Example 06's tokens a *frozen* dataclass?
9. What contrast ratio does WCAG AA require for normal text? For large text?
10. Example 08 loads saved settings in `main`, not in a component, and checks every value it loads. Give one reason for each.

---

## 6. Key terms

| Term                   | Meaning                                                                                |
| ---------------------- | -------------------------------------------------------------------------------------- |
| **Theme**              | The app-wide set of design decisions Flet applies to controls: colours, fonts, shapes  |
| **Theme mode**         | Which theme shows: light, dark, or whatever the system says                            |
| **Seed colour**        | The single colour Material 3 builds a whole scheme from                                |
| **Colour scheme**      | The generated set of colour roles, in a light and a dark version                       |
| **Colour role**        | A colour named by its job (`ON_SURFACE`), resolved by the current theme                |
| **On- colour**         | The role for text and icons drawn on another role (`ON_PRIMARY` on `PRIMARY`)          |
| **Fixed colour**       | A colour that's the same in every theme (`ft.Colors.WHITE`, `"#1565C0"`)               |
| **Extended colour**    | An app's own colour (success, warning…) with a light and a dark version                |
| **Local theme**        | A theme applied to one Container and its children                                      |
| **Type scale**         | Material's 15 named text styles, from Display Large to Label Small                     |
| **Component theme**    | Theme settings that style every control of one kind                                    |
| **Design token**       | A named design decision (spacing, radius, colour) used instead of a raw value          |
| **Contrast ratio**     | How different two colours' brightness is, from 1 : 1 to 21 : 1                         |
| **Relative luminance** | How bright a colour looks to the eye, from 0 to 1                                      |
| **WCAG**               | Web Content Accessibility Guidelines, the standard for accessible contrast and targets |
| **Tap target**         | The area that responds to a tap; at least 48 × 48 in Material                          |

---

## 7. Completion checklist

- [ ] Saw Example 01's Before card break in dark mode, and can explain all three bugs
- [ ] Found a seed in Example 02 whose `primary` looks clearly different from the seed
- [ ] Removed the `color=` from Example 03's heading override and saw the bug
- [ ] Made the banner poke out of the corners in Example 04
- [ ] Read Example 05's `FormPreview` and confirmed it has no styles of its own
- [ ] Ran `python examples/tokens.py` and switched all three token sets in Example 06
- [ ] Tried System mode in Example 07 or 08 and changed the computer's setting
- [ ] Restarted Example 08 and saw it remember its look; ran `--demo`
- [ ] Exercise submitted

**Next:** [Module 08: Responsive design](../T08-Responsive-Design/). The app looks right in light and dark; next it has to look right on a phone, a tablet and a desktop window.

## References

- [Flet: Theming](https://docs.flet.dev/cookbook/theming/)
- [Flet: `Theme`](https://docs.flet.dev/types/theme/)
- [Flet: `SharedPreferences`](https://docs.flet.dev/services/sharedpreferences/)
- [Material Design 3: Color roles](https://m3.material.io/styles/color/roles)
- [Material Design 3: Typography](https://m3.material.io/styles/typography/type-scale-tokens)
- [Material Design 3: Accessibility designing](https://m3.material.io/foundations/designing/structure)
- [W3C: Understanding WCAG 2.2 contrast (minimum)](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)
- [W3C: Understanding WCAG 2.2 target size (minimum)](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)
- [W3C: WCAG 2.2 (the definition of relative luminance is in the glossary)](https://www.w3.org/TR/WCAG22/)
- [Colour Blind Awareness: About colour blindness](https://www.colourblindawareness.org/colour-blindness/)
- [Google Fonts: Atkinson Hyperlegible](https://fonts.google.com/specimen/Atkinson+Hyperlegible)
