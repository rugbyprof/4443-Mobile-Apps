<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L03
name: L03
title: Layouts and Containers
description: Construct mobile interfaces using nested layouts and flexible sizing.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 03 — Layouts and Containers

<center><img src="./images/progress-03.svg" width="600"></center>

> Estimated time: 90–120 minutes. Prerequisites: Lessons 00–02.

## Learning objectives

- Identify main and cross axes in rows and columns.
- Distinguish padding, margin, and spacing.
- Allocate available space with `expand`.
- Select appropriate scrolling and grid controls.
- Decompose a mobile screen into a control tree and reusable components.

## Setup

Reuse the environment from Lesson 00. If needed, install `python -m pip install -r requirements.txt`. Record `flet --version`. Run each example independently, e.g. `flet run examples/01_axes.py`. For browser viewport testing use `flet run --web examples/01_axes.py` and the browser device toolbar.

## 1. Think in rectangles

![Layout types illustration](./images/layout-types.svg)

A layout is a set of rules for allocating space to children. Before writing code, draw the regions of the screen. A dashboard might contain a heading, two rows of metrics and an activity list.

```mermaid
flowchart TD
    P[Page] --> A[AppBar]
    P --> C[Column]
    C --> H[Heading]
    C --> R1[Row]
    C --> R2[Row]
    C --> L[Activity section]
    R1 --> T[Temperature card]
    R1 --> U[Humidity card]
    R2 --> V[Light card]
    R2 --> W[Battery card]
```

A Container wraps one content control; a Row or Column holds a collection of controls. Nesting these objects is composition, not inheritance.

## 2. Rows, columns and axes

![Axes illustration](./images/axes.svg)

```text
Row:       main axis →
           [ A ] [ B ] [ C ]
           cross axis ↓

Column:    [ A ]   main axis ↓
           [ B ]
           [ C ]   cross axis →
```

| Property             | Row                  | Column               |
| -------------------- | -------------------- | -------------------- |
| alignment            | Horizontal main axis | Vertical main axis   |
| vertical_alignment   | Cross axis           | Not applicable       |
| horizontal_alignment | Not applicable       | Cross axis           |
| spacing              | Gap between children | Gap between children |

`START`, `CENTER`, `END`, `SPACE_BETWEEN`, `SPACE_AROUND` and `SPACE_EVENLY` are main-axis choices. Cross-axis choices include `START`, `CENTER`, `END` and `STRETCH`. Alignment requires spare space; a column that is only as tall as its children has no extra vertical space to distribute.

### Example 01 — Axes

[`examples/01_axes.py`](examples/01_axes.py)

```python
import flet as ft


def tile(label, expand=None):
    return ft.Container(width=72, height=52, expand=expand,
        bgcolor=ft.Colors.BLUE_700, border_radius=8,
        alignment=ft.Alignment(0, 0),
        content=ft.Text(label, color=ft.Colors.WHITE))


def main(page: ft.Page):
    page.title = "Axes"
    page.scroll = ft.ScrollMode.AUTO
    page.add(
        ft.Text("Row: main axis is horizontal"),
        ft.Row([tile("A"), tile("B"), tile("C")],
               alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
               vertical_alignment=ft.CrossAxisAlignment.CENTER),
        ft.Text("Column: main axis is vertical"),
        ft.Container(height=240, bgcolor=ft.Colors.BLUE_50,
            content=ft.Column([tile("A"), tile("B"), tile("C")],
                alignment=ft.MainAxisAlignment.SPACE_EVENLY,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER)))


if __name__ == "__main__":
    ft.run(main)
```

**Experiment:** Change SPACE_BETWEEN to CENTER, then change the column height. Explain why the results differ.

## 3. The box model

![Box model illustration](./images/box-model.svg)

```text
+-------------------- margin --------------------+
| +---------------- container -----------------+ |
| | padding                                    | |
| |    +----------- content -----------+       | |
| |    +-------------------------------+       | |
| +--------------------------------------------+ |
+------------------------------------------------+
```

Margin separates a container from surrounding content. Padding separates its content from its edges. Spacing belongs to a multi-child layout and separates its children. Border radius changes the shape, not the spacing.

### Example 02 — Box Model

[`examples/02_box_model.py`](examples/02_box_model.py)

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Box model"
    page.add(ft.Container(
        bgcolor=ft.Colors.BLUE_100, padding=20, margin=15,
        border_radius=12,
        content=ft.Container(bgcolor=ft.Colors.WHITE, padding=10,
                             content=ft.Text("Content", color=ft.Colors.BLACK))))


if __name__ == "__main__":
    ft.run(main)
```

**Experiment:** Change padding to 0, then margin to 0. Identify which region changes.

## 4. Flexible sizing

![Expand illustration](./images/expand.svg)

`expand` allocates available main-axis space in a Row or Column. For a 360-unit row with two flexible children and a 10-unit gap, 350 units remain. Weights 1 and 2 divide that space into approximately 117 and 233 units. Fixed children are accounted for first. This assumes no additional constraints or margins.

Avoid setting every width to the width of your own phone. Logical units are not necessarily physical pixels. Flexible sizing requires bounded space along the relevant axis; do not put vertically expanding children inside an unbounded scrolling column.

### Example 03 — Expand

[`examples/03_expand.py`](examples/03_expand.py)

```python
import flet as ft


def tile(label, expand=None):
    return ft.Container(width=72, height=52, expand=expand,
        bgcolor=ft.Colors.BLUE_700, border_radius=8,
        alignment=ft.Alignment(0, 0),
        content=ft.Text(label, color=ft.Colors.WHITE))


def main(page: ft.Page):
    page.title = "Flexible space"
    page.add(ft.Text("Equal shares"),
        ft.Row([tile("A", expand=1), tile("B", expand=1)]),
        ft.Text("One to two shares"),
        ft.Row([tile("A", expand=1), tile("B", expand=2)]),
        ft.Text("Fixed + flexible"),
        ft.Row([tile("Fixed"), tile("Rest", expand=1)]))


if __name__ == "__main__":
    ft.run(main)
```

**Experiment:** Resize the window. Change the weights from 1:2 to 1:3. Explain what happens after fixed widths and gaps are accounted for.

## 5. Layering with Stack

![Stack illustration](./images/stack.svg)

A Stack paints children in order, with later children above earlier ones. Position controls with `left`, `right`, `top`, and `bottom`. Use this for badges, overlays and image captions, not as a replacement for ordinary responsive layout.

### Example 04 — Stack

[`examples/04_stack.py`](examples/04_stack.py)

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Stack"
    page.add(ft.Stack(width=260, height=150, controls=[
        ft.Container(width=260, height=150, bgcolor=ft.Colors.BLUE_100,
                     border_radius=12),
        ft.Container(left=15, top=15, content=ft.Text("Sensor A", color=ft.Colors.BLACK)),
        ft.Container(right=12, top=12, bgcolor=ft.Colors.GREEN_700,
                     padding=8, border_radius=8,
                     content=ft.Text("ONLINE", color=ft.Colors.WHITE)),
        ft.Container(left=15, bottom=15, content=ft.Text("23.4 °C", size=30, color=ft.Colors.BLACK))]))


if __name__ == "__main__":
    ft.run(main)
```

**Experiment:** Move the ONLINE badge to the bottom right. Reverse two children and observe the painting order.

## 6. Scrolling with ListView

![List illustration](./images/list.svg)

A ListView is a scrolling collection. Give it bounded height, or expand it into the available height of a bounded parent. Keep the page itself non-scrolling in this example to avoid competing vertical scroll regions. A list comprehension creates the controls; it does not imply lazy Python object construction.

### Example 05 — List

[`examples/05_list.py`](examples/05_list.py)

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Scrollable list"
    page.add(ft.Text("Sensor history", size=24),
        ft.ListView(expand=True, spacing=8, controls=[
            ft.Container(padding=12, bgcolor=ft.Colors.BLUE_50,
                content=ft.Text(f"Reading {i}: {20 + i / 10:.1f} °C", color=ft.Colors.BLACK))
            for i in range(1, 101)]))


if __name__ == "__main__":
    ft.run(main)
```

**Experiment:** Change the number of readings to 1000. Scroll to the end. Explain why the heading remains visible.

## 7. GridView

![Grid illustration](./images/grid.svg)

A GridView arranges repeated items into a scrollable grid. `max_extent` controls the maximum cross-axis extent of a tile when using an extent-based grid; `child_aspect_ratio` controls width relative to height in a vertical grid. `spacing` and `run_spacing` separate tiles and rows. Fixed column counts are another option, but extent-based sizing adapts to changing widths.

### Example 06 — Grid

[`examples/06_grid.py`](examples/06_grid.py)

```python
import flet as ft


def tile(label, expand=None):
    return ft.Container(width=72, height=52, expand=expand,
        bgcolor=ft.Colors.BLUE_700, border_radius=8,
        alignment=ft.Alignment(0, 0),
        content=ft.Text(label, color=ft.Colors.WHITE))


def main(page: ft.Page):
    page.title = "Grid"
    page.add(ft.Text("Sensor stations", size=24),
        ft.GridView(expand=True, max_extent=150, child_aspect_ratio=1.2,
                    spacing=10, run_spacing=10, controls=[
            tile(f"Node {i}") for i in range(1, 21)]))


if __name__ == "__main__":
    ft.run(main)
```

**Experiment:** Resize the window. Change max_extent to 100 and observe the number of columns.

## 8. Putting it together: IoT dashboard

![Dashboard illustration](./images/dashboard.svg)

The dashboard uses a reusable card factory, two rows of flexible cards and one scrolling column. The values are simulated, not real sensor readings. Later modules can replace them with API results. The two-column design targets ordinary phone widths; extremely narrow screens or large accessibility text may require a single-column layout, which we revisit in Module 08.

### Example 07 — Dashboard

[`examples/07_dashboard.py`](examples/07_dashboard.py)

```python
import flet as ft


def sensor_card(label, value, unit, icon):
    return ft.Container(expand=1, padding=12, border_radius=12,
        bgcolor=ft.Colors.BLUE_50,
        content=ft.Column([
            ft.Icon(icon, color=ft.Colors.BLUE_700),
            ft.Text(label, color=ft.Colors.BLACK),
            ft.Text(f"{value} {unit}", size=20, weight=ft.FontWeight.BOLD,
                    color=ft.Colors.BLACK)], spacing=6))


def main(page: ft.Page):
    page.title = "IoT Dashboard"
    page.padding = 12
    page.appbar = ft.AppBar(title=ft.Text("Lab Monitor"))
    page.add(ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, controls=[
        ft.Text("Lab overview", size=26, weight=ft.FontWeight.BOLD),
        ft.Text("Simulated readings • Node 01"),
        ft.Row([sensor_card("Temperature", 23.4, "°C", ft.Icons.THERMOSTAT),
                sensor_card("Humidity", 48, "%", ft.Icons.WATER_DROP)]),
        ft.Row([sensor_card("Light", 620, "lx", ft.Icons.LIGHT_MODE),
                sensor_card("Battery", 86, "%", ft.Icons.BATTERY_FULL)]),
        ft.Divider(), ft.Text("Recent activity", size=20),
        *[ft.Container(padding=10, content=ft.Text(message)) for message in
          ["Node connected", "Temperature sampled", "Battery checked"]],
        ft.Text("Demo data — no hardware connected")]))


if __name__ == "__main__":
    ft.run(main)
```

**Experiment:** Draw the control tree. Add a third row of cards without duplicating the factory function.

## 9. Mini-lab — Campus Dashboard

![Campus illustration](./images/campus.svg)

Start with [exercises/starter.py](exercises/starter.py). Design a dashboard with four fictional campus metrics (open labs, available computers, upcoming events, and active projects). Draw a control tree first. Implement a reusable metric card factory, two rows with equal flexible widths, a heading and at least eight activity entries. Make the activity accessible by scrolling. Do not fetch live data yet.

### Acceptance tests

| Test                           | Expected result                               |
| ------------------------------ | --------------------------------------------- |
| Open at 360 logical units wide | No horizontal overflow at default text size   |
| Resize to 430 units            | Cards grow to fill available width            |
| Scroll to bottom               | All eight activities accessible               |
| Add another metric             | Factory reused, no copied card implementation |
| Inspect code                   | Separate card objects, clear nested layout    |

## 10. Troubleshooting

| Symptom                          | Check                                                    |
| -------------------------------- | -------------------------------------------------------- |
| Controls overflow horizontally   | Fixed widths, long text, padding and gaps                |
| Alignment seems ineffective      | Is there spare space on the relevant axis?               |
| List is invisible or unbounded   | Give it bounded height or expand inside a bounded parent |
| Unexpected gaps                  | Check margin, padding and spacing independently          |
| Overlay hides another control    | Check Stack child order and positions                    |
| Grid does not resize as expected | Check extent, aspect ratio and parent constraints        |

## 11. Review questions

1. What are the main and cross axes of a Column?
2. How do margin and padding differ?
3. Why might CENTER have no visible effect?
4. How is remaining width allocated to weights 2 and 3?
5. Why is a Stack inappropriate for an ordinary list of settings?
6. When should a ListView replace a Column?
7. What is the advantage of a card factory?
8. Why is a phone-sized desktop window not a real device test?

## 12. Completion checklist

- [ ] Run all seven examples.
- [ ] Experiment with axis alignment and spacing.
- [ ] Explain flexible sizing using a numerical example.
- [ ] Test the dashboard at two phone widths.
- [ ] Complete the mini-lab and draw its control tree.

## References

- [Flet controls](https://flet.dev/docs/controls/)
- [Flet documentation](https://flet.dev/docs/)

## Next lesson

Lesson 04 — Events and Callbacks: event objects, shared handlers, closures and event-driven application behavior.
