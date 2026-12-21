<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L05
name: L05
title: Application State
description: Separate application data from graphical controls using Python state objects and predictable transitions.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 05 — Application State

<center><img src="./images/progress-05.svg" width="600"></center>

> Estimated time: 90–120 minutes. Prerequisites: Lessons 00–04.

## Learning objectives

By the end of this lesson, students can distinguish stored, derived and UI-only state; use closures, dictionaries and dataclasses; implement a render function; isolate per-session data; and test application logic independently of Flet.

## 1. What is state?

State is information that can change during an application's lifetime and influence its behavior or appearance. A shopping cart quantity, selected tab, sensor reading and pending network request are all examples. Configuration such as a fixed sensor unit is not necessarily mutable state.

| Category         | Example                        | Where it belongs          |
| ---------------- | ------------------------------ | ------------------------- |
| Domain state     | Equipment checkout count       | Python model              |
| Derived state    | Total checked out              | Computed from model       |
| UI-only state    | Whether a text field has focus | UI control or UI state    |
| Configuration    | Sensor units                   | Constants/configuration   |
| Persistent state | Saved preferences              | Storage layer (Lesson 14) |

Not every control property needs to be copied into a model. A temporary text field value can live in the control until the user submits it. The important question is which representation is authoritative.

## 2. Setup

Reuse the environment from Lesson 00 or create one in this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
flet run examples/01_control_state.py
```

On Windows PowerShell use `.venv\Scripts\Activate.ps1`. Add `--web` after `flet run` for browser testing. Use the same tested Flet version as previous lessons if your course has pinned one.

## 3. The tempting shortcut: controls as data

The first example reads the displayed text, converts it to an integer, increments it and writes it back. This works until the label changes to something like `Count: 3`. Now parsing the display fails. Formatting should not determine whether business logic works.

Run `flet run examples/01_control_state.py`. Change the initial label to `Count: 0` and predict the exception before clicking. Restore it afterward.

### Example: `01_control_state.py`

```python
import flet as ft

def main(page: ft.Page):
    label = ft.Text("0", size=30)
    def increment(_event):
        label.value = str(int(label.value) + 1)
        page.update()
    page.add(label, ft.Button(content="+1", on_click=increment))

if __name__ == "__main__":
    ft.run(main)
```

## 4. Local state and a render function

![Event, transition, render and synchronization cycle](images/state-flow.svg)

In example 02 the integer is authoritative. The label is a projection of that integer. `nonlocal` is required because `count += 1` rebinds the enclosing variable. Mutating `label.value` does not rebind `label`.

A render function reads the current state and synchronizes the relevant controls. It is not a Flet magic method; it is an ordinary function we define. Calling it twice with unchanged state should produce the same displayed values. Do not increment counters or sample sensors inside render.

Run example 02, click increment three times, then reset. Change the display format without changing the counter logic.

```mermaid
flowchart LR
    E[Event] --> T[State transition]
    T --> R[Render controls]
    R --> U[Update page]
    U --> W[Wait for next event]
    W --> E
```

This is a conceptual event cycle, not a claim that Flet uses a particular internal event loop implementation.

### Example: `02_local_state.py`

```python
import flet as ft

def main(page: ft.Page):
    count = 0
    label = ft.Text(size=30)
    def render():
        label.value = str(count)
        page.update()
    def increment(_event):
        nonlocal count
        count += 1
        render()
    def reset(_event):
        nonlocal count
        count = 0
        render()
    page.add(label, ft.Button(content="+1", on_click=increment),
             ft.Button(content="Reset", on_click=reset))
    render()

if __name__ == "__main__":
    ft.run(main)
```

## 5. Shared mutable state

Example 03 uses a dictionary shared by callbacks in one page. `state[key] += 1` mutates the dictionary; no `nonlocal` declaration is required. Replacing the entire dictionary with `state = {}` would require `nonlocal state` inside a nested function if the enclosing binding is intended.

The labels dictionary holds references to UI controls, not domain values. Keeping these dictionaries separate prevents confusion.

Try adding a third fruit to the initial state. The loop creates its label and button automatically. Why does the total require no new code?

### Example: `03_shared_state.py`

```python
import flet as ft

def main(page: ft.Page):
    state = {"apples": 0, "oranges": 0}
    labels = {key: ft.Text() for key in state}
    total = ft.Text(size=24)
    def render():
        for key, label in labels.items():
            label.value = f"{key}: {state[key]}"
        total.value = f"Total: {sum(state.values())}"
        page.update()
    def add(e):
        state[e.control.data] += 1
        render()
    for key in state:
        page.add(ft.Row([labels[key], ft.Button(content="Add", data=key, on_click=add)]))
    page.add(total)
    render()

if __name__ == "__main__":
    ft.run(main)
```

## 6. Derived state and invariants

![Stored quantity and price produce a derived total](images/derived-state.svg)

An invariant is a condition that must remain true after every valid transition. In a cart, quantity must be nonnegative. The total must equal quantity multiplied by price. Storing both quantity and total independently invites inconsistency.

Example 04 uses a dataclass with a computed `@property`. Prices are represented as integer cents to avoid accumulating binary floating-point rounding errors in monetary calculations. The display formats the result in dollars.

The minus button is disabled at zero for usability, but the model also enforces the rule. Never rely exclusively on a disabled button to protect an invariant.

Exercise: add a clear button and a derived `is_empty` property. Ensure the model never accepts a negative quantity.

### Example: `04_dataclass.py`

```python
from dataclasses import dataclass
import flet as ft

@dataclass
class Cart:
    quantity: int = 0
    unit_cents: int = 250

    @property
    def total_cents(self):
        return self.quantity * self.unit_cents

    def change(self, delta):
        self.quantity = max(0, self.quantity + delta)

def main(page: ft.Page):
    cart = Cart()
    quantity = ft.Text()
    total = ft.Text(size=24)
    minus = ft.Button(content="−1")
    def render():
        quantity.value = f"Quantity: {cart.quantity}"
        total.value = f"Total: ${cart.total_cents / 100:.2f}"
        minus.disabled = cart.quantity == 0
        page.update()
    def change(e):
        cart.change(e.control.data)
        render()
    minus.data = -1
    minus.on_click = change
    page.add(quantity, total, ft.Row([minus, ft.Button(content="+1", data=1, on_click=change)]))
    render()

if __name__ == "__main__":
    ft.run(main)
```

## 7. Dataclasses and mutable defaults

A dataclass generates useful methods such as `__init__` and `__repr__` from annotated fields. Type annotations document intended types but do not automatically validate all assignments at runtime.

```python
from dataclasses import dataclass, field

@dataclass
class State:
    readings: dict[str, float] = field(default_factory=dict)
    activity: list[str] = field(default_factory=list)
```

Each instance gets its own dictionary and list. Do not use a shared mutable class attribute as per-instance storage. Dataclasses reject common mutable field defaults such as `[]` and `{}`; `default_factory` is the appropriate solution.

## 8. Page/session isolation

![Separate state instances for two sessions](images/scope.svg)

A module-level mutable dictionary can be shared by multiple sessions within the same Python process. That may be intentional for a multiplayer application, but it is wrong for independent shopping carts. Instantiate per-session state inside `main(page)`.

Run `flet run --web examples/05_session_state.py`. Open the app in a separate browser session (for example a private window). Verify different demo instance IDs before comparing counts. Increment one counter and confirm the other remains unchanged. If the development server reconnects an existing session, open a fresh independent session instead.

Session-local state is not durable storage. Restarting the process can lose it. Multiple worker processes also do not automatically share Python globals. Shared persistent data and concurrency are later topics.

### Example: `05_session_state.py`

```python
import flet as ft
from uuid import uuid4

def main(page: ft.Page):
    session_label = uuid4().hex[:8]
    state = {"count": 0}
    label = ft.Text("0")
    def increment(_event):
        state["count"] += 1
        label.value = str(state["count"])
        page.update()
    page.add(ft.Text(f"Demo instance: {session_label}"), label,
             ft.Button(content="+1", on_click=increment))

if __name__ == "__main__":
    ft.run(main)
```

## 9. Complete application: stateful IoT dashboard

![Model, callback and view responsibilities](images/model-view.svg)

The dashboard from Lesson 04 stored readings primarily in label values. This version moves readings, activity and sample count into `DashboardState` in `examples/sensor_model.py`. That file imports no Flet code. The UI in `06_dashboard.py` constructs controls once, registers callbacks and renders model values after each transition.

![Stateful lab monitor application mockup](images/dashboard.svg)

*Illustrative mockup, not a runtime screenshot. Readings are simulated.*

```bash
flet run examples/06_dashboard.py
```

| Action            | Model transition                          | Expected display            |
| ----------------- | ----------------------------------------- | --------------------------- |
| Sample one sensor | Update one reading; increment samples     | New reading and count +1    |
| Refresh all       | Sample four sensors                       | Count +4                    |
| Reset             | Restore defaults; clear count and old log | Defaults, zero, reset entry |
| Battery below 70% | Derived warning becomes true              | Low battery                 |

The activity list retains eight entries. The sample count counts sensor samples, not button presses. A refresh-all action therefore counts as four samples. Random sampling may produce the same value twice; that is not a bug.

The model uses a random generator for simulation. `sample()` optionally accepts a generator, allowing reproducible tests. No hardware or network connection is required.

## 10. Testing without a graphical interface

```bash
python -m unittest discover -s tests -v
```

The supplied tests verify isolation, reset, valid sensor ranges, the battery threshold, bounded history and unknown sensor handling. These tests exercise the model, not the Flet interface. A passing model test does not prove that a button is wired correctly.

Manual UI test: sample one sensor, refresh all, reset, then repeat. Verify the sample count progresses 0 → 1 → 5 → 0. Check that only the intended sensor changes on an individual sample. Test on a phone-sized browser viewport and ensure the activity section scrolls.

## 11. Mini-lab: Equipment Checkout, revisited

Refactor the equipment checkout application from Lesson 04 using `exercises/starter.py`. This time the model is authoritative, and the view must never parse displayed text to determine quantities.

Requirements:

- Store counts for ESP32, Arduino and Raspberry Pi in a dataclass.
- Implement `change(name, delta)` and `reset()` in the model.
- Prevent negative counts even when the model is called directly.
- Compute the total using a property rather than storing a second counter.
- Create one label and two buttons per equipment type using a loop.
- Use shared handlers with `data=(name, delta)` or separate shared add/remove handlers.
- Implement `render()` to synchronize labels, total and disabled return buttons.
- Keep state inside `main()` and test independent instances.

Acceptance tests:

| Action                    | Expected counts (ESP32, Arduino, Pi) | Total |
| ------------------------- | ------------------------------------ | ----: |
| Start                     | 0, 0, 0                              |     0 |
| Add ESP32 twice           | 2, 0, 0                              |     2 |
| Add Pi once               | 2, 0, 1                              |     3 |
| Return ESP32              | 1, 0, 1                              |     2 |
| Attempt to return Arduino | 1, 0, 1                              |     2 |
| Reset                     | 0, 0, 0                              |     0 |

Stretch: add maximum inventory per device and enforce it in the model. Add a pure Python unit test for each boundary. Do not implement a database yet.

## 12. Common mistakes

| Symptom                        | Likely cause                    | Fix                                             |
| ------------------------------ | ------------------------------- | ----------------------------------------------- |
| UnboundLocalError              | Rebinding a closure variable    | Use nonlocal or mutate a state object           |
| Label stale                    | Render not called               | Call render after transition                    |
| Total disagrees with counts    | Duplicated stored state         | Derive total                                    |
| Users see each other's counts  | Global mutable state            | Create state per page                           |
| Reset leaves old values        | Incomplete transition or render | Reset model, then render all dependent controls |
| Counts change during rendering | Render has domain side effects  | Move transitions into model methods             |

## 13. Review questions

1. What is the difference between domain state and UI-only state?
2. Why is parsing a label to retrieve a quantity fragile?
3. Why does incrementing a closure integer require `nonlocal`?
4. Why does mutating a dictionary not require it?
5. What is derived state? Give two examples.
6. Why is a disabled button insufficient to enforce a model invariant?
7. What does `default_factory` accomplish?
8. What happens if mutable session state is declared at module scope?
9. Why should render avoid modifying domain state?
10. Which parts of the dashboard can be tested without Flet, and which cannot?

## 14. Completion checklist

- [ ] Run all six numbered examples.
- [ ] Explain the single source of truth principle.
- [ ] Demonstrate session isolation.
- [ ] Run the model tests.
- [ ] Complete the checkout mini-lab and its acceptance tests.
- [ ] Draw the event → transition → render flow for the mini-lab.

## References

- [Flet documentation](https://flet.dev/docs/)
- [Python dataclasses](https://docs.python.org/3/library/dataclasses.html)
- [Python execution model and name binding](https://docs.python.org/3/reference/executionmodel.html)
- [Python unittest](https://docs.python.org/3/library/unittest.html)

Next: Lesson 06 — Forms and Validation. We will distinguish draft input from committed model state and validate user input before applying transitions.
