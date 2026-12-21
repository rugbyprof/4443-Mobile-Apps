<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L08
name: L08
title: Responsive Design
description: Adapt layouts to available space while preserving application state.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 08 — Responsive Design

<!-- progress:start -->
<p align="center"><img src="./images/progress-08.svg" width="600" alt="Tutorial series progress"></p>
<!-- progress:end -->

> Estimated time: 90–120 minutes. Prerequisites: Lessons 00–07.

## Learning objectives

- Distinguish logical pixels from physical pixels and viewport from screen size.
- Use flexible sizing, responsive rows, breakpoints, wrapping and safe areas.
- Preserve state across resizing and test layouts systematically.

## 1. Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
flet run examples/01_viewport.py
```

On Windows PowerShell use `.venv\Scripts\Activate.ps1`. For browser testing use `flet run --web examples/01_viewport.py` and the browser developer tools device toolbar. Resize the desktop window too. A browser emulator is not a substitute for a physical phone.

## 2. Available space, not device names

![Responsive layout comparison](images/breakpoints.svg)

A viewport is the available area for an application. A logical pixel is a layout unit; a high-density display may use multiple physical pixels per logical pixel. A 390-logical-pixel phone with device pixel ratio 3 may have 1170 physical pixels across. Do not use physical resolution as a layout breakpoint. Orientation is the relationship between width and height; a landscape phone may still be narrower than a tablet. Browser chrome, keyboard, split screen and window resizing can change usable space.

Run the viewport inspector and resize the window. `page.width` and `page.height` describe the page; `page.on_resize` lets a handler respond to size changes. Nested containers may have less space than the page itself. Prefer layout constraints over global width when arranging nested content.

## 3. Fixed versus flexible sizing

A fixed width reserves a particular amount of space. `expand=True` lets a child consume remaining space along the parent Row or Column's main axis. Numeric expand values distribute remaining space proportionally. Neither guarantees that intrinsically large content will fit. Use `Row(wrap=True)` for action groups, and allow long labels to wrap. Avoid hard-coded phone dimensions in production.

## 4. ResponsiveRow and breakpoints

![Twelve column grid](images/grid.svg)

Flet's ResponsiveRow uses a twelve-column grid by default. A child's `col` determines its span. Breakpoint maps carry the last specified span forward until a new breakpoint applies. Spacing separates children; run_spacing separates rows. Default breakpoint names and minimum widths are commonly:

| Key | Minimum width (logical px) |
|---|---:|
| xs | 0 |
| sm | 576 |
| md | 768 |
| lg | 992 |
| xl | 1200 |
| xxl | 1400 |

These are framework defaults, not universal device categories. Consult the installed Flet version if customizing them. The pure Python policy in `layout_policy.py` uses an illustrative 600 threshold, distinct from the default sm threshold of 576; do not mix the two policies without explicitly configuring matching breakpoints.

```python
ft.Container(col={"xs": 12, "sm": 6, "xl": 3}, content=ft.Text("Sensor"))
```

At xs, one card fits per row; at sm, two; at xl, four. A span is a fraction of the available grid, not a pixel width. ResponsiveRow handles wrapping without a resize callback. Try changing spans to 4 and 8 and predict the result before running.

## 5. Adaptive arrangements

Responsive design changes sizes and wrapping; adaptive design can change the arrangement or controls themselves. The distinction is useful, not absolute. Example 04 moves a menu above the content on narrow screens and alongside it on wider screens. The TextField is the same object, so resizing need not discard its draft. Real navigation and routing arrive in Lesson 09.

## 6. Safe areas and scrolling

![Safe area diagram](images/safe-area.svg)

A safe area avoids system UI insets such as status bars and gesture areas. It does not guarantee that every keyboard or overlay is handled automatically. Test on a real device. Scroll vertically when content exceeds the viewport; avoid nesting multiple vertical scroll regions unless there is a clear reason. Example 05 uses an expanding SafeArea and a scrolling Column. In the dashboard, the page owns scrolling instead.

## 7. Preserve state while resizing

![State and layout](images/state.svg)

```mermaid
flowchart LR
    A[User action] --> B[Domain state]
    B --> C[Render controls]
    D[Available width] --> E[Responsive layout]
    C --> E
```

A resize is not a new session. Do not recreate the DashboardState in a resize handler. Keep sensor readings, sample count and history separate from visual layout. Use automatic reflow for purely geometric changes; use resize handlers only when the behavior genuinely needs them. Resize callbacks can fire frequently, so avoid network calls or expensive computations on each event.

## 8. Project: Responsive Lab Monitor

![Dashboard mockup](images/dashboard.svg)

The dashboard carries forward the state model and design tokens from Lesson 07. The fixed pairs of cards become a ResponsiveRow. Action buttons wrap, content scrolls, and a SafeArea wraps the content. Sensor readings are simulated. Theme and sensor actions rebuild the view, but resizing itself uses automatic reflow. Rebuilding controls can affect focus or scroll position in more complex applications; keep persistent input controls when needed.

### Example: `01_viewport.py`

Inspect logical dimensions and orientation.

```bash
flet run examples/01_viewport.py
```

```python
import flet as ft
from layout_policy import orientation

def main(page: ft.Page):
    page.title = "Viewport inspector"
    info = ft.Text(size=24)
    def resize(_event=None):
        w, h = page.width, page.height
        info.value = (f"{w:.0f} × {h:.0f} logical px — {orientation(w, h)}"
                      if w is not None and h is not None else "Waiting for dimensions")
        page.update()
    page.on_resize = resize
    page.add(info)
    resize()

if __name__ == "__main__":
    ft.run(main)
```

### Example: `02_flexible.py`

Compare fixed and flexible widths.

```bash
flet run examples/02_flexible.py
```

```python
import flet as ft

def main(page: ft.Page):
    page.title = "Flexible sizing"
    page.add(ft.Row([
        ft.Container(content=ft.Text("Fixed 80"), width=80, bgcolor=ft.Colors.BLUE_100, padding=8),
        ft.Container(content=ft.Text("Remaining space"), expand=True, bgcolor=ft.Colors.GREEN_100, padding=8),
    ]))

if __name__ == "__main__":
    ft.run(main)
```

### Example: `03_responsive_row.py`

Resize a grid of eight cards.

```bash
flet run examples/03_responsive_row.py
```

```python
import flet as ft

def main(page: ft.Page):
    page.title = "Responsive grid"
    page.scroll = ft.ScrollMode.AUTO
    page.add(ft.ResponsiveRow([
        ft.Container(content=ft.Text(f"Card {i+1}", color=ft.Colors.BLACK),
                     col={"xs": 12, "sm": 6, "xl": 3},
                     bgcolor=ft.Colors.BLUE_100, padding=20, border_radius=12)
        for i in range(8)
    ], spacing=12, run_spacing=12))

if __name__ == "__main__":
    ft.run(main)
```

### Example: `04_adaptive.py`

Move a menu without replacing the draft field.

```bash
flet run examples/04_adaptive.py
```

```python
import flet as ft

def main(page: ft.Page):
    page.title = "Adaptive layout"
    page.scroll = ft.ScrollMode.AUTO
    draft = ft.TextField(label="Notes — resize without losing this text")
    menu = ft.Container(content=ft.Text("Overview / Devices / Activity"), padding=12)
    layout = ft.ResponsiveRow([
        ft.Container(content=menu, col={"xs": 12, "md": 3}),
        ft.Container(content=draft, col={"xs": 12, "md": 9}),
    ])
    page.add(layout)

if __name__ == "__main__":
    ft.run(main)
```

### Example: `05_safe_area.py`

Scroll content inside a safe area.

```bash
flet run examples/05_safe_area.py
```

```python
import flet as ft

def main(page: ft.Page):
    page.title = "Safe area and scrolling"
    page.add(ft.SafeArea(content=ft.Column([
        ft.Text("Activity", size=26),
        *[ft.Text(f"Activity entry {i+1}") for i in range(40)]
    ], scroll=ft.ScrollMode.AUTO, expand=True), expand=True))

if __name__ == "__main__":
    ft.run(main)
```

### Example: `06_dashboard.py`

Run the complete responsive dashboard.

```bash
flet run examples/06_dashboard.py
```

```python
import flet as ft
from sensor_model import DashboardState, SENSORS
from design_tokens import LIGHT, DARK, SPACE, battery_status
from styles import heading, body, caption, card, apply_palette

def main(page: ft.Page):
    page.title = "Responsive Lab Monitor"
    page.scroll = ft.ScrollMode.AUTO
    state = DashboardState()
    dark = False
    def toggle(_event):
        nonlocal dark
        dark = not dark
        render()
    def sample(e):
        state.sample(e.control.data)
        render()
    def refresh(_event):
        state.refresh()
        render()
    def reset(_event):
        state.reset()
        render()
    def render():
        palette = DARK if dark else LIGHT
        page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT
        apply_palette(page, palette)
        label, role = battery_status(state.readings['Battery'])
        cards = []
        for name, _, unit, _, _ in SENSORS:
            tile = card(ft.Column([
                caption(name, palette),
                heading(f"{state.readings[name]} {unit}", palette),
                ft.Button(content="Sample", data=name, on_click=sample)
            ], spacing=6), palette)
            tile.col = {"xs": 12, "sm": 6, "xl": 3}
            cards.append(tile)
        page.controls = [ft.SafeArea(content=ft.Column([
            heading("Lab Monitor", palette),
            caption(f"Simulated readings · {state.samples} samples", palette),
            ft.Text(label, color=getattr(palette, role)),
            ft.ResponsiveRow(cards, spacing=SPACE, run_spacing=SPACE),
            ft.Row([ft.Button(content="Refresh all", on_click=refresh),
                    ft.Button(content="Reset", on_click=reset),
                    ft.Button(content="Light mode" if dark else "Dark mode", on_click=toggle)], wrap=True),
            heading("Activity", palette),
            *[body(line, palette) for line in state.activity]
        ]))]
        page.update()
    render()

if __name__ == "__main__":
    ft.run(main)
```

## 9. Testing matrix

Use the available content width, not just the device preset. Page padding may shift the viewport width at which a nested row crosses a breakpoint.

| Viewport (logical px) | Expected behavior |
|---|---|
| 320 × 568 | Single column; no horizontal clipping |
| 390 × 844 | Single column; actions wrap |
| 844 × 390 | Multiple columns if space permits; vertical scrolling |
| 768 × 1024 | Two columns |
| 1024 × 768 | Two columns |
| 1440 × 900 | Four columns |

Check widths just below and above 576 and 1200 at the row itself. Test both themes, long labels, keyboard visibility, orientation changes, and large text settings. Sample a sensor before resizing and verify the count and history survive. Use keyboard navigation on desktop and touch on a phone.

## 10. Mini-lab: Responsive Equipment Checkout

Refactor the equipment checkout from earlier lessons. Start with `exercises/starter.py` or reuse your previous solution. Build four equipment cards with checkout and return buttons. Use a single model for counts and derive the total. Never allow negative counts. Use spans 12, 6, and 3 for narrow, medium, and wide layouts. Add a wrapping action row, a safe area, scrolling and semantic status text. Preserve state during resize. Test at 320, 768 and 1440 logical pixels; submit source, three screenshots and a short explanation of your breakpoint choices. Include at least one test of nonnegative counts.

## 11. Automated checks

```bash
python -m unittest discover -s tests -v
```

The pure Python tests check the illustrative layout policy, orientation, and that querying that policy does not mutate sensor state. They do not test actual Flet rendering or prove that the UI preserves state; perform the manual matrix above.

## Common mistakes

| Mistake | Better approach |
|---|---|
| Hardcode one phone width | Use available layout constraints |
| Treat landscape as desktop | Measure width independently |
| Use expand as a breakpoint | Use ResponsiveRow spans |
| Recreate model on resize | Keep model outside layout logic |
| Put every control in a fixed-height box | Allow content to wrap and scroll |
| Test only a desktop browser | Include real-device tests |

## Review questions

1. Why is a physical pixel not necessarily a logical pixel?
2. How many cards of span 3 fit in a twelve-column grid?
3. Why might a page width of 600 not trigger a nested row's sm breakpoint?
4. When is a resize callback unnecessary?
5. What state should survive a rotation?
6. Why is SafeArea not a replacement for scrolling?

## Completion checklist

- [ ] Run all six examples.
- [ ] Predict and observe grid reflow.
- [ ] Complete the equipment checkout mini-lab.
- [ ] Test narrow, medium and wide layouts and both orientations.
- [ ] Verify state survives resizing.
- [ ] Run automated checks.

## References

- [Flet documentation](https://flet.dev/docs/)
- [ResponsiveRow](https://flet.dev/docs/controls/responsiverow/)
- [SafeArea](https://flet.dev/docs/controls/safearea/)

Next: Lesson 09 — Navigation and Routing.
