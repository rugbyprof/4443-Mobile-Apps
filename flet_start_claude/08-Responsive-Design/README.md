<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: M08
name: M08
title: Responsive Design
description: Logical pixels and size classes, ResponsiveRow and its screen-width trap, adaptive navigation (bar, rail, extended rail), list/detail layouts, components that measure themselves, readable widths, orientation and safe areas; build a dashboard that works on a phone and a tablet.
category: Modules
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Module 08: Responsive Design

<center><img src="./images/progress-08.svg" width="600"></center>

**Practical application:** Phone and tablet dashboard

> **Time:** 3–4 hours
> **You need:** Module 03 (Row, Column, Container, `expand`, SafeArea), Module 05 (components, `use_state`, observables, lifting state) and Module 07 (colour roles). Until now every example opened in a 393 × 852 phone-sized window. This module makes apps that work in a window of any size.

---

## Learning objectives

By the end of this module you can:

1. Explain **logical** and **physical** pixels, and why layouts use logical ones.
2. Track the window size in an observable and sort it into **size classes**.
3. Lay out a 12-column grid with **ResponsiveRow**, and explain why its breakpoints follow the **screen**, not the row.
4. Tell **responsive** layouts (the same things, re-flowed) from **adaptive** ones (different controls per size).
5. Switch between a **NavigationBar**, a **NavigationRail** and an extended rail without losing state.
6. Build a **list/detail** layout that shows one pane on a phone and both on a tablet.
7. Write a component that **measures itself** with `on_size_change` and picks its own layout.
8. Keep text **readable** on wide screens, and handle **orientation** and the **safe area**.
9. Test an app at phone, tablet and desktop sizes without owning all three.

---

## 1. Background

### 1.1 One app, many windows

The same Flet app can open on a 360-wide phone, a 1180-wide tablet held sideways, and a laptop window the user keeps dragging narrower. Flet doesn't rearrange anything for you: a Row of four cards is four cards side by side, whether that's 1200 pixels or 360.

```text
  phone 393 wide                 tablet 1180 wide
  ┌─────────┐                    ┌──────────────────────────────────────┐
  │ a b c d │ ← squashed         │  a        b        c        d        │ ← fine
  └─────────┘                    └──────────────────────────────────────┘
```

Responsive design means deciding, on purpose, what the app looks like at **every** width, and then making it happen in code.

### 1.2 Logical and physical pixels

A modern phone screen might be 1179 dots across. Flet doesn't lay out in those **physical pixels**. It uses **logical pixels**, and the device reports how many physical dots make one logical pixel: the **device pixel ratio**.

```text
  physical width   pixel ratio   logical width
       1179      ÷     3.0     =     393        an iPhone-sized phone
       1080      ÷     2.75    ≈     393        an Android phone
       1280      ÷     1.0     =    1280        a laptop window
```

Two phones with very different screens are about the same size in your hand, and both are about 393 logical pixels wide. **Always think in logical pixels.** Every width in this module (600, 840, `max_width=520`) is logical.

### 1.3 Knowing the size: `page.on_resize` and an observable

A component re-renders when its state or an observable it reads changes. The window size is neither, so a component on its own never hears about a resize. The page does:

| Where                    | What it gives                                                                  |
| ------------------------ | ------------------------------------------------------------------------------ |
| `page.width`, `page.height` | The size now. Already set when `main` runs                                  |
| `page.on_resize`         | An event with `e.width` and `e.height`, every time the window changes size      |
| `page.media`             | `orientation`, `device_pixel_ratio`, `padding` (the safe area)                  |
| `page.on_media_change`   | Fires when any of those change (rotation, for example)                          |

This module uses the same pattern as Module 07's dark mode: an **observable** that `main` keeps up to date, passed into `App`. It's in [`examples/screen.py`](examples/screen.py), shared by every example:

```python
@ft.observable
@dataclass
class Screen:
    width: float = 393
    height: float = 852
    portrait: bool = True
    ...
    @property
    def size_class(self) -> str: ...

def watch_screen(page) -> Screen:
    screen = Screen()
    screen.width, screen.height = page.width, page.height
    page.on_resize = lambda e: ...   # copies e.width, e.height onto screen
    return screen

def main(page):
    page.render(App, watch_screen(page))   # App re-renders on every resize
```

### 1.4 Size classes: decide by width, not by device

Don't write `if is_tablet:`. A tablet in split screen is phone-width, and a phone held sideways is wider than a small tablet. Decide by **width ranges** instead. Material Design and Android call them **window size classes**:

```text
  0          600         840                1200
  │ compact  │  medium   │    expanded      │   large ...
  │ phones   │ big phone │ tablet sideways, │ desktop,
  │ upright  │ sideways, │ small laptop     │ big tablet
  │          │ small tab │ window           │
```

Every layout decision in this module is "which size class are we in?", so there are only four cases to design and test. (Material also defines extra-large from 1600; this course stops at large.)

### 1.5 ResponsiveRow: a 12-column grid

`ft.ResponsiveRow` divides its width into 12 columns. Each child says how many it takes, per **breakpoint**:

```python
ft.ResponsiveRow([
    ft.Container(..., col={"xs": 12, "sm": 6, "md": 4}),
    ...
])
```

| Breakpoint | From  | `col={"xs": 12, "sm": 6, "md": 4}` gives |
| ---------- | ----- | ---------------------------------------- |
| `xs`       | 0     | 12 of 12: full width                     |
| `sm`       | 576   | 6: half                                  |
| `md`       | 768   | 4: a third                               |
| `lg`       | 992   | 4 (carried up from `md`)                 |
| `xl`       | 1200  | 4                                        |
| `xxl`      | 1400  | 4                                        |

A breakpoint you leave out keeps the value from the one below. Children that don't fit on a line wrap onto the next, like words.

These breakpoints are **not** the size classes from 1.4. They're a separate system, borrowed from web frameworks. You can make them match with `breakpoints={"sm": 600, "md": 840, ...}`, or just know which one you're using.

### 1.6 The screen-width trap

> **Verified in Flet 1.1.4:** ResponsiveRow picks its breakpoint from the **screen's** width, not its own.

Put a ResponsiveRow in a 260-wide sidebar on a 1300-wide window and it uses `xl`: its cards go six to a line and get squashed into 40-pixel slivers. ResponsiveRow is right for rows that span (nearly) the full width, like the summary tiles in Example 07. For a component that must fit wherever it's placed, use one of these instead:

- **`ft.Row(wrap=True)`** with fixed-width children. Wrapping uses the space the Row really has.
- **Measure the component** (1.9) and choose from its own width.

### 1.7 Responsive and adaptive

| Responsive                                   | Adaptive                                                  |
| -------------------------------------------- | --------------------------------------------------------- |
| The same controls, resized and re-flowed     | **Different** controls for different sizes                |
| Cards go 1, 2, then 4 to a line              | A bottom bar on phones, a side rail on tablets            |
| ResponsiveRow, `Row(wrap=True)`, `expand`    | `if screen.size_class == "compact": ... else: ...`        |

Real apps use both. Navigation is the classic adaptive case:

```text
  compact (< 600)          medium (600+)              expanded (840+)
  ┌──────────────┐         ┌───┬──────────────┐       ┌──────────┬───────────┐
  │              │         │ ▣ │              │       │ ▣ Inbox  │           │
  │   content    │         │ ▢ │   content    │       │ ▢ Diary  │  content  │
  │              │         │ ▢ │              │       │ ▢ Notes  │           │
  ├──────────────┤         │   │              │       │          │           │
  │  ▣   ▢   ▢   │         └───┴──────────────┘       └──────────┴───────────┘
  └──────────────┘         NavigationRail              rail, extended=True
  NavigationBar
```

On a phone, a bottom bar is where the thumb is. On a wide, short screen, a bottom bar wastes height, so the destinations move to a rail down the side, and once there's room, the rail shows its labels beside the icons.

### 1.8 Changing the layout loses state, unless you plan for it

Module 05 said Flet matches components by their **position** in the tree. An adaptive layout moves things:

```text
  compact:  View ─ NotesScreen                     (NotesScreen is child 0 of the View)
  medium:   View ─ Row ─┬─ NavigationRail
                        ├─ VerticalDivider
                        └─ NotesScreen             (now child 2 of a Row)
```

A new position looks like a new component, so `NotesScreen` starts again with **fresh state**. Anything typed into it is gone. `key=` doesn't help: keys only tell apart children of the **same** parent.

Two fixes, both verified:

1. **Lift the state** above the layout switch. The screens receive values and callbacks; the state lives in `App`, which never moves. Every example in this module does this.
2. **Keep the tree the same shape.** Always build the Row with the rail in it, and hide the rail on phones with `visible=False`. Nothing moves, so nothing is lost.

### 1.9 List and detail

The most common adaptive layout: a list of things, and the details of the one you picked.

```text
  compact                 medium and wider
  ┌──────────┐            ┌──────────┬────────────────┐
  │ list     │   tap      │ list     │ detail of the  │
  │          │  ──────▶   │ (picked  │ picked item    │
  └──────────┘            │  is lit) │                │
  ┌──────────┐            └──────────┴────────────────┘
  │ ← detail │
  └──────────┘
```

Both layouts **derive** from one piece of state, `selected`:

| Size     | `selected is None`   | `selected = "C"`             |
| -------- | -------------------- | ---------------------------- |
| compact  | the list             | C's detail, with a back arrow |
| wider    | list + empty detail  | list (C lit) + C's detail    |

There's no separate "which screen am I on" state to keep in step. Pick an item on a tablet, narrow the window, and you're on that item's detail, because `selected` didn't change.

### 1.10 Components that measure themselves

Sometimes the question isn't "how big is the screen?" but "how big am **I**?" A chart in a narrow side pane has less room than the same chart full width, on the same screen. A Container can report its own size:

```python
@ft.component
def WeatherCard(weather):
    width, set_width = ft.use_state(0)
    return ft.Container(
        on_size_change=lambda e: set_width(round(e.width)),
        content=tiny(weather) if width < 220 else stacked(weather) if width < 440 else wide(weather),
    )
```

Three rules:

- **Measure a box whose width comes from its parent**: `expand=True`, a fixed `width`, or a Column with `horizontal_alignment=STRETCH`. If the box's width came from its **content**, a new layout could change the width, which changes the layout again, forever. (The exercise hits a quiet version of this: see 3, Common mistakes.)
- **The first render comes before the first measurement**, with width 0. Give that frame a sensible small layout.
- **Round the width.** `use_state`'s setter skips equal values, so rounding stops tiny sub-pixel changes from re-rendering.

### 1.11 Wide screens: don't just stretch

An app that only stretches looks fine on a phone and silly on a laptop.

- **Line length.** Comfortable reading is about **45–75 characters** per line. At 16 pixels, Roboto averages about 7 pixels a character, so `max_width=520` gives about 74.
- **The `max_width` trap.** `max_width` does nothing if the parent forces the child to full width (inside `expand=True`, or a STRETCH Column). Put the limited box in an aligned Container, which lets its child be narrower:

  ```python
  ft.Container(alignment=ft.Alignment.TOP_CENTER,
               content=ft.Container(max_width=520, content=article))
  ```

- **Use the space.** On expanded screens, add a second pane (contents, a list, a panel of alerts) instead of making the first one wider.

### 1.12 Orientation and the safe area

A phone held sideways is wide but **short**: 852 × 393. It may reach "medium" or even "expanded" by width, but a 180-high picture above the text would leave almost no room to read. Check `screen.portrait` and the height too, not only the width.

Phones also have a **notch** at the top and a **gesture bar** at the bottom. `page.media.padding` reports how much space they take, and `ft.SafeArea` (Module 03) keeps content out from under them. On a desktop the padding is 0.

### 1.13 Testing at many sizes

You don't need a drawer full of devices:

| How                                                  | Good for                                                       |
| ---------------------------------------------------- | -------------------------------------------------------------- |
| Drag the edge of the desktop window (`flet run`)     | Watching layouts change as you cross 600, 840, 1200            |
| `flet run --web`, then the browser's **device toolbar** (developer tools) | Exact sizes: 360 × 640, 820 × 1180, rotate with one click |
| The examples' app bars show the width and size class | Knowing which case you're looking at                           |
| A real phone (Module 19)                             | Touch, the notch, rotation, the keyboard covering fields       |

Test at least: **360** (small phone), **393 × 852** (phone), **852 × 393** (phone sideways), **820 × 1180** (tablet upright), **1180 × 820** (tablet sideways) and **1280+** (desktop).

### 1.14 New tools in this module

| Tool                                                                    | What it's for                                                 |
| ----------------------------------------------------------------------- | ------------------------------------------------------------- |
| `page.width`, `page.height`, `page.on_resize`                           | The window size, and when it changes                          |
| `page.media` (`orientation`, `device_pixel_ratio`, `padding`), `page.on_media_change` | Rotation, pixel ratio and the safe area          |
| `ft.ResponsiveRow(controls, breakpoints=…)` with `col={"xs": 12, …}`    | A 12-column grid (breakpoints follow the **screen**)          |
| `ft.Row(wrap=True, run_spacing=…)`                                      | Wrapping based on the Row's own width                         |
| `ft.NavigationBar`, `ft.NavigationRail(extended=…, label_type=…)`       | Bottom bar and side rail navigation                           |
| `ft.Container(on_size_change=…)`                                        | A component measures itself (`e.width`, `e.height`)           |
| `ft.Container(max_width=…)` inside an aligned Container                 | Keep lines readable on wide screens                           |
| `ft.SafeArea`                                                           | Keep content clear of the notch and gesture bar               |
| `screen.py`: `watch_screen(page)`, `Screen`, `size_class(width)`        | This module's helper: the size as an observable               |

---

## 2. The examples

Run each from this module's folder with the venv active, e.g. `flet run examples/01_screen_size.py`, and **resize the window** while it runs. For exact device sizes, use `flet run --web examples/01_screen_size.py` and the browser's device toolbar.

| #   | File                                                                       | Topic                                                                 |
| --- | -------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| —   | [`examples/screen.py`](examples/screen.py)                                 | Shared helper: the screen as an observable (`python examples/screen.py` checks it) |
| 01  | [`examples/01_screen_size.py`](examples/01_screen_size.py)                 | Logical size, pixel ratio, orientation, safe area, size classes       |
| 02  | [`examples/02_responsive_row.py`](examples/02_responsive_row.py)           | ResponsiveRow's 12 columns and breakpoints, and the screen-width trap |
| 03  | [`examples/03_adaptive_navigation.py`](examples/03_adaptive_navigation.py) | Bar, rail, extended rail; state that survives, state that doesn't     |
| 04  | [`examples/04_list_detail.py`](examples/04_list_detail.py)                 | One pane on phones, two side by side on tablets                       |
| 05  | [`examples/05_measure_yourself.py`](examples/05_measure_yourself.py)       | A card that picks its layout from its own width                       |
| 06  | [`examples/06_wide_screens.py`](examples/06_wide_screens.py)               | Readable line length, a second pane, landscape phones                 |
| 07  | [`examples/07_dashboard.py`](examples/07_dashboard.py)                     | **Greenhouse**: a phone and tablet dashboard                          |

---

### Example 01: How big is the screen?

The window's **logical** size in large type, a ruler that shows which size class you're in, and a card of facts: pixel ratio, physical pixels, orientation and safe area.

- Drag the window narrower and wider. Watch the highlight on the ruler move as you cross 600, 840 and 1200.
- In the browser's device toolbar, try the sizes in the table at the bottom. Rotate the phone: the orientation flips, and the size class may change too.
- Read [`screen.py`](examples/screen.py). `watch_screen` is the only place that touches `page.on_resize`; everything else just reads the `Screen`.

---

### Example 02: ResponsiveRow

Pick a layout (Cards, Form or Sidebar), then resize. Every box shows its `col` and the span it has **now**.

- **Cards** use `{"xs": 12, "sm": 6, "md": 4, "xl": 2}`: one, two, three, then six to a line.
- **Form** puts short fields side by side on wide screens: a postcode doesn't need 800 pixels.
- Scroll to **the trap**: the same cards in a 260-wide box. On a wide window they still go six to a line and get squashed, because ResponsiveRow follows the screen (1.6).
- `span()` at the top of the file is the carry-forward rule from 1.5, in plain Python.

---

### Example 03: Navigation that fits the screen

**Campus Mail**, with three destinations. Under 600 it has a bottom NavigationBar, from 600 a NavigationRail with a compose button at the top, and from 840 an extended rail where that button reads "Compose".

- Pick Calendar, then resize across 600 and 840. Calendar stays selected: `tab` is state in `App`, above the switch.
- Open **Notes** and type in **both** boxes, then resize across 600. "Kept" keeps its text, because it's lifted into `App`. "Lost" empties, because its state lives inside `NotesScreen`, which moved (1.8).
- The app bar shows the width and which navigation is in use, so you always know which case you're testing.

---

### Example 04: List and detail

A course catalogue. On a phone, tap a course to open it, with a back arrow to return. From 600, the list and the detail sit side by side.

- Pick a course on a wide window, then make it narrow. You land on that course's detail, with a back arrow.
- Add courses to your plan in either layout. The app bar's "Plan: n · cr" keeps up.
- Read `App`: both layouts come from `selected` and `plan`. There is no "current screen" variable.

---

### Example 05: Components that measure themselves

Three copies of one `WeatherCard`: two in panes you resize with a slider, one full width. Each picks **tiny**, **stacked** or **wide** from its own measured width, shown in its caption.

- Drag the slider to 85: the left card goes wide, the right goes tiny, on the same screen.
- The root Column uses `horizontal_alignment=STRETCH`, so the cards' widths come from their parents, not their content (1.10's first rule).
- Compare with Example 02's trap. A measuring component is right wherever you put it.

---

### Example 06: Wide screens

A short article about tides. It shows three wide-screen decisions:

- **Line length.** The text is capped at 520 wide and centred. The corner shows the approximate characters per line. Turn "Limit width" off on a wide window and try reading a paragraph.
- **A second pane.** From expanded, a Contents panel appears beside the article.
- **Landscape phones.** At 852 × 393 the picture moves beside the text, and the Contents panel stays hidden, because the screen is too short (1.12).
- Find the aligned Container around the article (1.11's `max_width` trap).

---

### Example 07: Greenhouse dashboard (practical application)

A dashboard for a greenhouse with six growing zones, using every technique in this module.

| Part         | Compact                    | Medium                 | Expanded and large               |
| ------------ | -------------------------- | ---------------------- | -------------------------------- |
| Navigation   | NavigationBar              | NavigationRail         | Rail, extended                   |
| Summary tiles| 2 × 2 (ResponsiveRow)      | 2 × 2, or 4 from 768   | 4 in a row                       |
| Chart        | Last 12 hours (measured)   | 12 or 24 bars          | 24 bars                          |
| Alerts       | Under the chart            | Under the chart        | **Beside** the chart             |
| Zones        | List → detail (back)       | List \| detail         | List \| detail                   |

- Press **Next hour** a few times. Soil dries, temperatures drift, and alerts appear, with a badge on the Alerts destination. Press **Water** on an alert.
- Open zone C on a wide window, then narrow it. You're on C's detail. Widen again: C is still selected.
- `TempChart` measures itself (Example 05), so it's right full width on a phone and in a narrow pane.
- The zone detail's reading tiles use `Row(wrap=True)`, not ResponsiveRow: they live in a pane, and a ResponsiveRow would follow the screen.
- All state is above the layout switch: the observable `Greenhouse` made in `main`, plus `tab` and `selected` in `App`.

The data is simulated. Module 13 connects a dashboard to live data.

---

## 3. Common mistakes

| Symptom                                                    | Cause                                                                          | Fix                                                                                       |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------- |
| The layout never changes when the window resizes           | Nothing the component reads changes on resize                                  | Keep the size in an observable updated from `page.on_resize` (`watch_screen`)             |
| `if page.width > 600` in a component works once, then not   | `page.width` isn't state; reading it doesn't re-render                          | Read `screen.width` from the observable                                                   |
| Cards in a sidebar are squashed on a wide window            | ResponsiveRow follows the **screen** width                                      | `Row(wrap=True)` with fixed-width tiles, or measure the component                         |
| Typed text vanishes when the window crosses 600             | The layout switch moved the component; its state started again                  | Lift the state above the switch, or keep the tree shape and use `visible=False`           |
| Adding `key=` didn't stop the state being lost              | Keys only tell apart children of the same parent                                | Same fixes as above                                                                       |
| A measuring component reports the width of its content      | Its width comes from its content, not its parent                                | `expand=True`, a fixed width, or `horizontal_alignment=STRETCH` on the parent Column       |
| The last tile of a row wraps onto its own line              | Tile width rounded **up**: a fraction of a pixel too wide                        | Round tile widths **down** (`math.floor`)                                                 |
| `max_width` does nothing                                    | The parent forces full width (`expand`, STRETCH)                                | Put it in `ft.Container(alignment=TOP_CENTER, content=...)`                                |
| A VerticalDivider doesn't show                              | Inside a scrolling Column it has no height to fill                              | Draw a border on one pane instead (`ft.Border.only(right=...)`)                           |
| Landscape phone shows a huge picture and one line of text   | Layout chosen by width only                                                     | Check `screen.portrait` and the height                                                    |
| Text under the notch on a real phone                        | No safe area                                                                    | Wrap the screen in `ft.SafeArea`                                                          |
| Layout written for "tablet" breaks in split screen          | Decided by device, not width                                                    | Use size classes                                                                          |
| App bar title centred on one computer, not another          | AppBar follows platform conventions (centred on Apple platforms)                | `center_title=False` (or `True`) to choose                                                |

---

## 4. Exercise: Recipe box

**Goal:** a recipe browser that's right on a phone, a tablet and a desktop window.

```text
  compact (393)               medium (700)                     expanded (1000+)
  ┌─────────────────┐         ┌──┬─────────┬────────────┐      ┌────────┬──────────┬───────────┐
  │ Recipe box      │         │▣ │ ▢       │ Pancakes ♥ │      │▣ Recip │ ▢  ▢     │ Pancakes  │
  │ ▢   ▢           │         │♡ │ ▢       │ 25 min ... │      │♡ Favou │ ▢  ▢     │ ...       │
  │ ▢   ▢           │         │  │ ▢       │ • flour    │      │        │ ▢  ▢     │           │
  │ ▢   ▢           │         │  │         │            │      │        │          │           │
  ├─────────────────┤         └──┴─────────┴────────────┘      └────────┴──────────┴───────────┘
  │  ▣ Recipes ♡ Fav│         rail, grid | detail               extended rail, more columns
  └─────────────────┘
  tap a tile → its detail, with ← back
```

Start from [`exercise/recipe_box.py`](exercise/recipe_box.py). It **runs as it is**, with red TODO labels and a placeholder bar.

The recipe grid doesn't use ResponsiveRow. It **measures its own width** (Example 05) and asks your `grid_columns()` how many tiles fit, so the same grid is right full width on a phone and in a side pane on a tablet.

### Part A: The layout rules, without a screen

| TODO | What                                                                                                                       |
| ---- | -------------------------------------------------------------------------------------------------------------------------- |
| A1   | `grid_columns(width, min_tile=150, spacing=12, max_columns=6)`: the most tiles that fit, at least 1, at most `max_columns` |
| A2   | `tile_width(width, columns, spacing=12)`: each tile's width when `columns` tiles share `width`                             |
| A3   | `split_widths(width)`: the list and detail pane widths, with the list at half, kept within 300–520                         |
| A4   | `navigation_for(size)`: `"bar"`, `"rail"` or `"rail_extended"`                                                             |
| A5   | `panes_for(size, selected)`: `("list",)`, `("detail",)` or `("list", "detail")`                                            |

`screen.py` is imported from the `examples` folder, so keep the module's folder layout as it is.

```bash
python exercise/recipe_box.py --test
```

All 10 checks must **PASS** before Part B. Work out A1 on paper first: how wide are 2 tiles and the gap between them?

### Part B: The app

```bash
flet run exercise/recipe_box.py
```

| TODO | What                                                                 | Skills                                                          |
| ---- | -------------------------------------------------------------------- | --------------------------------------------------------------- |
| B1   | `RecipeTile(recipe, width, selected, on_open)`: one tile             | Fixed width, roles, clipping (Module 07)                        |
| B2   | `RecipeGrid(recipes, selected, on_open)`: tiles in as many columns as fit | `on_size_change` (Example 05), A1, A2, `Row(wrap=True)`    |
| B3   | `RecipeDetail(recipe, favourite, on_favourite)`: the recipe, or a hint | `max_width` for readable lines (Example 06)                   |
| B4   | `AppNavigation(kind, tab, on_change, favourites)`: bar, rail or extended rail, with a badge | Example 03, A4                         |
| B5   | `BrowseScreen(...)`: list, detail, or both side by side              | Example 04, A3, A5, measuring again                             |

The recipes, `FavouritesScreen` and `App` are provided. Read `App` first: **all** the state (`tab`, `selected`, `favourites`) is there, above the layout switch, so your components only receive values and callbacks.

The caption above the grid ("361 px · 2 columns") shows what your grid measured. If it shows the width of the tiles instead of the space, read 1.10's first rule again.

### What to submit

1. `recipe_box.py`
2. The output of `python exercise/recipe_box.py --test` (10/10)
3. Four screenshots: the grid at 393 wide, a recipe's detail at 393 wide, the side-by-side layout at about 700 wide, and the same at about 1300 wide
4. Short answers:
   - **a.** At 1300 wide, the list pane is about 500 pixels and shows 3 columns. Why would a ResponsiveRow with `col={"xs": 6, "md": 4, "xl": 2}` show 6 columns there? What would that look like?
   - **b.** Open a recipe on a wide window, mark it as a favourite, then narrow the window to phone width. What do you see, and which line of `App` makes that work?
   - **c.** `tile_width()` can return 174.5. Why does `RecipeGrid` round it **down**, not to the nearest pixel?

### Grading checklist

- [ ] `--test` passes 10/10
- [ ] Phone: a 2-column grid; tapping a tile opens its detail; the back arrow returns
- [ ] From 600: rail and grid | detail side by side; tapping a tile changes the detail; the selected tile is outlined
- [ ] From 840: the rail is extended; the grid gains columns as the window widens
- [ ] The grid's caption shows the space it has, not the width of its tiles
- [ ] Favourites: the heart toggles, the badge counts, and the Favourites tab shows them
- [ ] Resizing at any moment loses nothing: tab, selected recipe and favourites all survive
- [ ] The detail's lines stay readable on a wide window
- [ ] Written answers

**Stretch (optional):**
- **Search:** add a search field above the grid. Keep its text in `App`, so resizing doesn't clear it.
- **Keep the tree shape:** rewrite `App` so the Row with the rail is always built and the rail is hidden on phones with `visible=False` (1.8, fix 2). Then give `BrowseScreen` a `use_state` of its own (a "sort by time" switch, say) and check that it now survives a resize across 600.
- **Landscape phone:** at 852 × 393 the detail is cramped under the app bar. Put a smaller picture beside the title when `screen.height < 500`.

---

## 5. Review questions

1. A phone's screen is 1080 physical pixels wide with a pixel ratio of 2.75. How wide is it in logical pixels, and which size class is that?
2. Why does a component that reads `page.width` not re-render when the window is resized? How does `screen.py` fix that?
3. Why decide layouts by size class instead of "phone" and "tablet"?
4. A child has `col={"xs": 12, "md": 6}`. How many of the 12 columns does it take at 500, 800 and 1300 wide?
5. Describe the ResponsiveRow screen-width trap, and give two ways around it.
6. What's the difference between a responsive layout and an adaptive one? Give an example of each from this module.
7. Example 03's "Lost" box empties when the window crosses 600. Explain why, and give both fixes.
8. In a list/detail layout, why is it better to derive "which pane to show" from `selected` than to keep a separate "current screen" in state?
9. A component measures itself with `on_size_change`, but its layout keeps flickering between two versions. What's the likely cause?
10. Why cap the width of body text on a wide screen? Roughly how many characters per line are comfortable?

---

## 6. Key terms

| Term                     | Meaning                                                                                       |
| ------------------------ | --------------------------------------------------------------------------------------------- |
| **Responsive design**    | Making an app look right at every window size                                                 |
| **Logical pixel**        | The unit Flet lays out in; about the same physical size on every device                       |
| **Physical pixel**       | One dot on the screen                                                                         |
| **Device pixel ratio**   | Physical pixels per logical pixel (often 2–3.5 on phones, 1–2 on computers)                   |
| **Size class**           | A named width range: compact, medium, expanded, large                                         |
| **Breakpoint**           | A width at which a layout changes                                                             |
| **ResponsiveRow**        | Flet's 12-column grid; children set their span per breakpoint with `col`                      |
| **Responsive layout**    | The same controls, resized and re-flowed                                                      |
| **Adaptive layout**      | Different controls for different sizes                                                        |
| **NavigationRail**       | Side navigation for wider screens; `extended=True` shows labels beside icons                  |
| **List/detail**          | A list and the details of the selected item: one pane on phones, two side by side when wide   |
| **Pane**                 | One region of a split layout                                                                  |
| **Container query**      | Choosing a layout from a component's own size, not the screen's (`on_size_change` here)       |
| **Measure (line length)**| Characters per line of text; about 45–75 is comfortable                                       |
| **Orientation**          | Portrait (taller than wide) or landscape (wider than tall)                                    |
| **Safe area**            | The part of the screen not covered by a notch, status bar or gesture bar                      |

---

## 7. Completion checklist

- [ ] Ran `python examples/screen.py` and watched Example 01's ruler highlight move across 600, 840 and 1200
- [ ] Saw Example 02's trap squash the cards on a wide window
- [ ] Lost the "Lost" text in Example 03, and can explain why "Kept" survived
- [ ] Picked a course wide, then narrowed Example 04 to land on its detail
- [ ] Dragged Example 05's slider until the two cards chose different layouts
- [ ] Turned off "Limit width" in Example 06 on a wide window, and tried 852 × 393
- [ ] Ran Example 07 at phone, tablet and desktop sizes, and watered a zone
- [ ] Exercise submitted

**Next:** [Module 09: Navigation and routing](../09-Navigation-and-Routing/). This module switched screens with a `tab` number in state; next come real routes, a back stack and the Android back button.

## References

- [Flet: `ResponsiveRow`](https://docs.flet.dev/controls/responsiverow/)
- [Flet: `NavigationRail`](https://docs.flet.dev/controls/navigationrail/)
- [Flet: `Page` (`on_resize`, `media`)](https://docs.flet.dev/controls/page/)
- [Android Developers: Use window size classes](https://developer.android.com/develop/ui/compose/layouts/adaptive/use-window-size-classes)
- [Material Design 3: Navigation rail](https://m3.material.io/components/navigation-rail/overview)
- [MDN: Responsive web design](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/CSS_layout/Responsive_Design)
