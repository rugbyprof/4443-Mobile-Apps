<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T03-Layouts-and-Containers
name: T03-Layouts-and-Containers
title: Layouts and Containers
description: Arrange controls with rows, columns, containers, stacks, cards, lists
  and grids, share space with expand, and build a profile screen.
category: Assignments
date_due:
  month: 2
  day: 3
  year: 2027
  hour: 2359
```

</details>

# Module 03: Layouts and Containers

<center><img src="./images/progress-03.svg" width="600"></center>

**Practical application:** Profile screen

> **Time:** 2–3 hours
> **You need:** Module 01 (the control tree, building-block functions) and Module 02 (the controls you'll be arranging).

---

## Learning objectives

By the end of this module you can:

1. Look at a screen and break it into **rectangles**, then into a **control tree**.
2. Arrange controls with `Row` and `Column`, and use **main-axis** and **cross-axis** alignment.
3. Use `Container` padding, margin, border, radius, colour, gradient, shadow and image.
4. Share space with **`expand`**, and know when to use fixed sizes instead.
5. Layer controls with `Stack`, and position them with `left`/`top`/`right`/`bottom`.
6. Make content scroll: the page, a `ListView`, a `GridView`, or a sideways `Row`.
7. Build the classic app layout: **fixed top, scrolling middle, fixed bottom bar**.
8. **Debug** a layout by making its boxes visible.

---

## 1. Background

### 1.1 Think in rectangles

Every mobile screen is rectangles inside rectangles. Before you write any code, draw the boxes. Here is this module's profile screen (Example 08), broken down:

```text
┌─────────────────────────────┐
│ ← cover photo            ⚙  │   Stack: photo, two buttons, avatar,
│  (AL)              [Edit]   │          Edit button
├─────────────────────────────┤
│ Ada Lovelace ✔              │   Column: name row, handle, bio,
│ @ada · Computer Science     │           details (wrapping Row)
│ Writes programs for…        │
├───────┬──────────┬──────────┤
│  42   │  1,280   │   180    │   Card > Row: 3 expanding Columns
│ Posts │Followers │Following │   with VerticalDividers
├───────┴──────┬───┴──────────┤
│ [ Follow ]   │ [ Message ] ⇪│   Row: two expanding buttons + icon
├──────────────┴──────────────┤
│ Skills: Python Flet Git …   │   Row(wrap=True)
│ Projects: ▦ ▦ ▦ / ▦ ▦ ▦      │   GridView, 3 columns
│ Contact: ✉ ☎ 🌐             │   Card > Column of ListTiles
└─────────────────────────────┘
```

As a control tree (Module 01):

```mermaid
flowchart TD
    P[page] --> S[SafeArea] --> C[Column]
    C --> H["header(): Stack"]
    C --> B["body: Container (padding)"] --> BC[Column]
    H --> H1[cover Container]
    H --> H2[back / settings buttons]
    H --> H3[avatar Container]
    H --> H4[Edit button]
    BC --> I["identity(): Column"]
    BC --> ST["stats_card(): Card > Row"]
    BC --> A[actions: Row]
    BC --> SK["skills: Row(wrap)"]
    BC --> G["projects_grid(): GridView"]
    BC --> CC["contact_card(): Card"]
```

Every box with a name in that tree becomes a **building-block function** in the code. Draw the boxes first and the code is mostly typing.

### 1.2 Layout controls

| Holds                                         | Controls                        | Use it to…                                             |
| --------------------------------------------- | ------------------------------- | ------------------------------------------------------ |
| **One child** (`content=`)                    | `Container`, `Card`, `SafeArea` | Decorate, pad, size or position one thing              |
| **Many children, side by side** (`controls=`) | `Row`, `Column`                 | Line things up horizontally or vertically              |
| **Many children, on top of each other**       | `Stack`                         | Put text on images, buttons in corners, overlap things |
| **Many children, scrolling**                  | `ListView`, `GridView`          | Long lists and grids                                   |
| **Ready-made rows**                           | `ListTile`, `ExpansionTile`     | List rows with icon, title, subtitle, trailing control |
| **Lines**                                     | `Divider`, `VerticalDivider`    | Separate things                                        |

> `ResponsiveRow`, which changes columns with screen width, comes in Module 08 (Responsive design).

### 1.3 How Flet decides sizes (the one rule)

Flet uses Flutter's layout system. The rule fits on one line:

> **Size limits go down. Sizes come back up. The parent decides where each child goes.**

1. A parent tells each child "you may be **between this and that** wide and tall".
2. The child picks its size within those limits and reports it back.
3. The parent places the child.

You don't need the details, but this rule explains the surprises you'll meet:

| What you see                                                                 | Why (the rule in action)                                                                                                      |
| ---------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| A `Row` gives a `Text` **unlimited width**, so long text runs off the screen | A Row lets non-expanding children be as wide as they like. `expand=True` limits the child to "what's left", so the text wraps |
| `expand=True` does nothing inside a scrolling page                           | A scrolling page has **unlimited height**. "Take what's left" of infinity means nothing                                       |
| `alignment` does nothing                                                     | A Row or Column is only as big as its children unless something makes it bigger, so there's no spare space to distribute      |
| `STRETCH` ignores your `width`/`height`                                      | The parent's limit is "exactly this size", and limits win over requests                                                       |

---

## 2. The examples

Run each from this module's folder with the venv active, e.g. `flet run examples/01_rows_and_columns.py`. Most are **playgrounds**: change the inputs and watch the layout change.

| #   | File                                                                           | Topic                                                                               |
| --- | ------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------- |
| 01  | [`examples/01_rows_and_columns.py`](examples/01_rows_and_columns.py)           | Row vs Column, main and cross axis, alignment, spacing                              |
| 02  | [`examples/02_container_box_model.py`](examples/02_container_box_model.py)     | Margin, border, padding, radius; gradient, shadow, shape, image, click              |
| 03  | [`examples/03_expand_and_sizing.py`](examples/03_expand_and_sizing.py)         | Fixed vs `expand`, ratios, common patterns, `wrap`, long text in a Row              |
| 04  | [`examples/04_scrolling_lists_grids.py`](examples/04_scrolling_lists_grids.py) | Fixed top / scrolling middle / fixed bottom, `ListView`, `GridView`, sideways `Row` |
| 05  | [`examples/05_stack.py`](examples/05_stack.py)                                 | `Stack` alignment, positioned children, text over images, overlapping avatars       |
| 06  | [`examples/06_cards_and_tiles.py`](examples/06_cards_and_tiles.py)             | `Card` variants, `ListTile`, `ExpansionTile`, `Divider`, `VerticalDivider`          |
| 07  | [`examples/07_layout_xray.py`](examples/07_layout_xray.py)                     | Debugging: outline every Row, Column, Container and Stack                           |
| 08  | [`examples/08_profile_screen.py`](examples/08_profile_screen.py)               | **Profile screen**: everything above in one real screen                             |

---

### Example 01: Rows, columns and axes

```python
ft.Row(
    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,      # along the main axis
    vertical_alignment=ft.CrossAxisAlignment.CENTER,   # across it
    spacing=10,                                        # gap between children
    controls=[a, b, c],
)
```

Every Row and Column has a **main axis** (the direction children are laid out) and a **cross axis** (the other direction):

```text
Row:     main axis →            Column:  main axis ↓
         [A] [B] [C]                     [A]
         cross axis ↓                    [B]
                                         [C]
                                         cross axis →
```

| Property                                      | Row                  | Column               |
| --------------------------------------------- | -------------------- | -------------------- |
| `alignment` (`MainAxisAlignment`)             | horizontal           | vertical             |
| `vertical_alignment` (`CrossAxisAlignment`)   | **cross axis**       | n/a                  |
| `horizontal_alignment` (`CrossAxisAlignment`) | n/a                  | **cross axis**       |
| `spacing`                                     | gap between children | gap between children |

**Main axis** values: `START`, `CENTER`, `END`, `SPACE_BETWEEN` (first and last at the edges), `SPACE_AROUND`, `SPACE_EVENLY`.
**Cross axis** values: `START`, `CENTER`, `END`, `STRETCH` (fill the cross axis).

The stage in this example is a fixed-height box. That matters: **alignment only works when there is spare space**. Try `SPACE_BETWEEN` in a Row, then switch to Column. Then pick `STRETCH` and watch the squares ignore their own size.

> 💡 You've used one of these already: `page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH` in Modules 01–02 made text fields full width. The page body *is* a Column.

---

### Example 02: Container and the box model

A `Container` wraps **one** control (`content=`) and decorates it. From outside in:

```text
          margin          (space outside: pushes neighbours away)
   ┌──── border ─────┐
   │     padding     │    (space inside: between border and content)
   │   ┌─────────┐   │
   │   │ content │   │
   │   └─────────┘   │
   └─────────────────┘
```

Drag the sliders and watch each layer. Then look at the **Decorations** gallery:

| Property            | Example                                                                                                         |
| ------------------- | --------------------------------------------------------------------------------------------------------------- |
| `padding`, `margin` | `16`, or `ft.Padding.symmetric(horizontal=12, vertical=6)`, or `ft.Padding.only(left=8)` (same for `ft.Margin`) |
| `border`            | `ft.Border.all(2, ft.Colors.RED)`                                                                               |
| `border_radius`     | `12`, or `ft.BorderRadius.only(top_left=16, top_right=16)`                                                      |
| `alignment`         | Where the content sits inside: `ft.Alignment.CENTER`, `BOTTOM_RIGHT`, …                                         |
| `gradient`          | `ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT, colors=[…])`                     |
| `shadow`            | `ft.BoxShadow(blur_radius=12, color=ft.Colors.BLACK_26, offset=ft.Offset(0, 4))`                                |
| `shape`             | `ft.BoxShape.CIRCLE`                                                                                            |
| `image`             | `ft.DecorationImage(src="cover.png", fit=ft.BoxFit.COVER)`: an image *behind* the content                       |
| `on_click`, `ink`   | Makes any container a button; `ink=True` adds the ripple                                                        |

> **Container size:** with no `width`/`height`, a Container with content shrinks to fit it (plus padding). A Container with **no content** grows to fill what its parent allows. Set `width`/`height` when you need an exact size.

---

### Example 03: Sharing space with `expand`

A Row first gives **fixed** children their size, then splits what's **left** between children with `expand`:

```python
ft.Row([
    ft.Container(width=80),            # fixed
    ft.Container(expand=True),         # gets everything left over
    ft.Container(width=80),            # fixed
])

ft.Row([a(expand=1), b(expand=2), c(expand=1)])   # leftover split 1 : 2 : 1
```

Phones come in many widths. A screen built from `expand` works on all of them; a screen built from `width=` works on the phone you tested.

Patterns from the example that you'll use constantly:

| Pattern                                 | How                                                                                   |
| --------------------------------------- | ------------------------------------------------------------------------------------- |
| Field fills the row, button stays small | `ft.Row([ft.TextField(expand=True), ft.IconButton(...)])`                             |
| Two buttons share the width equally     | Both get `expand=True`                                                                |
| Label on the left, value on the right   | `ft.Row(alignment=SPACE_BETWEEN, controls=[label, value])`, no expand needed          |
| Too many children for one line          | `wrap=True` (flow onto the next line) or `scroll=ft.ScrollMode.AUTO` (swipe sideways) |
| Long text next to an icon               | The text gets `expand=True`, or it runs off the screen (section 5 of the example)     |

---

### Example 04: Scrolling, ListView and GridView

The most common app layout there is:

```text
┌──────────────────┐
│ fixed top        │   ← stories strip + view picker
├──────────────────┤
│                  │
│ scrolling middle │   ← expand=True: ALL the leftover height,
│                  │     and it scrolls inside that
├──────────────────┤
│ fixed bottom bar │   ← status + Compose button
└──────────────────┘
```

```python
page.add(top, list_view, bottom)     # list_view = ft.ListView(..., expand=True)
```

**The page itself must not scroll** (`page.scroll` is left unset). If the page scrolled, it would have unlimited height, and "expand into what's left" would mean nothing.

| Want                                          | Use                                                                               |
| --------------------------------------------- | --------------------------------------------------------------------------------- |
| The whole page scrolls                        | `page.scroll = ft.ScrollMode.AUTO` (Examples 01–03, 05–08)                        |
| Part of the screen scrolls                    | `ft.ListView(expand=True)` or `ft.Column(scroll=ft.ScrollMode.AUTO, expand=True)` |
| A sideways strip                              | `ft.Row(scroll=ft.ScrollMode.AUTO)`                                               |
| A grid with a fixed number of columns         | `ft.GridView(runs_count=3)`                                                       |
| A grid whose column count adapts to the width | `ft.GridView(max_extent=110)`: tiles at most 110 px wide                          |

`ListView` vs scrolling `Column`: they look the same. A `ListView` is built for **long** lists, and can skip building rows that are off-screen. Use it for anything that might grow. Module 10 builds lists from data.

`child_aspect_ratio` sets the shape of grid tiles: `1.0` is square, `2.0` twice as wide as tall.

---

### Example 05: Stack

`Row` and `Column` put children **next to** each other. `Stack` puts them **on top of** each other: the first child is at the back.

```python
ft.Stack(
    height=200,
    controls=[
        ft.Container(left=0, top=0, right=0, bottom=0, image=...),   # back: fills the Stack
        ft.Container(left=0, right=0, bottom=0, height=110, gradient=...),  # dark fade at the bottom
        ft.Column(left=16, bottom=12, controls=[title, subtitle]),   # bottom-left corner
        ft.Container(top=8, right=8, content=ft.IconButton(...)),    # front: top-right corner
    ],
)
```

- Children **without** a position follow the Stack's `alignment` (part 1 of the example).
- Children **with** `left`/`top`/`right`/`bottom` are measured from the Stack's edges (part 2: move the dot). Setting **both** `left` and `right` stretches a child to that width.
- **Give the Stack a size** (`height=`, sometimes `width=`). Positioned children don't count towards its size, so a Stack of only positioned children has no height and covers whatever comes after it.
- **Text on photos needs a scrim**, a gradient from transparent to dark, or the text disappears on light parts of the image.
- `left`/`top`/`right`/`bottom` only work on **direct children of a Stack**. Anywhere else you get a red *"Control can be positioned absolutely … inside Stack control only"* box.

---

### Example 06: Cards, ListTiles and dividers

**Card** is a Container with Material styling. `variant=` picks `ELEVATED` (shadow, the default), `FILLED` or `OUTLINED`. Cards have a small default `margin`; set `margin=0` to line them up with other content.

**ListTile** is a ready-made list row, so you don't build it from Rows and Columns:

```text
┌──────────┬──────────────────────────┬──────────┐
│ leading  │ title                    │ trailing │
│ (icon)   │ subtitle                 │ (switch, │
│          │                          │  chevron)│
└──────────┴──────────────────────────┴──────────┘
```

A Card holding a Column of ListTiles separated by `Divider(height=1)` is the classic **settings screen**. `on_click` makes a tile tappable.

**VerticalDivider** is as tall as the Row it's in, so that Row needs a **height**. Without one the divider is invisible.

**ExpansionTile** is a tile that opens to show more controls, useful for FAQs and "show details".

---

### Example 07: Layout X-ray (debugging)

When a layout misbehaves, **make the boxes visible**. Turn on the switch: every Row is outlined red, Column blue, Container green, Stack purple.

`xray(control)` is a plain recursive function. Read it: it walks `controls` and `content`, gives Containers a border, and wraps Rows, Columns and Stacks in a bordered Container. The wrapper copies the original's `expand`, `left`, `top`, `right` and `bottom`, otherwise the outline itself would change the layout.

The exercise starter already includes `xray()`. Set `XRAY = True` whenever you're stuck. The quick manual version also works: temporarily give the suspicious control a `bgcolor`.

---

### Example 08: Profile screen (practical application)

```bash
flet run examples/08_profile_screen.py
```

Compare the code with the drawing in [section 1.1](#11-think-in-rectangles). Every box is a building-block function that takes **data** (`PROFILE`) and returns controls.

| Part              | Layout ideas used                                                                                                                               |
| ----------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| `header()`        | `Stack` taller than the cover photo, so the avatar can hang off its bottom edge. Buttons on dark see-through circles stay readable on any photo |
| `identity()`      | Column; a `Row(wrap=True)` of details that flows onto two lines on narrow phones; `tight=True` keeps each icon+text pair compact                |
| `stats_card()`    | Card > fixed-height Row > three `expand=True` Columns with `VerticalDivider`s                                                                   |
| Action row        | Two buttons with `expand=True`, plus a fixed `IconButton`                                                                                       |
| Skills            | `Row(wrap=True)` of rounded Containers                                                                                                          |
| `projects_grid()` | `GridView(runs_count=3)` with gradient tiles                                                                                                    |
| `contact_card()`  | Outlined Card with ListTiles and Dividers                                                                                                       |
| Whole screen      | `SafeArea` keeps it away from the notch and status bar; `page.padding = 0` lets the cover run edge to edge; the page scrolls                    |

**Follow** shows that a layout is still a live tree: the handler changes the button's text and icon and the follower count, then calls `page.update()`.

**Try:**

1. Change `PROFILE` to describe yourself. Nothing else should need to change.
2. Add a fourth stat ("Projects") to the stats card. Does it still fit on a small phone?
3. Change `runs_count=3` to `max_extent=120`, then make the window wider.
4. Turn on X-ray by wrapping the SafeArea: `page.add(xray(ft.SafeArea(...)))` (copy `xray()` from Example 07).

---

## 3. Common mistakes

| Symptom                                                        | Cause                                                                           | Fix                                                                         |
| -------------------------------------------------------------- | ------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| Text in a Row runs off the edge                                | Row gives the Text unlimited width                                              | `expand=True` on the Text (or the Column holding it)                        |
| `alignment` / `SPACE_BETWEEN` has no effect                    | No spare space: the Row/Column is only as big as its children                   | Give the parent a size, `expand=True`, or put it in a stretched parent      |
| `expand=True` does nothing, list doesn't scroll by itself      | Inside a scrolling page (unlimited height)                                      | Turn off `page.scroll`; let the ListView/Column scroll instead (Example 04) |
| Red box: *"…positioned absolutely… inside Stack control only"* | `left`/`top`/`right`/`bottom` on a control that isn't a direct child of a Stack | Move the control into a Stack, or use `padding`/`margin`/`alignment`        |
| A Stack covers the controls after it                           | Stack has only positioned children, so it has no size                           | Give the Stack a `height` (and `width` if needed)                           |
| `VerticalDivider` is invisible                                 | The Row has no height                                                           | Put the Row in a Container with a `height`                                  |
| Items in a `Row(wrap=True)` stack one per line                 | The wrapping Row is inside another Row                                          | Give it its own line (a Column/page child), not a Row's child               |
| `TypeError: … unexpected keyword argument 'controls'`          | `Container` holds **one** control                                               | `content=ft.Column(controls=[...])`                                         |
| Cards don't line up with other content                         | Cards have a default margin                                                     | `margin=0`                                                                  |
| Content hidden under the notch or status bar                   | No SafeArea                                                                     | Wrap the screen in `ft.SafeArea(content=...)`                               |
| Layout fine on your laptop, broken on a phone                  | Hard-coded `width=` values                                                      | Use `expand`, `wrap`, `max_extent`; test at phone width                     |

---

## 4. Exercise: Recipe screen

**Goal:** reproduce a real screen from a picture. This is how most UI work starts: a designer hands you a mockup.

| Target (phone view)                                     | Target (full length)                                    |
| ------------------------------------------------------- | ------------------------------------------------------- |
| ![Recipe screen, phone view](exercise/target_phone.png) | ![Recipe screen, full length](exercise/target_full.png) |

Start from [`exercise/recipe_screen.py`](exercise/recipe_screen.py). The recipe data, a `round_icon_button()` helper and `xray()` are provided. The file **runs as it is**: unfinished parts show as grey boxes with an ✗ (`ft.Placeholder`), so you can see the layout take shape.

```bash
flet run exercise/recipe_screen.py
```

### Part A: Plan (before coding)

On paper or in a text file, draw the target as **rectangles**, then write the **control tree**, as in [section 1.1](#11-think-in-rectangles). Here's the start:

```text
SafeArea
└── Column
    ├── ??? (scrolls, fills the height above the bar)
    │   ├── hero: Stack
    │   │   ├── image Container (left/top/right/bottom = 0)
    │   │   ├── ...
    │   └── details: Container (padding)
    │       └── Column
    │           ├── Row of 3 info boxes
    │           ├── ...
    └── bottom bar: ...
```

### Part B: Build it

Complete `TODO 1`–`TODO 8`. The docstring of each function says what to build.

| TODO | Function             | Layout skill                                             |
| ---- | -------------------- | -------------------------------------------------------- |
| 1    | `hero()`             | Stack, positioned children, gradient scrim, image        |
| 2    | `info_box()`         | Container decoration; boxes that share width **equally** |
| 3    | `tag()`              | Padding, border, radius                                  |
| 4    | `section_header()`   | Left/right alignment **without fixed widths**            |
| 5    | `ingredients_card()` | Card, Dividers **between** rows only                     |
| 6    | `step()`             | Long text that **wraps**; cross-axis alignment           |
| 7    | `bottom_bar()`       | Two buttons sharing the width                            |
| 8    | `main()`             | **Fixed bottom bar**, scrolling content, SafeArea        |

Tips:

- Do the TODOs in order and re-run after each one. Keep `flet run` open: it reloads when you save.
- Stuck? Set `XRAY = True` at the top of the file.
- You don't need to match colours or pixel sizes exactly. You **do** need to match the **structure and behaviour**: what is fixed, what expands, what wraps, what scrolls.

### What to submit

1. `recipe_screen.py`
2. Your Part A drawing and control tree (photo or text)
3. Three screenshots, ideally from a phone: top of the screen, scrolled to the bottom, and with `XRAY = True`
4. Short answers:
   - **a.** In TODO 2, what did you use to make the three boxes equal width, and why is that better than `width=110`?
   - **b.** In TODO 6, what happens to a long step if you remove `expand=True` from the text? Explain why, using the rule in section 1.3.
   - **c.** In TODO 8, why must `page.scroll` be turned off for the bottom bar to stay fixed?

### Grading checklist

- [ ] Part A tree submitted and matches the code
- [ ] Hero: image fills the box, readable title bottom-left, buttons top-left and top-right
- [ ] Info boxes share the width equally (check on a narrow and a wide window)
- [ ] Tags wrap onto a second line
- [ ] Section headers: title left, note right, no fixed widths
- [ ] Ingredient lines: name left, amount right, dividers only between lines
- [ ] Steps: long text wraps; the number stays at the top
- [ ] Bottom bar stays fixed while the content scrolls
- [ ] Content inside a SafeArea
- [ ] No hard-coded widths except where the target clearly needs one
- [ ] Written answers

**Stretch (optional):**
- Make the ♡ button toggle to ♥ (Module 02, Example 03).
- Give each ingredient a `Checkbox` so the cook can tick items off.
- On a wide window, keep the content at most 600 px wide and centred. (Hint: a Container with `width=600` inside a Row with `alignment=CENTER`… but what happens on a phone? Find a better way, or wait for Module 08.)

---

## 5. Review questions

1. What is the main axis of a `Column`? Which property aligns children along it, and which aligns them across it?
2. What is the difference between `padding` and `margin`?
3. Three children in a Row have `expand=1`, `expand=3` and a fixed `width=100`. The Row is 500 px wide. How wide is each? (Ignore spacing.)
4. Why does `expand=True` do nothing inside a page with `page.scroll` set?
5. How do you put text over an image so it stays readable?
6. A Stack only contains positioned children. What goes wrong, and how do you fix it?
7. When would you use `GridView(max_extent=…)` instead of `GridView(runs_count=…)`?
8. Why does a `VerticalDivider` sometimes not appear?
9. What does `SafeArea` protect your content from?

---

## 6. Key terms

| Term                       | Meaning                                                                       |
| -------------------------- | ----------------------------------------------------------------------------- |
| **Main axis / cross axis** | The direction a Row/Column lays out its children / the other direction        |
| **Box model**              | Margin → border → padding → content, from outside in                          |
| **Expand (flex)**          | A child that takes a share of the leftover space, by its `expand` number      |
| **Constraints**            | The min/max size a parent allows a child ("limits go down, sizes come up")    |
| **Positioned child**       | A Stack child with `left`/`top`/`right`/`bottom`                              |
| **Scrim**                  | A dark gradient behind text on an image, to keep it readable                  |
| **Wrap**                   | Children flow onto a new line when they don't fit                             |
| **Safe area**              | The part of the screen not covered by the notch, status bar or home indicator |
| **Placeholder**            | A box with an ✗ that stands in for a control you haven't built yet            |

---

## 7. Completion checklist

- [ ] Ran Examples 01–08 and played with each playground
- [ ] Turned on X-ray in Example 07 and found the three things it asks for
- [ ] Did at least two **Try** items in Example 08
- [ ] Ran Example 08 on a phone
- [ ] Exercise submitted

**Next:** [Module 04: Events and callbacks](../T04-Events-and-Callbacks/). Clicks, changes, keyboard and gestures in depth, used to build a counter and dice roller.

## References

- [Flet controls reference](https://flet.dev/docs/controls/) (see the Layout group)
- [Flutter: Understanding constraints](https://docs.flutter.dev/ui/layout/constraints): the full version of section 1.3, with pictures
- [Material Design 3: Layout](https://m3.material.io/foundations/layout/understanding-layout/overview)
