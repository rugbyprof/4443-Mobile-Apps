<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L09
name: L09
title: Navigation and Routing
description: Build multi-screen applications with routes, views, and shared state.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 09 — Navigation and Routing

<!-- progress:start -->
<p align="center"><img src="./images/progress-09.svg" width="600" alt="Tutorial series progress"></p>
<!-- progress:end -->

> Estimated time: 90–120 minutes. Prerequisites: Lessons 00–08.

## Learning objectives

Understand routes, views, navigation history, route parameters, adaptive navigation and state lifetime. Implement a multi-screen application with a safe fallback for unknown routes.

## 1. Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
flet run examples/01_switch_screen.py
```

Windows PowerShell: `.venv\Scripts\Activate.ps1`. Use `flet run --web examples/02_routes.py` to test browser navigation. Run examples separately. The examples use the imperative Flet routing API (`page.go`, `page.views`, `on_route_change`, `on_view_pop`); consult the installed version's documentation if these APIs change.

## 2. Vocabulary

| Term | Meaning |
|---|---|
| Page | Application session and host for controls/views |
| Screen | A logical UI destination |
| View | Flet container representing a screen in a view stack |
| Route | String identifying a destination |
| Navigation stack | Ordered views with the visible view on top |
| Deep link | Link directly to a destination rather than the home screen |

![Route map](images/routes.svg)

A route is not a Python file or a network endpoint. `/device/light` identifies a UI destination. It does not automatically fetch a sensor reading.

## 3. Switching content without routing

Start with a single column whose controls change when buttons are pressed. This is useful for simple tabs, but does not automatically create URL history or a back stack.

## 4. First example: content switching

The count lives in main, not in the screen factory. Returning home displays the retained count. Try the browser Back button: switching controls alone does not register a route.

```python
import flet as ft

def main(page: ft.Page):
    page.title = "Switch screens"
    count = 0
    body = ft.Column()
    def home(_=None):
        body.controls = [ft.Text(f"Visits to details: {count}"), ft.Button(content="Details", on_click=details)]
        page.update()
    def details(_):
        nonlocal count
        count += 1
        body.controls = [ft.Text("Details screen"), ft.Button(content="Home", on_click=home)]
        page.update()
    page.add(body)
    home()

if __name__ == "__main__":
    ft.run(main)
```

## 5. Routes and views

![Navigation stack](images/stack.svg)

`page.go()` changes the route and triggers the route handler. The handler builds a root view and, when necessary, a detail view. The pop handler returns to the parent. This is a deterministic parent stack, not a complete record of every visited screen. Browser history is separate; test both browser Back and the app bar Back button.

![Route dispatch](images/dispatch.svg)

```python
import flet as ft

def main(page: ft.Page):
    page.title = "Route stack"
    def change(e=None):
        page.views.clear()
        page.views.append(ft.View(route="/", controls=[ft.AppBar(title=ft.Text("Home")), ft.Button(content="Details", on_click=lambda _: page.go("/details"))]))
        if page.route != "/":
            page.views.append(ft.View(route=page.route, controls=[ft.AppBar(title=ft.Text("Details" if page.route == "/details" else "Not found")), ft.Text(page.route), ft.Button(content="Home", on_click=lambda _: page.go("/"))]))
        page.update()
    def pop(e):
        if len(page.views) > 1:
            page.go(page.views[-2].route)
    page.on_route_change = change
    page.on_view_pop = pop
    change()

if __name__ == "__main__":
    ft.run(main)
```

## 6. Route parsing and validation

Keep route parsing independent of Flet. This makes it testable without opening a window. Only known device IDs are accepted; unknown paths resolve to a fallback. The example uses exact paths, not query strings or percent-encoded IDs.

```python
from dataclasses import dataclass

DEVICES = {"temperature": "Temperature", "humidity": "Humidity", "light": "Light", "battery": "Battery"}

@dataclass(frozen=True)
class Route:
    screen: str
    device: str | None = None


def resolve(path: str) -> Route:
    if path in ("/", "/activity", "/settings"):
        return Route({"/": "dashboard", "/activity": "activity", "/settings": "settings"}[path])
    parts = path.split("/")
    if len(parts) == 3 and parts[:2] == ["", "device"] and parts[2] in DEVICES:
        return Route("device", parts[2])
    return Route("not_found")


def stack_for(path: str) -> list[str]:
    return ["/"] if path == "/" else ["/", path]
```

## 7. Passing identifiers

Pass a stable identifier in the route rather than a mutable object. Look up the object in the model. Do not put passwords, access tokens or sensitive information in URLs. This example uses content switching with route changes to isolate parameter parsing; the next complete app uses views.

```python
import flet as ft
from routes import resolve, DEVICES

def main(page: ft.Page):
    def render(e=None):
        route = resolve(page.route)
        page.controls = [ft.Text(f"Route: {page.route}", size=22)]
        if route.screen == "dashboard":
            page.controls.extend(ft.Button(content=name, data=key, on_click=open_device) for key, name in DEVICES.items())
            page.controls.append(ft.Button(content="Invalid device", on_click=lambda _: page.go("/device/unknown")))
        elif route.screen == "device":
            page.controls.append(ft.Text(DEVICES[route.device]))
        else:
            page.controls.append(ft.Text("No device at this address"))
        page.controls.append(ft.Button(content="Home", on_click=lambda _: page.go("/")))
        page.update()
    def open_device(e):
        page.go(f"/device/{e.control.data}")
    page.on_route_change = render
    render()

if __name__ == "__main__":
    ft.run(main)
```

## 8. Adaptive navigation

![Adaptive navigation](images/adaptive.svg)

A bottom bar is useful for a few primary destinations. A rail makes better use of wide screens. This example chooses a rail at 800 logical pixels, a teaching threshold rather than a universal device boundary. Selection survives resizing. This example uses local tab state, not route history.

```python
import flet as ft

TABS = ("Home", "Activity", "Settings")
ICONS = (ft.Icons.HOME, ft.Icons.HISTORY, ft.Icons.SETTINGS)

def main(page: ft.Page):
    selected = 0
    def select(e):
        nonlocal selected
        selected = e.control.selected_index
        render()
    def render(e=None):
        wide = (page.width or 0) >= 800
        body = ft.Column([ft.Text(TABS[selected], size=30)], expand=True)
        page.navigation_bar = None
        if wide:
            rail = ft.NavigationRail(selected_index=selected, on_change=select, destinations=[ft.NavigationRailDestination(icon=icon, label=name) for name, icon in zip(TABS, ICONS)])
            page.controls = [ft.Row([rail, body], expand=True)]
        else:
            page.navigation_bar = ft.NavigationBar(selected_index=selected, on_change=select, destinations=[ft.NavigationBarDestination(icon=icon, label=name) for name, icon in zip(TABS, ICONS)])
            page.controls = [body]
        page.update()
    page.on_resize = render
    render()

if __name__ == "__main__":
    ft.run(main)
```

## 9. Complete application: Lab Monitor

![Shared model](images/state.svg)

The dashboard, details, activity and settings all use one session-local DashboardState. Sampling changes the model; navigation changes the presentation. The final example uses a bottom bar at all widths to keep route handling simple; adaptive navigation is demonstrated separately. Sensor readings are simulated. Settings and readings are not persisted across restarts. Rebuilding views is simple but may lose scroll position or input focus; production apps should preserve transient UI state where needed.

```python
import flet as ft
from routes import DEVICES, resolve, stack_for
from sensor_model import DashboardState, SENSORS

TABS = ("/", "/activity", "/settings")
LABELS = ("Dashboard", "Activity", "Settings")
ICONS = (ft.Icons.HOME, ft.Icons.HISTORY, ft.Icons.SETTINGS)
UNITS = {name: unit for name, _, unit, _, _ in SENSORS}

def main(page: ft.Page):
    page.title = "Lab Monitor"
    state = DashboardState()
    dark = False

    def navigate(e):
        page.go(TABS[e.control.selected_index])

    def sample(e):
        state.sample(DEVICES[e.control.data])
        render()

    def refresh(e):
        state.refresh()
        render()

    def reset(e):
        state.reset()
        render()

    def theme(e):
        nonlocal dark
        dark = e.control.value
        render()

    def open_device(e):
        page.go(f"/device/{e.control.data}")

    def screen(path):
        route = resolve(path)
        if route.screen == "dashboard":
            tiles = []
            for key, name in DEVICES.items():
                tiles.append(ft.Container(col={"xs": 12, "sm": 6, "xl": 3}, padding=16, border_radius=12, border=ft.border.all(1, ft.Colors.OUTLINE), content=ft.Column([ft.Text(name), ft.Text(f"{state.readings[name]} {UNITS[name]}", size=24), ft.Button(content="Details", data=key, on_click=open_device)])))
            return [ft.Text(f"Samples: {state.samples}"), ft.ResponsiveRow(tiles), ft.Button(content="Refresh all", on_click=refresh)]
        if route.screen == "device":
            name = DEVICES[route.device]
            return [ft.Text(name, size=28), ft.Text(f"{state.readings[name]} {UNITS[name]}", size=24), ft.Button(content="Sample", data=route.device, on_click=sample)]
        if route.screen == "activity":
            return [ft.Text("Activity history", size=24), *[ft.Text(line) for line in state.activity]] if state.activity else [ft.Text("No activity yet")]
        if route.screen == "settings":
            return [ft.Switch(label="Dark mode", value=dark, on_change=theme), ft.Button(content="Reset readings", on_click=reset)]
        return [ft.Text("Route not found"), ft.Button(content="Dashboard", on_click=lambda _: page.go("/"))]

    def render(e=None):
        page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT
        page.views.clear()
        for path in stack_for(page.route):
            route = resolve(path)
            selected = TABS.index(path) if path in TABS else 0
            title = DEVICES[route.device] if route.device else route.screen.replace("_", " ").title()
            bar = ft.NavigationBar(selected_index=selected, on_change=navigate, destinations=[ft.NavigationBarDestination(icon=icon, label=label) for icon, label in zip(ICONS, LABELS)])
            page.views.append(ft.View(route=path, appbar=ft.AppBar(title=ft.Text(title)), navigation_bar=bar, controls=[ft.SafeArea(content=ft.Column(screen(path), scroll=ft.ScrollMode.AUTO, expand=True), expand=True)]))
        page.update()

    def pop(e):
        if len(page.views) > 1:
            page.go(page.views[-2].route)

    page.on_route_change = render
    page.on_view_pop = pop
    render()

if __name__ == "__main__":
    ft.run(main)
```

## 10. Navigation policy and testing

The example uses a shallow hierarchy: root plus one destination. Primary destinations return to root on app-bar Back. A deeper hierarchy might use `/devices/room-a/light` and build each parent view. Do not assume that popping a view and changing the route are independent actions: keep them synchronized. Avoid appending duplicate views on every route event.

| Test | Expected result |
|---|---|
| Launch `/` | Dashboard |
| Open Light | `/device/light`, correct reading |
| Sample then Back | Updated reading and sample count retained |
| Activity | New sample in history |
| Settings → dark mode → dashboard | Theme retained |
| Open `/device/unknown` in browser | Not found view, Home button |
| Browser refresh | New session may reset in-memory state |
| Resize adaptive example 390 → 1024 → 390 | Selected tab retained |
| App bar Back at detail | Dashboard |
| Browser Back/Forward | Correct route rendering; inspect platform history behavior |

```bash
python -m unittest discover -s tests -v
```

These tests validate pure route and state logic, not actual browser or mobile navigation.

## 11. Mini-lab: Equipment checkout

Extend `exercises/starter.py` into a multi-screen application.

- Dashboard `/`: show equipment counts and total checked out.
- Detail `/equipment/<id>`: checkout and return buttons for one item.
- History `/history`: list successful actions newest first.
- Unknown route or ID: helpful fallback with Home action.
- Keep counts and history in a session-local model; no negative counts.
- Use a shared handler with `data` for item IDs; avoid late binding.
- Implement root/detail view stack and back navigation.
- Add bottom navigation for primary destinations; optional rail on wide screens.
- Test direct links, repeated navigation, return at zero, and resize.

Submit source, three screenshots, and a short explanation of where state lives. Include at least four pure Python tests for valid routes, invalid IDs, checkout/return and state preservation.

## 12. Common mistakes

| Mistake | Fix |
|---|---|
| Reinitialize model in route handler | Create model once in main |
| Append views without clearing/reconciling | Build deterministic stack or maintain explicit history |
| Trust arbitrary route parameters | Validate against known IDs |
| Use selected tab as sole source of route truth | Derive selection from current route in routed apps |
| Assume navigation persists data | Persistence is a separate concern |
| Assume browser and app back are identical | Test both on target platforms |

## 13. Review questions

1. What is the difference between a route and a view?
2. Why is a stable device ID preferable to a display label in a route?
3. Why should a route handler not create a new DashboardState?
4. What is the difference between hierarchical back and chronological browser history?
5. What happens to a draft form if its view is rebuilt? How could you preserve it?
6. Why does an unknown route need a fallback?

## References

- [Flet documentation](https://flet.dev/docs/)
- [Flet GitHub repository](https://github.com/flet-dev/flet)

Next: Lesson 10 — Dynamic Content.
