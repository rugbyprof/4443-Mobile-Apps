<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T02-Controls-and-Widgets
name: T02-Controls-and-Widgets
title: Controls and Widgets
description: Tour the controls you'll use most (text, images, buttons, inputs, toggles,
  choices, sliders and progress) and build an interactive control gallery.
category: Assignments
date_due:
  month: 2
  day: 1
  year: 2027
  hour: 2359
```

</details>

# Module 02: Controls and Widgets

<center><img src="./images/progress-02.svg" width="600"></center>

**Practical application:** Interactive control gallery (Badge Designer)

> **Time:** 2–3 hours
> **You need:** Module 01: controls are objects, the control tree, building-block functions, and updating the screen.

---

## Learning objectives

By the end of this module you can:

1. Choose the right control for a job, and explain why (Switch vs Checkbox, Radio vs Dropdown, …).
2. Show text, icons, avatars, badges and images, local or online.
3. Use the button ladder: one loud main action, quieter secondary actions.
4. Collect input with text fields, toggles, choice controls and sliders, and set up the **right phone keyboard** for each field.
5. **Read** a control's current value, and know its **Python type**.
6. Use the **read → data → build** pattern to keep a preview in sync with many inputs.

---

## 1. Background

### 1.1 Controls and widgets

**Flutter** calls everything on screen a *widget*. **Flet** calls the same things *controls*. They mean the same thing, and you will see both words.

Flet's controls follow Google's **Material Design 3**, the design system behind Android and many web apps. That's why the buttons, text fields and switches look the way they do, and why the docs talk about "filled", "tonal" and "outlined" styles. Material Design also recommends which control to use for which job. This module passes those recommendations on.

### 1.2 Five families

Nearly every control you'll use falls into one of these:

| Family                 | Job                     | Controls in this module                                                   |
| ---------------------- | ----------------------- | ------------------------------------------------------------------------- |
| **Display**            | Show information        | `Text`, `Icon`, `Image`, `CircleAvatar`, `Badge`, `Divider`               |
| **Action**             | Do something now        | `FilledButton`, `Button`, `OutlinedButton`, `TextButton`, `IconButton`    |
| **Text input**         | Type free text          | `TextField`                                                               |
| **Selection**          | Pick from known options | `Switch`, `Checkbox`, `Chip`, `RadioGroup`, `SegmentedButton`, `Dropdown` |
| **Range and progress** | Pick or show a number   | `Slider`, `RangeSlider`, `ProgressBar`, `ProgressRing`                    |

The sixth family, **layout** (`Row`, `Column`, `Container`, `Card`, …), gets Module 03 to itself.

### 1.3 The one table to remember

Every input control **holds a value**, and **fires an event** when the user changes it. The names and types differ, and getting them wrong is the most common bug:

| Control                       | Read its value from          | Python type                                  | Event when it changes                             |
| ----------------------------- | ---------------------------- | -------------------------------------------- | ------------------------------------------------- |
| `TextField`                   | `.value`                     | `str` (always, even for numbers)             | `on_change` (each keystroke), `on_submit` (Enter) |
| `Switch`, `Checkbox`          | `.value`                     | `bool` (tristate checkbox: `bool` or `None`) | `on_change`                                       |
| `Chip`                        | `.selected`                  | `bool`                                       | `on_select`                                       |
| `RadioGroup`                  | `.value`                     | `str` (the chosen `Radio`'s `value`)         | `on_change`                                       |
| `SegmentedButton`             | `.selected`                  | `list[str]`                                  | `on_change`                                       |
| `Dropdown`                    | `.value`                     | `str` (the chosen option's `key`)            | **`on_select`** (not `on_change`)                 |
| `Slider`                      | `.value`                     | `float`                                      | `on_change` (while dragging), `on_change_end`     |
| `RangeSlider`                 | `.start_value`, `.end_value` | `float`                                      | `on_change`                                       |
| `ProgressBar`, `ProgressRing` | `.value`                     | `float` 0.0–1.0, or `None` = spinning        | (display only)                                    |

> Events get a full module (04). Here we only connect `on_change` to a function that **reads values and updates the screen**, the same pattern as Module 01.

---

## 2. The examples

Run each from this module's folder with the venv active, e.g. `flet run examples/01_display.py`. **Try them on your phone too** (`--android` / `--ios`), especially 04, where the keyboard changes for each field.

| #   | File                                                                         | Controls                                                                |
| --- | ---------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| 01  | [`examples/01_display.py`](examples/01_display.py)                           | Text styles, rich text, icons, avatars, badges, tooltips                |
| 02  | [`examples/02_images.py`](examples/02_images.py)                             | Local and online images, `fit`, rounded corners, fallbacks              |
| 03  | [`examples/03_buttons.py`](examples/03_buttons.py)                           | The button ladder, icons, disabled, links, IconButtons, toggle buttons  |
| 04  | [`examples/04_text_input.py`](examples/04_text_input.py)                     | TextField: labels, icons, keyboards, passwords, multiline, live preview |
| 05  | [`examples/05_toggles.py`](examples/05_toggles.py)                           | Switch, Checkbox (incl. tristate), filter Chips, `disabled`             |
| 06  | [`examples/06_choices.py`](examples/06_choices.py)                           | RadioGroup, SegmentedButton (single and multi), Dropdown                |
| 07  | [`examples/07_sliders_and_progress.py`](examples/07_sliders_and_progress.py) | Slider, discrete Slider, RangeSlider, ProgressBar/Ring                  |
| 08  | [`examples/08_control_gallery.py`](examples/08_control_gallery.py)           | **Badge Designer**: all of the above, wired to a live preview           |

Examples 04–07 end with a **"Current values"** readout. Watch it as you interact: it shows exactly what Python sees.

---

### Example 01: Display controls

**Text styles.** Instead of choosing raw font sizes everywhere, use the theme's named styles:

```python
ft.Text("Headline medium", theme_style=ft.TextThemeStyle.HEADLINE_MEDIUM)
```

There are 15, in five groups from largest to smallest: `DISPLAY_*`, `HEADLINE_*`, `TITLE_*`, `BODY_*` and `LABEL_*`, each in `LARGE`/`MEDIUM`/`SMALL`. Named styles keep an app consistent, and they adapt when you change the theme (Module 07). Use `size=`, `weight=`, `color=`, `italic=` when you need a one-off.

| Need                                   | Property                                                                     |
| -------------------------------------- | ---------------------------------------------------------------------------- |
| Keep long text to N lines with "…"     | `max_lines=2, overflow=ft.TextOverflow.ELLIPSIS`                             |
| Let users copy text                    | `selectable=True`                                                            |
| Mixed styles or links in one paragraph | `spans=[ft.TextSpan("…", ft.TextStyle(...)), …]`                             |
| A hint on hover or long-press          | `tooltip="…"` (works on almost any control)                                  |
| A small count or dot                   | `badge="3"` or `badge=ft.Badge(small_size=10)` (works on almost any control) |

> ⚠️ **Dark mode gotcha:** if you set a `bgcolor`, also set `color`. Otherwise a phone in dark mode may draw light text on your light background. Theme colours such as `ft.Colors.SURFACE_CONTAINER_HIGHEST` and `ft.Colors.PRIMARY` adapt automatically.

**Icons** come from `ft.Icons` (thousands of them, [browse here](https://flet.dev/docs/reference/icons)). Most have an `_OUTLINE`/`_BORDER` variant for an "off" look. **`CircleAvatar`** shows initials, an icon, or a photo in a circle.

---

### Example 02: Images

```python
ft.Image(src="landscape.png", width=360, border_radius=16, semantics_label="Mountains at sunset")
```

- **Local images** go in an `assets/` folder **next to the script** you run. Here that is [`examples/assets/`](examples/assets/). The `src` is relative to that folder. Assets are bundled with your app when you package it (Module 19).
- **Online images** use a full URL. Always provide **`error_content`**, a control to show instead if the phone is offline or the URL breaks.
- **`fit`** decides how an image fills a box whose shape doesn't match it. Compare the three boxes:

| `fit`     | Result                                                                |
| --------- | --------------------------------------------------------------------- |
| `CONTAIN` | Whole image visible, empty bands at the sides                         |
| `COVER`   | Box fully filled, edges cropped. **Usually what you want** for photos |
| `FILL`    | Box filled by stretching, so the image is distorted                   |

- **`semantics_label`** is read aloud by screen readers. Give meaningful images one.

---

### Example 03: Buttons

Material Design ranks buttons by **emphasis**:

```text
FilledButton        ← the ONE main action on a screen ("Save", "Place order")
FilledTonalButton   ← important, but not THE action
Button (elevated)   ← standard
OutlinedButton      ← secondary ("Cancel", "Reset")
TextButton          ← least important ("Learn more", links)
```

A screen full of filled buttons has no hierarchy, and users don't know where to look.

Other things the example shows:

- **`icon=`** adds an icon to any of them. **`disabled=True`** greys a button out and ignores taps.
- **`url=`** opens a web page. No handler needed.
- **One handler, many buttons:** each button stores something in **`data`**, and the handler reads `e.control.data` to tell them apart. This scales much better than writing a separate function per button.
- **Toggle IconButton:** `selected`, `selected_icon` and `selected_icon_color` give an icon an on/off state, like a ♡ that becomes ♥. The handler flips `e.control.selected`.

---

### Example 04: Text input

```python
email = ft.TextField(
    label="Email",
    prefix_icon=ft.Icons.EMAIL,
    keyboard_type=ft.KeyboardType.EMAIL,
    helper="We'll never share it",
)
```

**On a phone, `keyboard_type` matters.** `EMAIL` puts `@` on the keyboard, `PHONE` and `NUMBER` show a number pad, and `URL` adds `/` and `.com`. Run this example on your phone and tap each field.

| Need                                 | Property                                                 |
| ------------------------------------ | -------------------------------------------------------- |
| Floating label / greyed example text | `label=`, `hint_text=`                                   |
| Small text under the field           | `helper=` (and later `error=` for validation, Module 06) |
| Auto-capitalise names                | `capitalization=ft.TextCapitalization.WORDS`             |
| Hide a password, with an eye button  | `password=True, can_reveal_password=True`                |
| Several lines                        | `multiline=True, min_lines=3, max_lines=5`               |
| Limit length, with a counter         | `max_length=160`                                         |
| Block non-digits while typing        | `input_filter=ft.NumbersOnlyInputFilter()`               |

**`.value` is always a `str`.** Even with a number keyboard and a digits-only filter, `age.value` is `"42"` or `""`. Convert it yourself, and expect it to be empty: `int(age.value) if age.value else None`. Validation is Module 06.

**Events:** `on_change` fires on **every keystroke**. That's how the live preview works: six fields share one `refresh_preview` handler. `on_submit` fires when the user presses Enter or the keyboard's ✓ key.

---

### Example 05: Toggles

| Use a…       | When                                                | Example                                |
| ------------ | --------------------------------------------------- | -------------------------------------- |
| **Switch**   | A setting that takes effect **immediately**         | "Notifications", "Dark mode"           |
| **Checkbox** | A choice confirmed **later**, or one item in a list | "I agree to the terms", "Extra cheese" |
| **Chip**     | A compact on/off tag, often for filters             | "Vegetarian", "Open now"               |

Things to try:

- Turn **Notifications** off. Sound and Vibrate become **`disabled`**, because the handler sets `sound.disabled = not notifications.value`. A control can depend on another control's value.
- **Tristate checkbox:** `tristate=True` adds a third state, `None` (shown as **–**). It's used for "select all" when only some items are selected. Click it repeatedly and watch the readout cycle.
- **Dark mode** uses `adaptive=True`. On iPhone and Mac it becomes an iOS-style switch, and elsewhere it stays Material. Most controls accept `adaptive`, or you can set `page.adaptive = True` for the whole app.
- **Chips** flip their own `.selected` when tapped (when they have an `on_select` handler). Read `[c.label for c in chips if c.selected]` to get the active filters.

---

### Example 06: Choosing from options

| Use a…                 | When                                                      |
| ---------------------- | --------------------------------------------------------- |
| **RadioGroup**         | Pick **one**; 2–5 options; all visible at once            |
| **SegmentedButton**    | Pick one (or several) from 2–5 **short** options; compact |
| **Dropdown**           | Pick one from **many** options; saves space               |
| **Checkboxes / Chips** | Pick **several** from a list                              |

- **RadioGroup** holds the value. The `Radio`s inside it are just the options, each with its own `value`. The group's `content` is usually a `Row` or `Column` of radios.
- **SegmentedButton.selected** is always a **list**, even in single-select mode, so read `view.selected[0]`. Add `allow_multiple_selection=True` for multi-select, and `allow_empty_selection=True` to allow none.
- **Dropdown** options are built from data with a comprehension. Each `DropdownOption` has a `key` (what `.value` returns, e.g. `"computer_science"`) and `text` (what the user sees, e.g. "Computer Science"). Give only one of the two and it is used for both. `enable_filter=True, editable=True` lets the user type to narrow a long list.
- ⚠️ **Dropdown fires `on_select`, not `on_change`.** Hooking up `on_change` does nothing, and nothing warns you.

---

### Example 07: Sliders and progress

- **Slider** `.value` is a **`float`**, so use `int(...)` for whole numbers.
  - **Continuous slider:** any value between `min` and `max`.
  - **Discrete slider:** add `divisions=` to snap to steps. `min=1, max=5, divisions=4` gives the steps 1, 2, 3, 4, 5.
  - `label="{value}"` shows a bubble above the thumb while dragging.
- The first slider drives **another control's property** (`preview_box.opacity`). Any property can be wired to an input this way.
- **RangeSlider** has two thumbs: `start_value` and `end_value`.
- **ProgressBar / ProgressRing** are display-only:
  - **Determinate:** `value` between `0.0` and `1.0`, when you know how far along you are.
  - **Indeterminate:** `value=None` gives a moving animation, for when you're busy but don't know how long it will take.
  - In Module 13 you'll drive these from real background work. Here the buttons simulate it.

---

### Example 08: Badge Designer (interactive control gallery)

```bash
flet run examples/08_control_gallery.py
```

This is the module's practical application. Every control family appears in its own card, and **every input edits a live badge preview** at the top. **Save** prints the settings to the terminal, and **Reset** restores the defaults.

With ten inputs, a handler per input would be a mess. Instead the app uses a pattern worth copying:

```mermaid
flowchart LR
    I["10 input controls"] -->|"read_values()"| D["dict of plain values<br/>{'name': 'Ada', 'accent': 'Teal', …}"]
    D -->|"badge(values)"| P["preview controls"]
    D -->|"save()"| S["print / store"]
    DEF["DEFAULTS dict"] -->|"write_values()"| I
```

- **`read_values()`** collects every input's value into **one dict of plain Python data**. This is the only function that knows which property each control uses (`.value`, `.selected`, `.selected[0]`, …).
- **`badge(values)`** is a building-block function, as in Module 01. It takes plain data and returns controls. It knows nothing about the input controls, so you could test it or reuse it anywhere.
- **`refresh()`** connects the two: `preview.content = badge(read_values())`. **Every** input calls it.
- **`write_values(DEFAULTS)`** goes the other way, setting every input from a dict. Reset is one line.

Separating **"get data out of controls"** from **"turn data into controls"** keeps big screens manageable. It's also the first step towards the declarative style in Module 05, where the screen is a function of the data.

**Try:**

1. Add a fifth accent colour. How many places did you have to change?
2. Add a **Pronouns** `TextField` that appears under the name on the badge.

---

## 3. Common mistakes

| Symptom                                                       | Cause                                               | Fix                                                        |
| ------------------------------------------------------------- | --------------------------------------------------- | ---------------------------------------------------------- |
| Dropdown changes but nothing happens                          | Used `on_change`                                    | Dropdown uses **`on_select`**                              |
| `TypeError: '<' not supported between 'str' and 'int'`        | TextField `.value` is a `str`                       | `int(field.value)`, and handle `""`                        |
| `TypeError: list indices…` / wrong value from SegmentedButton | `.selected` is a **list**                           | `seg.selected[0]` for single select                        |
| Slider shows `3.0000001`                                      | `.value` is a `float`                               | `int(...)`, `round(...)`, or an f-string format `{v:.0f}`  |
| Invisible text in dark mode                                   | Set `bgcolor` without `color`                       | Set both, or use theme colours                             |
| Local image doesn't load                                      | `assets/` folder in the wrong place, or wrong `src` | `assets/` sits next to the script; `src` is relative to it |
| Online image shows nothing                                    | Offline or bad URL                                  | Add `error_content=`                                       |
| Radio buttons stack vertically                                | Put them in `Row(wrap=True)`                        | Use a plain `Row` (or a `Column` on purpose)               |
| Everything is a big filled button                             | No emphasis hierarchy                               | One `FilledButton` per screen; others outlined/text        |

---

## 4. Exercise: Campus Coffee

**Goal:** build a coffee-ordering screen that uses **every family of controls** from this module, and keeps a running total in sync.

Start from [`exercise/coffee_order.py`](exercise/coffee_order.py). The menu data (`DRINKS`, `SIZE_UPCHARGE`, …) is provided.

### Part A: The price logic (no UI)

Implement `calculate_total(order)`, a **pure function** that takes a dict and returns a number. It uses no Flet at all. Check it with the provided self-test:

```bash
python exercise/coffee_order.py --test
```

All three lines must say **PASS** before you move on. (Getting logic right *before* wiring up a UI is a habit that will save you hours.)

### Part B: The screen

```bash
flet run exercise/coffee_order.py
```

Complete the `TODO`s. Your screen must have:

| Input            | Control                    | Notes                                                                                |
| ---------------- | -------------------------- | ------------------------------------------------------------------------------------ |
| Customer name    | `TextField`                | Capitalise words                                                                     |
| Drink            | `Dropdown`                 | Options built from `DRINKS`. Show the price in the option text, e.g. "Latte ($3.75)" |
| Size             | `SegmentedButton`          | S / M / L                                                                            |
| Milk             | `RadioGroup`               | Built from `MILK_UPCHARGE`                                                           |
| Extras           | `Chip`s                    | One per `EXTRAS` key, multi-select                                                   |
| Iced             | `Switch`                   |                                                                                      |
| Bring my own cup | `Checkbox`                 |                                                                                      |
| Sweetness        | Discrete `Slider`          | Over `SWEETNESS`. Show the word (e.g. "Light") next to it                            |
| Quantity         | `Text` + two `IconButton`s | − and +, kept between 1 and 10                                                       |

And these outputs:

- A **total** that updates **live** whenever any input changes. Use one `refresh` handler and a `read_order()` that returns a dict, as in Example 08.
- A **Place order** `FilledButton` that is **disabled** until there is a name **and** a drink.
- Pressing it shows a **receipt**: name, every choice, and the total.
- A **Start over** `OutlinedButton` that resets every input and clears the receipt.

### What to submit

1. `coffee_order.py`
2. The output of `python exercise/coffee_order.py --test` (all PASS)
3. Two screenshots, ideally from a phone: the form filled in, and the receipt
4. Short answers:
   - **a.** Which control did you pick for *Size*, and why is it a better fit than a `Dropdown`? When would a `Dropdown` be the better choice?
   - **b.** Your `read_order()` turns controls into a dict. Why is it useful that `calculate_total` takes a dict rather than the controls themselves?
   - **c.** Name two controls whose value is **not** a plain `str` or `bool`, and say what type it is.

### Grading checklist

- [ ] `--test` passes all three cases
- [ ] All nine inputs present, using the specified controls
- [ ] Total updates live on every change (including chips, dropdown and quantity buttons)
- [ ] Place order disabled until name + drink are given
- [ ] Receipt shows every choice and the correct total
- [ ] Start over resets everything
- [ ] One `FilledButton` only; other buttons quieter
- [ ] Works at phone width (screenshot)
- [ ] Written answers

**Stretch (optional):**
- Show a photo or icon for the selected drink.
- Add a **tip** `SegmentedButton` (0% / 10% / 15% / 20%) and include it in the total. Add a test case for it.
- Give **Place order** a badge showing the quantity.

---

## 5. Review questions

1. What is the Python type of `TextField.value`? Of `Slider.value`? Of `SegmentedButton.selected`?
2. Which event does a `Dropdown` fire when the user picks an option?
3. When should you use a Switch rather than a Checkbox?
4. What does `divisions=4` do on a slider from 1 to 5?
5. What is the difference between `ProgressBar(value=0.3)` and `ProgressBar(value=None)`?
6. Where must the `assets/` folder be for `ft.Image(src="logo.png")` to work?
7. Why give every online image an `error_content`?
8. In Example 08, why does `badge()` take a dict instead of reading the input controls directly?

---

## 6. Key terms

| Term                            | Meaning                                                                                         |
| ------------------------------- | ----------------------------------------------------------------------------------------------- |
| **Widget**                      | Flutter's word for a control. Same thing                                                        |
| **Material Design 3**           | Google's design system; Flet's default look                                                     |
| **Theme text style**            | Named text sizes (`HEADLINE_MEDIUM`, `BODY_SMALL`, …) from the app's theme                      |
| **Emphasis**                    | How visually loud a button is: filled > tonal > elevated > outlined > text                      |
| **Asset**                       | A file (image, font, …) bundled with the app in the `assets/` folder                            |
| **Determinate / indeterminate** | Progress with a known fraction / an animation for unknown duration                              |
| **Discrete slider**             | A slider that snaps to `divisions` steps                                                        |
| **Adaptive**                    | A control that uses iOS styling on Apple devices and Material elsewhere                         |
| **Pure function**               | A function whose result depends only on its arguments, with no UI or side effects. Easy to test |

---

## 7. Completion checklist

- [ ] Ran Examples 01–08 (and 04 on a phone)
- [ ] Watched the "Current values" readouts while interacting
- [ ] Did at least one **Try** in Example 08
- [ ] Exercise Part A passes `--test`
- [ ] Exercise Part B submitted

**Next:** [Module 03: Layouts and containers](../T03-Layouts-and-Containers/). Rows, columns, containers, cards, spacing, alignment and `expand`, used to build a profile screen.

## References

- [Flet controls reference](https://flet.dev/docs/controls/)
- [Flet icons browser](https://flet.dev/docs/reference/icons)
- [Material Design 3: components](https://m3.material.io/components)
