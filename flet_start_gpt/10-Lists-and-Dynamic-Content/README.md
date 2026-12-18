<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L10
name: L10
title: Dynamic Content
description: Generate interfaces from collections and implement search, sorting, and CRUD.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 10 — Dynamic Content

<!-- progress:start -->
<p align="center"><img src="./images/progress-10.svg" width="600" alt="Tutorial series progress"></p>
<!-- progress:end -->

> Estimated time: 90–120 minutes. Prerequisites: Lessons 00–09.

## Learning objectives

Generate controls from collections, implement search/filter/sort, use stable IDs, perform CRUD, and keep the model separate from the interface.

## 1. Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
flet run examples/01_generated.py
```

On Windows PowerShell activate with `.venv\Scripts\Activate.ps1`. Use `flet run --web examples/01_generated.py` for browser testing.

## 2. Data drives the interface

![Data-driven rendering](./images/pipeline.svg)

A static screen has a fixed set of controls. A dynamic screen creates controls from records. A record is data; a control is a representation of data. Never use the visible list as the only copy of the inventory.

```python
names = ["Temperature", "Humidity", "Light", "Battery"]
controls = [ft.Text(name) for name in names]
page.add(ft.Column(controls))
```

The comprehension creates a distinct Text object for every item. A component factory can return a whole card instead. Run `examples/01_generated.py`, add a fifth name, and observe the new control.

## 3. Collections and scrolling

![Collection layouts](./images/collections.svg)

`Column` arranges children vertically. `ListView` provides a scrollable list; `GridView` arranges children in a scrollable grid. Both require a bounded viewport (for example an expanding child of a bounded parent). Do not nest unbounded scrolling controls.

Run `examples/02_collections.py` and toggle the layout. `max_extent` controls the approximate maximum grid tile width. `child_aspect_ratio` is width divided by height. The example constructs both collections in advance; this is convenient for 50 records, not a strategy for millions. Flet can optimize rendering of list children, but constructing thousands of Python control objects still has a cost.

## 4. Stable identifiers

![Identity survives sorting](./images/identity.svg)

A list index is a position, not an identity. If a user sorts a list, index zero may refer to a different device. Store an immutable ID with each record and attach it to the button using `data=device.id`.

```python
ft.Button(content="Edit", data=device.id, on_click=edit)
```

```python
def edit(e):
    device = model.devices[e.control.data]
```

This also avoids the late-binding closure problem from Lesson 04. Names may repeat. UUIDs are convenient local identifiers, not authentication credentials. Do not regenerate IDs during rendering.

## 5. Model and projections

The model stores a dictionary of immutable `Device` records. A projection is a derived list of records matching the current view settings. It is not a second authoritative inventory.

```python
rows = model.select(query="lab", status="online", sort="name")
```

`casefold()` supports case-insensitive matching; `strip()` removes surrounding whitespace. Filtering uses a comprehension; sorting uses `sorted()` so the original collection is not reordered. A secondary ID key makes ties deterministic for the current records.

Run `examples/03_search.py`. Search for `LAB`, then `light`, then a nonexistent name. Clear the query. All original records should return.

## 6. CRUD

![CRUD cycle](./images/crud.svg)

| Operation | Model method | Interface action |
|---|---|---|
| Create | `add` | Register device |
| Read | `select` | Render matching devices |
| Update | `edit` | Save edited device |
| Delete | `remove` | Remove selected device |

The model validates names and device types. An edit replaces an immutable record but preserves its ID. The UI keeps a separate draft and editing ID. Cancel discards the draft; Save commits it. Removing the currently edited record clears the form. This lesson uses immediate deletion of simulated records; confirmation dialogs arrive in Lesson 11.

## 7. Render after mutations

```mermaid
flowchart LR
    A[User action] --> B[Validate and mutate model]
    B --> C[Filter and sort]
    C --> D[Build visible controls]
    D --> E[page.update]
```

A search or sort event changes the projection, not the model. The render function replaces only the list controls and updates the count. The form and search controls remain mounted, avoiding unnecessary loss of draft input. Rebuilding a list is reasonable for small collections but may reset scroll position or focus. For larger datasets consider pagination, incremental updates, and debounced searches; measure before optimizing.

## 8. Empty states

![Empty states](./images/empty.svg)

An empty inventory and a search returning no matches are different situations. Tell users which situation occurred. Do not delete data simply because a filter hides it. The summary shows visible versus total records.

## 9. Complete Lab Monitor inventory

Run `flet run examples/04_inventory.py`. This standalone inventory screen extends the Lab Monitor concept; it is not yet merged into Lesson 09's route stack. All records are simulated and session-local. Restarting the app restores the seed data. Networking and persistence come later.

Try registering a device with a duplicate name, editing one of the two, filtering offline devices, sorting by type, and removing a device. Confirm the correct record changes regardless of ordering. Try saving an empty name. The form should retain invalid input and show an error. If an edited device no longer matches the active filter, it disappears from the visible list but remains in the inventory.

### Source walkthrough

#### `examples/inventory.py`

```python
from dataclasses import dataclass, replace
from uuid import uuid4

KINDS = ("Temperature", "Humidity", "Light", "Battery")

@dataclass(frozen=True)
class Device:
    id: str
    name: str
    kind: str
    online: bool = True

class Inventory:
    def __init__(self):
        self.devices = {}

    def add(self, name, kind, online=True):
        name = name.strip()
        if not name or len(name) > 40 or kind not in KINDS:
            raise ValueError("Enter a name (1–40 characters) and valid type.")
        device = Device(uuid4().hex, name, kind, online)
        self.devices[device.id] = device
        return device

    def edit(self, device_id, name, kind, online):
        name = name.strip()
        if not name or len(name) > 40 or kind not in KINDS:
            raise ValueError("Enter a name (1–40 characters) and valid type.")
        self.devices[device_id] = replace(self.devices[device_id], name=name, kind=kind, online=online)

    def remove(self, device_id):
        del self.devices[device_id]

    def select(self, query="", status="all", sort="name"):
        query = query.strip().casefold()
        rows = [d for d in self.devices.values()
                if query in f"{d.name} {d.kind}".casefold()
                and (status == "all" or (status == "online" and d.online)
                     or (status == "offline" and not d.online))]
        keys = {"name": lambda d: (d.name.casefold(), d.id),
                "type": lambda d: (d.kind, d.name.casefold(), d.id)}
        return sorted(rows, key=keys[sort])

def seeded():
    inventory = Inventory()
    for name, kind, online in [("Lab A", "Temperature", True), ("Lab B", "Humidity", False),
                               ("Window", "Light", True), ("Robot", "Battery", True)]:
        inventory.add(name, kind, online)
    return inventory
```

#### `examples/04_inventory.py`

```python
import flet as ft
from inventory import seeded, KINDS

def main(page: ft.Page):
    page.title = "Lab Monitor — Device inventory"
    model = seeded()
    editing = None
    query = ft.TextField(label="Search devices", expand=True)
    status = ft.Dropdown(label="Status", value="all", options=[ft.DropdownOption(key=x, text=x.title()) for x in ("all", "online", "offline")], expand=True)
    order = ft.Dropdown(label="Sort", value="name", options=[ft.DropdownOption(key=x, text=x.title()) for x in ("name", "type")], expand=True)
    name = ft.TextField(label="Device name", max_length=40)
    kind = ft.Dropdown(label="Type", value=KINDS[0], options=[ft.DropdownOption(key=x, text=x) for x in KINDS])
    online = ft.Switch(label="Online", value=True)
    message = ft.Text("")
    heading = ft.Text("Register device", size=22)
    summary = ft.Text()
    listing = ft.ListView(expand=True, spacing=8)

    def render(e=None):
        rows = model.select(query.value or "", status.value, order.value)
        summary.value = f"Showing {len(rows)} of {len(model.devices)} devices"
        listing.controls = [card(d) for d in rows]
        if not rows:
            listing.controls = [ft.Text("No devices registered" if not model.devices else "No matching devices")]
        page.update()

    def clear_form():
        nonlocal editing
        editing = None
        name.value = ""
        kind.value = KINDS[0]
        online.value = True
        heading.value = "Register device"
        name.error_text = None

    def save(e):
        try:
            if editing is None:
                model.add(name.value or "", kind.value, online.value)
            else:
                model.edit(editing, name.value or "", kind.value, online.value)
        except ValueError as exc:
            name.error_text = str(exc)
            page.update()
            return
        clear_form()
        message.value = "Saved."
        render()

    def edit(e):
        nonlocal editing
        d = model.devices[e.control.data]
        editing = d.id
        name.value, kind.value, online.value = d.name, d.kind, d.online
        name.error_text = None
        heading.value = "Edit device"
        message.value = ""
        page.update()

    def remove(e):
        key = e.control.data
        model.remove(key)
        if editing == key:
            clear_form()
        message.value = "Device removed."
        render()

    def cancel(e):
        clear_form()
        message.value = ""
        page.update()

    def card(d):
        return ft.Container(padding=12, border_radius=8, border=ft.border.all(1, ft.Colors.OUTLINE),
            content=ft.Column([ft.Text(d.name, size=20), ft.Text(f"{d.kind} · {'Online' if d.online else 'Offline'}"),
                ft.Row([ft.Button(content="Edit", data=d.id, on_click=edit),
                        ft.Button(content="Remove", data=d.id, on_click=remove)], wrap=True)]))

    query.on_change = render
    status.on_change = render
    order.on_change = render
    page.add(ft.SafeArea(expand=True, content=ft.Column([
        ft.Text("Device inventory", size=26), query,
        ft.Row([status, order]), summary,
        ft.Container(content=listing, height=220),
        heading, name, kind, online,
        ft.Row([ft.Button(content="Save", on_click=save), ft.Button(content="Cancel", on_click=cancel)], wrap=True), message
    ], scroll=ft.ScrollMode.AUTO, expand=True)))
    render()

if __name__ == "__main__":
    ft.run(main)
```

## 10. Testing the model

```bash
python -m unittest discover -s tests -v
```

Tests cover search, status, sort, stable identity, validation, non-destructive projections and session isolation. They do not test Flet rendering. Manually test at 360 and 800 logical pixels, including keyboard input and scrolling.

## 11. Mini-lab: Dynamic Equipment Checkout

Extend `exercises/starter.py` into a data-driven inventory. Add at least five initial equipment records. Each record has a stable ID, name and nonnegative quantity. Implement create, edit, delete, search, sort, and a filter for available equipment (quantity greater than zero). Checkout decrements quantity only when available; return increments it. Display visible count and total inventory quantity. Use reusable cards and shared handlers. Keep the model independent of Flet and preserve drafts during filtering. Provide distinct empty states. Use responsive or wrapping controls and test at narrow and wide widths.

Acceptance tests:

- Duplicate names have different IDs; editing after sorting changes only the selected record.
- Empty names and negative/noninteger quantities are rejected without losing draft input.
- Search is case-insensitive and clearing it restores hidden records.
- Checkout at zero does not produce negative inventory.
- Deleting the last record shows the empty inventory state.
- At least five pure Python unit tests pass.

Submit source, tests, and screenshots of the full list, filtered list and empty state.

## 12. Common mistakes

| Mistake | Correction |
|---|---|
| Using indexes as IDs | Attach stable record IDs |
| Sorting the visible controls | Sort records, then render |
| Filtering by deleting records | Derive a temporary projection |
| Recreating the entire page on each keystroke | Update only the result region |
| Treating local data as durable | Introduce persistence later |
| Creating callbacks with late-bound loop variables | Use control data or capture defaults |

## 13. Review questions

1. Why should a list index not identify a device?
2. What is the difference between filtering and deleting?
3. Why does `sorted()` help preserve the model?
4. What happens if an edited device no longer matches the filter?
5. How would pagination change the render pipeline?
6. Which state should survive a route transition? Which should survive a restart?

## References

- [Flet documentation](https://flet.dev/docs/)
- [Python sorting HOWTO](https://docs.python.org/3/howto/sorting.html)
- [Python dataclasses](https://docs.python.org/3/library/dataclasses.html)

Next: Lesson 11 — Dialogs.
