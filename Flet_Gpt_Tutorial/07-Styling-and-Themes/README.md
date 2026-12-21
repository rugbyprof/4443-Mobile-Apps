<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L07
name: L07
title: Styling and Themes
description: Build consistent, accessible interfaces using themes and reusable design tokens.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 07 — Styling and Themes

<center><img src="./images/progress-07.svg" width="600"></center>

> Estimated time: 90–120 minutes. Prerequisites: Lessons 00–06.

## Learning objectives

- Explain visual hierarchy and semantic color roles.
- Configure Material themes and switch light, dark and system modes.
- Centralize design tokens and reuse styled component factories.
- Calculate text contrast and communicate status without relying on color alone.
- Preserve application state while changing appearance.

## 1. Setup

From the lesson directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
flet run examples/01_visual_hierarchy.py
```

On Windows PowerShell activate with `.venv\Scripts\Activate.ps1`. Use `flet run --web examples/01_visual_hierarchy.py` for browser preview. Record `flet --version` when reporting issues.

## 2. Visual hierarchy

![Visual hierarchy](images/hierarchy.svg)

A design system is a set of shared decisions about appearance and interaction. Material Design is the design system underlying many Flutter and Flet controls. Hierarchy guides the eye: the screen title establishes context, the reading is prominent, supporting information is smaller, and the primary action is easy to find. Avoid making every label bold, large and colorful. If everything screams, nothing is important.

```python
ft.Text("Lab monitor", size=28, weight=ft.FontWeight.BOLD)
ft.Text("Temperature", size=16)
ft.Text("23.4 °C", size=32, weight=ft.FontWeight.BOLD)
```

Run `examples/01_visual_hierarchy.py`. Change sizes and weights. Which element attracts attention first? Try making the reading smaller than its label and compare. Sizes are logical layout units, not guaranteed physical pixels. Let text wrap rather than clipping important information.

## 3. Color roles

![Semantic palette](images/palette.svg)

| Role | Purpose |
|---|---|
| Primary | Important actions and emphasis |
| Surface | Page background |
| Card | Grouped content background |
| Text | Main readable content |
| Muted | Secondary information, still readable |
| Success | Successful or normal condition |
| Warning | Attention required |
| Error | Invalid or critical condition |

A role is a meaning, not a particular color. A dark theme may use a lighter primary color than a light theme. Pair foreground and background colors intentionally.

## 4. Material themes

Run `flet run examples/02_theme.py`.

```python
page.theme = ft.Theme(color_scheme_seed="#2454A4")
page.dark_theme = ft.Theme(color_scheme_seed="#93C5FD")
page.theme_mode = ft.ThemeMode.SYSTEM
```

A seed color guides Material's generated color scheme; it does not guarantee that every control uses that exact color. Theme mode chooses the light or dark theme; SYSTEM follows the platform preference. Explicit control colors override inherited appearance where applicable. A hardcoded white card will not automatically become dark merely because theme mode changes.

Experiment: switch themes, then change the system appearance while SYSTEM is selected. Compare a default TextField with a control whose foreground is explicitly set. Use theme defaults when possible; use explicit palette roles for custom surfaces.

## 5. Design tokens and component factories

![Token architecture](images/tokens.svg)

Design tokens are named, reusable design decisions. They are not CSS variables or a cascading stylesheet. In this lesson, `design_tokens.py` is pure Python and `styles.py` creates Flet controls. Keeping tokens independent makes them easy to test.

```python
SPACE = 12
RADIUS = 12
TITLE = 26
BODY = 16
```

The immutable Palette dataclass defines matching light and dark roles. `styles.py` uses those roles to build headings, body text and cards. Each factory call returns a new control; do not mount the same control instance in multiple places.

```python
def card(content, palette, expand=None):
    return ft.Container(content=content, bgcolor=palette.card,
                        padding=SPACE, border_radius=RADIUS,
                        expand=expand)
```

Run `flet run examples/03_tokens.py`. Change SPACE or RADIUS in the token file and restart. Both themes should retain consistent spacing. The example rebuilds its small control tree when the theme changes. This is simple for teaching but may lose focus, scroll position or draft input in larger interfaces. Updating existing controls is often preferable there.

## 6. Accessibility and contrast

![Contrast comparison](images/contrast.svg)

WCAG 2.2 AA specifies a minimum contrast ratio of 4.5:1 for normal text and 3:1 for large text (at least 18 pt regular or 14 pt bold in the WCAG definition). Do not assume a Flet size value maps directly to that definition. Aim for 4.5:1 for all instructional text. Important non-text UI boundaries and indicators generally need 3:1 against adjacent colors, subject to WCAG exceptions.

Contrast ratio = (Lighter luminance + 0.05) / (Darker luminance + 0.05). Relative luminance is calculated from linearized sRGB channels, not an average of raw RGB values. The supplied `contrast()` function implements this calculation for six-digit hex colors.

```bash
python -m unittest discover -s tests -v
```

The tests check the explicit palette text pairs, not every Material-generated color or every accessibility requirement. Inspect focus indicators, disabled controls, and actual rendered screens separately. Prefer generous touch targets (approximately 48 logical units as a Material guideline), readable labels, sufficient spacing, and layouts that tolerate larger text. Test with keyboard navigation and platform accessibility settings. A contrast test alone does not establish accessibility compliance.

## 7. Semantic status

![Status indicators](images/status.svg)

Run `flet run examples/04_semantic_status.py`. Move the battery slider through 64, 65, 69 and 70 percent. The fictional thresholds are critical below 65, warning from 65 through 69, and normal at 70 or above. The label changes along with color, so the meaning does not depend on color perception.

```python
label, role = battery_status(value)
status.value = f"{value:.0f}% — {label}"
status.color = getattr(LIGHT, role)
```

The status function is independent of Flet. A real application should derive thresholds from device specifications. Never infer battery health from these demonstration thresholds.

## 8. Complete application: Styled Lab Monitor

![Light and dark dashboard mockups](images/dashboard.svg)

Run `flet run examples/05_dashboard.py`. The mockup illustrates the intended visual hierarchy, not a verified screenshot.

```mermaid
flowchart LR
    E[Event] --> M[DashboardState]
    M --> R[Render]
    T[Design tokens] --> S[Style factories]
    S --> R
    R --> V[Flet controls]
    V --> E
```

The model from Lesson 05 is included unchanged. Theme preference is UI state, not sensor state. The render function selects a palette and creates controls from the current model. Sampling changes readings and activity; theme switching changes only appearance. Reset resets readings, not the theme. The dashboard intentionally uses explicit light/dark modes so custom colors stay synchronized; system mode was demonstrated separately using inherited Material colors.

### Manual acceptance tests

| Action | Expected result |
|---|---|
| Sample one sensor | Sample count increases by one |
| Refresh all | Sample count increases by four |
| Toggle theme | Readings, count and activity remain unchanged |
| Reset in dark mode | Default readings and zero samples; dark mode remains |
| Resize to 360 and 430 logical units | Check wrapping, scrolling and readable cards |
| Increase system text size | Inspect for clipping and inaccessible controls |

The two-column dashboard is intentionally simple. If it overflows on a narrow screen, document the issue; adaptive layouts are Lesson 08.

## 9. Mini-lab: Equipment checkout redesign

Refactor the checkout application from Lessons 04–05. Start from `exercises/starter.py` or reuse your previous model. Run the starter with `python exercises/starter.py` from the lesson root.

Requirements:

1. Display ESP32, Arduino and Raspberry Pi counts using reusable cards.
2. Provide checkout and return actions using a shared callback; prevent negative counts.
3. Calculate total checked out from the counts.
4. Provide light/dark switching without resetting counts.
5. Use centralized tokens for spacing, typography and custom colors.
6. Communicate zero availability or zero checked-out count using text, not color alone. Disable return when count is zero.
7. Test both themes and at least two viewport widths.
8. Submit source, two screenshots, and a short explanation of which state is domain state and which is UI state.

Stretch: create a second palette with a different visual identity; add a high-contrast mode; preserve focus when switching theme by updating existing controls instead of rebuilding the tree.

## 10. Troubleshooting

| Symptom | Likely cause / action |
|---|---|
| Dark text on dark card | Explicit color did not switch; use palette roles |
| Theme toggle resets counts | Model created inside render; move it into main |
| Controls look inconsistent | Duplicate styling; use factories and tokens |
| Import error | Run the example from its file path; verify venv |
| Text clips | Avoid fixed heights; allow wrapping and scrolling |
| Contrast test fails | Adjust foreground/background pair, not just one isolated color |

## 11. Review questions

1. What is the difference between a theme and a design token?
2. Why should semantic roles be independent of specific colors?
3. What happens to explicitly colored controls when theme mode changes?
4. Why does a factory return a fresh control each time?
5. Why is a theme preference UI state rather than domain state?
6. What does a contrast ratio measure?
7. Why is color alone insufficient to convey errors?
8. Why can rebuilding a control tree lose focus or draft input?
9. What does the palette test establish, and what does it not establish?
10. How would a third palette be added without modifying the sensor model?

## References

- [Flet documentation](https://flet.dev/docs/)
- [Material Design](https://m3.material.io/)
- [WCAG 2.2 contrast minimum](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)
- [WCAG use of color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html)

All SVG illustrations are local instructional assets. Application previews are mockups. Examples use simulated data and the dependency is intentionally unpinned pending a course-wide tested version baseline.
