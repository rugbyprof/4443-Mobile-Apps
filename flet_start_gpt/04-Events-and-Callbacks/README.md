<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L04
name: L04
title: Events and Callbacks
description: Build interactive applications using Python callbacks, closures and event objects.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 04 — Events and Callbacks

<center><img src="./images/progress-04.svg" width="600"></center>

> Estimated time: 90–120 minutes. Prerequisites: Lessons 00–03.

## Learning objectives

Explain event dispatch, pass functions by reference, inspect event objects, use closures and `nonlocal`, diagnose late binding, share handlers, and choose appropriate input events.

## Setup

Activate the virtual environment from Lesson 00. Install `python -m pip install -r requirements.txt` if needed. Record `flet --version`. Run examples individually with `flet run examples/01_callbacks.py` or use `flet run --web examples/01_callbacks.py` for browser testing.

## 1. Event-driven programming

A console program often controls the order of input with `input()`. A GUI registers handlers and waits for interactions. The framework dispatches events; your callback responds. The callback should finish promptly so the application remains responsive. Long-running operations belong in a later async lesson.

![Event dispatch sequence](./images/event-flow.svg)

```mermaid
sequenceDiagram
    actor User
    participant Flet
    participant Callback
    User->>Flet: Click Start
    Flet->>Callback: Invoke handler with event
    Callback->>Flet: Update status control
    Flet-->>User: Render changed status
```

`on_click=start` passes a function object. `on_click=start()` calls the function immediately and passes its return value instead. With a required event parameter, the latter also raises a TypeError. The framework, not your setup code, decides when to invoke the handler.

The parameter `_event` is intentionally unused; the underscore is a naming convention, not special Python syntax. A conventional Flet handler accepts the event even when it does not need its contents.

### Example 01 — Register a callback

File: [`examples/01_callbacks.py`](./examples/01_callbacks.py)

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Events and Callbacks"
    page.scroll = ft.ScrollMode.AUTO
    status = ft.Text("Ready", size=24)

    def start(_event):
        status.value = "Running"
        page.update()

    page.add(status, ft.Button(content="Start", on_click=start))


if __name__ == "__main__":
    ft.run(main)
```

Try clicking Start repeatedly. Why does the label remain Running? Change the callback to display another message.

## 2. Event objects and shared handlers

![Shared callback](./images/shared-handler.svg)

`e.control` identifies the originating control. `e.control.data` is application-defined metadata stored on that control; `e.data`, where supported, is event payload, not the same property. `e.control.value` is useful for value-bearing controls such as text fields and sliders, not every control. Event classes and available properties vary by event and Flet version. Use `type(e)` and inspect the relevant documentation.

Use stable action identifiers rather than visible labels: labels may change or be translated. Here the data is also the displayed status. Add a Stop button without adding another callback.

File: [`examples/02_event_objects.py`](./examples/02_event_objects.py)

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Events and Callbacks"
    page.scroll = ft.ScrollMode.AUTO
    status = ft.Text("Ready")

    def change(e):
        status.value = f"Selected: {e.control.data}"
        print(type(e).__name__, e.control.data)
        page.update()

    page.add(status, *[ft.Button(content=label, data=value, on_click=change)
        for label, value in [("Start", "running"), ("Pause", "paused"),
                             ("Reset", "ready")]])


if __name__ == "__main__":
    ft.run(main)
```

## 3. Closures and scope

![Closure and mutation](./images/closure.svg)

Nested functions retain access to enclosing bindings even after `main()` returns. Reading `count` is permitted, but `count += 1` rebinds the integer, requiring `nonlocal count`. Without it Python treats count as local and raises UnboundLocalError. Mutating `label.value` does not rebind `label`, so no `nonlocal label` is needed.

A closure captures bindings, not necessarily frozen values. Each invocation of `main` creates its own enclosing scope. Avoid module globals for per-session state.

Predict what happens if `nonlocal count` is removed, then test and restore it.

File: [`examples/03_closures.py`](./examples/03_closures.py)

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Events and Callbacks"
    page.scroll = ft.ScrollMode.AUTO
    count = 0
    label = ft.Text("0", size=30)

    def increment(_event):
        nonlocal count
        count += 1
        label.value = str(count)
        page.update()

    page.add(label, ft.Button(content="+1", on_click=increment))


if __name__ == "__main__":
    ft.run(main)
```

## 4. Lambdas and the late-binding trap

A lambda creates a function containing a single expression. `lambda e: show(1)` delays calling show until the event occurs. In a loop, `lambda e: show(i)` looks up the captured binding when invoked, after the loop finishes. The default argument in `lambda e, n=i: show(n)` evaluates at construction time. For immutable integers this captures the intended value; mutable defaults still reference their objects.

![Late binding comparison](./images/late-binding.svg)

The broken group is intentionally broken in behavior, not syntax. Predict the output of each button before clicking. The shared handler using control data avoids closure capture entirely and is often clearer. A factory function returning a handler is another alternative.

```python
def make_handler(number):
    def handler(_event):
        show(number)
    return handler
```

Here `show` must be accessible in the enclosing scope. Each factory call creates a separate binding.

File: [`examples/04_loop_capture.py`](./examples/04_loop_capture.py)

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Events and Callbacks"
    page.scroll = ft.ScrollMode.AUTO
    result = ft.Text("Click a button")

    def show(number):
        result.value = f"Selected {number}"
        page.update()

    # Each lambda looks up the same variable when clicked.
    broken = [ft.Button(content=str(i), on_click=lambda e: show(i))
              for i in range(3)]
    # A default argument captures the current value at construction.
    fixed = [ft.Button(content=str(i), on_click=lambda e, n=i: show(n))
             for i in range(3)]

    def handler(e):
        show(e.control.data)

    shared = [ft.Button(content=str(i), data=i, on_click=handler)
              for i in range(3)]
    page.add(result, ft.Text("Broken"), ft.Row(broken),
             ft.Text("Captured"), ft.Row(fixed),
             ft.Text("Shared handler"), ft.Row(shared))


if __name__ == "__main__":
    ft.run(main)
```

## 5. Choose the right event

![Input event comparison](./images/input-events.svg)

| Event       | Typical use                                               |
| ----------- | --------------------------------------------------------- |
| `on_click`  | Explicit button action                                    |
| `on_change` | Live preview as input changes                             |
| `on_submit` | Text field submission, typically Enter or keyboard action |

Typing updates the live label; pressing Enter or Submit updates the committed label. A mobile keyboard may expose a different action key. The button provides a fallback. Programmatic changes should not be assumed to trigger the same user events; call shared update logic explicitly when needed.

Avoid expensive work on every keystroke. Debouncing and async requests will come later.

File: [`examples/05_input_events.py`](./examples/05_input_events.py)

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Events and Callbacks"
    page.scroll = ft.ScrollMode.AUTO
    live = ft.Text("Live: ")
    submitted = ft.Text("Submitted: ")

    def changed(e):
        live.value = f"Live: {e.control.value}"
        page.update()

    def submit(_event):
        submitted.value = f"Submitted: {field.value}"
        page.update()

    field = ft.TextField(label="Message", on_change=changed, on_submit=submit)
    page.add(field, live, submitted, ft.Button(content="Submit", on_click=submit))


if __name__ == "__main__":
    ft.run(main)
```

## 6. Complete application: interactive lab monitor

![Lab monitor schematic mockup](./images/dashboard.svg)

The dashboard extends Lesson 03. Each sensor has a distinct Text object. Each Sample button stores the sensor name in its data. One callback handles individual and all-sensor refreshes. The log retains the newest eight entries. Reset restores the original readings and clears prior log entries before recording the reset. Values are simulated, not measurements; repeated random samples may coincide.

The example separates sampling, rendering a reading, and logging into helper functions. Later modules will replace simulated sampling with network requests and separate application state from UI objects.

File: [`examples/06_dashboard.py`](./examples/06_dashboard.py)

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Events and Callbacks"
    page.scroll = ft.ScrollMode.AUTO
    import random
    from datetime import datetime

    defaults = {"Temperature": (23.4, "°C"), "Humidity": (48, "%"),
                "Light": (620, "lx"), "Battery": (86, "%")}
    labels = {name: ft.Text(f"{value} {unit}", size=20, color=ft.Colors.BLACK)
              for name, (value, unit) in defaults.items()}
    activity = ft.Column(spacing=4)

    def log(message):
        activity.controls.insert(0, ft.Text(f"{datetime.now():%H:%M:%S} {message}"))
        del activity.controls[8:]

    def set_reading(name, value):
        labels[name].value = f"{value} {defaults[name][1]}"

    def sample(name):
        ranges = {"Temperature": (18, 30), "Humidity": (30, 70),
                  "Light": (100, 900), "Battery": (60, 100)}
        low, high = ranges[name]
        set_reading(name, random.randint(low, high))

    def refresh(e):
        name = e.control.data
        if name == "all":
            for sensor in defaults:
                sample(sensor)
        else:
            sample(name)
        log(f"Refreshed {name}")
        page.update()

    def reset(_event):
        for name, (value, unit) in defaults.items():
            set_reading(name, value)
        activity.controls.clear()
        log("Reset readings")
        page.update()

    def card(name):
        return ft.Container(expand=1, padding=12, border_radius=12,
            bgcolor=ft.Colors.BLUE_50, content=ft.Column([
                ft.Text(name, color=ft.Colors.BLACK), labels[name],
                ft.Button(content="Sample", data=name, on_click=refresh)]))

    page.appbar = ft.AppBar(title=ft.Text("Lab Monitor"))
    page.add(ft.Text("Simulated sensor readings"),
             ft.Row([card("Temperature"), card("Humidity")]),
             ft.Row([card("Light"), card("Battery")]),
             ft.Row([ft.Button(content="Refresh all", data="all", on_click=refresh),
                     ft.Button(content="Reset", on_click=reset)], wrap=True),
             ft.Text("Activity", size=20), activity)


if __name__ == "__main__":
    ft.run(main)
```

## 7. Common mistakes

| Symptom                           | Likely cause                             | Fix                                     |
| --------------------------------- | ---------------------------------------- | --------------------------------------- |
| Handler runs during setup         | Passed `handler()`                       | Pass `handler`                          |
| TypeError on click                | Signature mismatch                       | Accept the event argument               |
| All loop buttons select last item | Late binding                             | Capture a default or use control data   |
| UnboundLocalError                 | Rebinding enclosing variable             | Use `nonlocal` or explicit state object |
| Display does not reflect data     | Wrong control or missing synchronization | Mutate mounted control and update       |
| Interface stalls                  | Blocking handler                         | Keep handler short; defer long work     |

Explicit `page.update()` is used throughout to make synchronization visible. Some Flet versions automatically update after callbacks; explicit updates here are a teaching convention, not a claim that every version requires them. Do not recreate controls merely to change their values.

## 8. Mini-lab — Lab Equipment Checkout

Start with [`exercises/starter.py`](./exercises/starter.py). Build a mobile checkout counter for ESP32, Arduino and Raspberry Pi equipment. No actual inventory system is connected.

- Generate three rows in a loop, each with a name, count label and Checkout button.
- Store the equipment name in each button's `data` and use one shared callback.
- Maintain counts in the supplied dictionary and update the matching label and total.
- Display the most recent checkout in the activity label.
- Implement Reset to restore all counts, labels and total to zero.
- Add a Return button per row as an extension; never allow negative counts.
- Test on a narrow mobile viewport and explain how your handler avoids late binding.

### Acceptance tests

| Action                     | Expected result                     |
| -------------------------- | ----------------------------------- |
| Launch                     | All counts and total zero           |
| Checkout ESP32 twice       | ESP32 2, total 2                    |
| Checkout Arduino once      | Arduino 1, total 3; ESP32 unchanged |
| Checkout Raspberry Pi once | Raspberry Pi 1, total 4             |
| Reset                      | All counts and total zero           |
| Return at zero (extension) | Count stays zero                    |

## 9. Review questions

1. What is the difference between passing `start` and `start()`?
2. Why accept an event argument that is unused?
3. How do `e.control.data` and `e.data` differ?
4. Why does changing `label.value` not require `nonlocal`?
5. Why do the broken loop buttons all select 2?
6. When is a shared handler preferable to a lambda?
7. When would you use `on_submit` rather than `on_change`?
8. Why should a callback avoid long blocking operations?
9. What is the difference between a simulated sensor value and a real measurement?

## Completion checklist

- [ ] Run all six examples and explain their output.
- [ ] Reproduce and fix the late-binding problem.
- [ ] Complete the equipment checkout mini-lab and acceptance tests.
- [ ] Test the dashboard in a phone-sized viewport.
- [ ] Explain the event flow and closure behavior without reading the code.

## References

- [Flet documentation](https://docs.flet.dev/)
- [Python tutorial: defining functions](https://docs.python.org/3/tutorial/controlflow.html#defining-functions)
- [Python FAQ: lambdas defined in a loop](https://docs.python.org/3/faq/programming.html#why-do-lambdas-defined-in-a-loop-with-different-values-all-return-the-same-result)

Next: Lesson 05 — Application State.
