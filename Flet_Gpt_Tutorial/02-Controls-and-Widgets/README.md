<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L02
name: L02
title: Controls and Widgets
description: Explore common controls, their values, properties and events.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 02 — Controls and Widgets

<center><img src="./images/progress-02.svg" width="600"></center>

> Estimated time: 90–120 minutes. Prerequisites: Lessons 00–01.

## Learning objectives

- Distinguish display, input, action and feedback controls.
- Construct controls and configure their properties.
- Read input values and update existing controls.
- Use event objects and shared callbacks appropriately.
- Build a small settings interface that works at phone widths.

## Environment

Reuse the working Flet environment from Lesson 00. If necessary, activate a virtual environment and run `python -m pip install -r requirements.txt`. Record `flet --version`. Run examples independently from this directory: `flet run examples/01_display.py`. Add `--web` after `run` for browser testing. Use the device testing procedure from Lesson 00.

## 1. What is a control?

A control is an object representing part of the interface. Widget is a common synonym in UI frameworks. Some controls display information, others accept input, and others arrange children. A control can have properties, event handlers and sometimes child controls.

| Category  | Examples                            | Purpose                      |
| --------- | ----------------------------------- | ---------------------------- |
| Display   | Text, Icon, Image                   | Communicate information      |
| Action    | Button, IconButton                  | Request an operation         |
| Input     | TextField, Checkbox, Switch, Slider | Capture user choices         |
| Selection | Dropdown, RadioGroup                | Choose among alternatives    |
| Feedback  | ProgressBar, Text                   | Show status or progress      |
| Layout    | Row, Column, Container              | Arrange controls (Lesson 03) |

```mermaid
flowchart TD
    A[User interaction] --> B[Control event]
    B --> C[Python callback]
    C --> D[Read or change properties]
    D --> E[Updated interface]
```

Properties are not all interchangeable. A TextField has a value, a Button has content, and a ProgressBar has a normalized value. Read the documentation for each class rather than assuming every control works identically.

## 2. Display controls

![Display illustration](./images/display.svg)

Text displays strings; Icon displays a symbol from the icon library; Image loads a local asset or remote image. Divider visually separates content. The bundled PNG is loaded from the examples/assets directory. The image is decorative; meaningful images should have accessible descriptions where supported.

Example: [`01_display.py`](examples/01_display.py)

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Flet Controls"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    page.add(
        ft.Text("Control Gallery", size=30, weight=ft.FontWeight.BOLD),
        ft.Icon(ft.Icons.PHONE_ANDROID, size=48, color=ft.Colors.BLUE),
        ft.Text("Display controls communicate information."),
        ft.Divider(),
        ft.Image(src="phone.png", width=120, height=120),
    )


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")
```

**Try it:** Change the icon and text size. Try a different local image.

## 3. Buttons and shared callbacks

![Callback illustration](./images/callback.svg)

A button requests an action. Register the callback with `on_click=change_status`, not `on_click=change_status()`. The event identifies the triggering control. `e.control.data` is custom data attached to that control; it is distinct from event-specific data. A shared handler avoids duplicating the same operation.

Example: [`02_buttons.py`](examples/02_buttons.py)

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Flet Controls"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    status = ft.Text("Ready")

    def change_status(e):
        status.value = e.control.data
        page.update()

    page.add(
        status,
        ft.Button(content="Start", data="Running", on_click=change_status),
        ft.Button(content="Reset", data="Ready", on_click=change_status),
        ft.IconButton(icon=ft.Icons.PAUSE, data="Paused", on_click=change_status),
    )


if __name__ == "__main__":
    ft.run(main)
```

**Try it:** Add a Stop button with data set to Stopped. Change a label without changing its behavior.

## 4. Text input

![Text input illustration](./images/text-input.svg)

TextField.value contains the current input as a string. A label identifies the field; hint text is a suggestion. Password masking is a display feature, not encryption or authentication. Never log or store real passwords in this exercise. The callback uses a closure to access the name and result objects; `_event` signals an intentionally unused argument.

Example: [`03_text_input.py`](examples/03_text_input.py)

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Flet Controls"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    name = ft.TextField(label="Name", hint_text="Ada")
    password = ft.TextField(label="Password", password=True, can_reveal_password=True)
    result = ft.Text()

    def submit(_event):
        result.value = f"Hello, {name.value or 'guest'}!"
        page.update()

    page.add(name, password, ft.Button(content="Submit", on_click=submit), result)


if __name__ == "__main__":
    ft.run(main)
```

**Try it:** Add a second name field and greet using both values. Try empty input.

## 5. Boolean input

![Boolean illustration](./images/boolean.svg)

Checkboxes commonly represent selections or acknowledgments; switches represent settings that are on or off. Both examples use boolean values. The change handler reads both controls through its enclosing scope. Calling changed(None) initializes the summary after mounting the controls; the callback ignores its argument.

Example: [`04_boolean.py`](examples/04_boolean.py)

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Flet Controls"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    notifications = ft.Switch(label="Notifications", value=True)
    terms = ft.Checkbox(label="Accept terms", value=False)
    result = ft.Text()

    def changed(_event):
        result.value = f"Notifications: {notifications.value}; Terms: {terms.value}"
        page.update()

    notifications.on_change = changed
    terms.on_change = changed
    page.add(notifications, terms, result)
    changed(None)


if __name__ == "__main__":
    ft.run(main)
```

**Try it:** Change the defaults and observe the summary. Explain why bool("False") is True in Python.

## 6. Selection controls

![Choices illustration](./images/choices.svg)

A dropdown is compact; radio buttons expose alternatives directly. Option keys are stable application values and labels are presentation. RadioGroup.value is the selected radio value. The example reads the dropdown when Show selection is pressed, avoiding dependence on version-specific dropdown event names.

Example: [`05_choices.py`](examples/05_choices.py)

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Flet Controls"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    color = ft.Dropdown(
        label="Favorite color", value="blue",
        options=[ft.DropdownOption(key=k, text=v) for k, v in
                 [("blue", "Blue"), ("green", "Green"), ("red", "Red")]],
    )
    size = ft.RadioGroup(value="m", content=ft.Row([
        ft.Radio(value="s", label="Small"),
        ft.Radio(value="m", label="Medium"),
        ft.Radio(value="l", label="Large"),
    ]))
    result = ft.Text()

    def show(_event):
        result.value = f"Color: {color.value}; Size: {size.value}"
        page.update()

    size.on_change = show
    page.add(color, size, ft.Button(content="Show selection", on_click=show), result)
    show(None)


if __name__ == "__main__":
    ft.run(main)
```

**Try it:** Add a fourth color and a fourth size. Explain why keys should be unique.

## 7. Numeric input and feedback

![Slider illustration](./images/slider.svg)

A Slider selects a numeric value. Its divisions create discrete steps: 10 divisions over 0–100 means increments of 10. ProgressBar uses a fraction between 0 and 1, so divide by 100. This is a visualization of the selected volume, not actual device audio control.

Example: [`06_slider.py`](examples/06_slider.py)

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Flet Controls"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    label = ft.Text("Volume: 50%")
    progress = ft.ProgressBar(value=0.5)

    def changed(e):
        volume = e.control.value
        label.value = f"Volume: {volume:.0f}%"
        progress.value = volume / 100
        page.update()

    page.add(label, ft.Slider(min=0, max=100, divisions=10, value=50,
                              on_change=changed), progress)


if __name__ == "__main__":
    ft.run(main)
```

**Try it:** Change the range to 0–200 and adjust the normalization. Try formatting the displayed value.

## 8. Control Gallery: device settings

![Gallery illustration](./images/gallery.svg)

Combine the controls into one interface. Apply reads the current values; Reset restores defaults. The volume preview updates immediately, while the summary is updated only on Apply or Reset. These are simulated settings, not operating system settings, and nothing is persisted.

Example: [`07_gallery.py`](examples/07_gallery.py)

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Flet Controls"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    name = ft.TextField(label="Device name", value="My phone")
    alerts = ft.Switch(label="Notifications", value=True)
    wifi = ft.Checkbox(label="Wi-Fi only", value=False)
    mode = ft.Dropdown(label="Mode", value="normal", options=[
        ft.DropdownOption(key="normal", text="Normal"),
        ft.DropdownOption(key="quiet", text="Quiet"),
    ])
    volume = ft.Slider(min=0, max=100, divisions=10, value=50)
    level = ft.Text("Volume: 50%")
    bar = ft.ProgressBar(value=0.5)
    summary = ft.Text("No settings applied yet.")

    def volume_changed(e):
        level.value = f"Volume: {e.control.value:.0f}%"
        bar.value = e.control.value / 100
        page.update()

    def apply(_event):
        summary.value = (f"{name.value} | {mode.value} | Alerts: {alerts.value} | "
                         f"Wi-Fi only: {wifi.value} | Volume: {volume.value:.0f}%")
        page.update()

    def reset(_event):
        name.value = "My phone"
        alerts.value = True
        wifi.value = False
        mode.value = "normal"
        volume.value = 50
        level.value = "Volume: 50%"
        bar.value = 0.5
        summary.value = "No settings applied yet."
        page.update()

    volume.on_change = volume_changed
    page.add(ft.Text("Device settings", size=28, weight=ft.FontWeight.BOLD),
             name, alerts, wifi, mode, level, volume, bar,
             ft.Row([ft.Button(content="Apply", on_click=apply),
                     ft.Button(content="Reset", on_click=reset)]),
             ft.Divider(), summary)


if __name__ == "__main__":
    ft.run(main)
```

**Try it:** Add a radio group for priority. Add its value to the summary and reset it correctly.

## 9. Control property reference

| Control     | Read or configure                     | Typical event                  |
| ----------- | ------------------------------------- | ------------------------------ |
| Text        | value, size, color                    | —                              |
| Icon        | icon, size, color                     | —                              |
| Image       | src, width, height                    | —                              |
| Button      | content, data, disabled               | on_click                       |
| IconButton  | icon, data, disabled                  | on_click                       |
| TextField   | value, label, password                | on_change, on_submit           |
| Checkbox    | value, label                          | on_change                      |
| Switch      | value, label                          | on_change                      |
| Dropdown    | value, options                        | Consult installed-version docs |
| RadioGroup  | value, content                        | on_change                      |
| Slider      | value, min, max, divisions            | on_change                      |
| ProgressBar | value (0–1 or None for indeterminate) | —                              |

## 10. Common patterns and mistakes

- **Function reference:** `on_click=apply` registers a function; `on_click=apply()` calls it immediately.
- **Unused event:** `def apply(_event):` communicates that the event is intentionally ignored. The callback can still read controls through its closure.
- **Mutation:** `label.value = "New"` modifies an existing control. Creating a new Text object does not replace the old control in the tree.
- **Synchronization:** examples explicitly call `page.update()` after changing controls for instructional clarity. Some Flet versions automatically update after callbacks.
- **Input types:** text is a string, slider values are numeric, and selection keys are strings. Convert and validate as needed (Lesson 06).
- **Disabled controls:** `disabled=True` prevents normal interaction; it does not replace server-side authorization.
- **Accessibility:** label input fields, use descriptive button text, avoid color-only status indicators, and test larger text and narrow screens.
- **Version differences:** older examples may use ElevatedButton, dropdown.Option or older color constants. Use the documentation matching your installed version.

## 11. Mini-lab — Notification Preferences

Start with [starter.py](exercises/starter.py). Build a screen with a device name field, a notification switch, a checkbox for Wi-Fi-only delivery, a priority dropdown (low/normal/high), and a frequency slider (0–60 minutes in steps of 5). Use a Text control to show the frequency as it changes. Provide Apply and Reset buttons. Apply must show a readable summary of all values; Reset must restore documented defaults and clear the applied summary. Use a shared callback where it genuinely reduces duplication. Do not implement actual notifications or persistence.

### Acceptance tests

| Test                           | Expected result                                 |
| ------------------------------ | ----------------------------------------------- |
| Initial launch                 | Defaults are visible and summary is not applied |
| Edit name and toggle options   | Controls reflect changes                        |
| Move slider to 30              | Frequency label displays 30 minutes             |
| Select high priority and Apply | Summary reflects all current values             |
| Change values and Reset        | All controls and summary return to defaults     |
| Narrow browser viewport        | All controls remain reachable by scrolling      |

### Deliverables

Submit the Python source, a screenshot at phone width, and a short explanation of one callback and the control values it reads. No deadline is assigned in this lesson.

## 12. Review questions

1. What is the difference between a display control and an input control?
2. Why pass a function reference rather than invoke it when registering a callback?
3. What is the difference between `e.control.data` and `e.data`?
4. Why might a callback accept `_event` without using it?
5. Why use stable dropdown keys instead of displayed labels?
6. Why does a progress bar require normalization of a 0–100 slider?
7. Does masking a password encrypt it?
8. Why does assigning a new Text object to a variable not replace the existing control?
9. What is the difference between Apply and immediate change handling in the gallery?

## 13. Completion checklist

- [ ] Run all seven examples.
- [ ] Modify at least one property in each example.
- [ ] Explain the shared button callback.
- [ ] Complete the notification preferences mini-lab.
- [ ] Test the mini-lab at a phone-sized viewport.
- [ ] Record the Flet version used.

## References

- [Flet documentation](https://flet.dev/docs/)
- [Controls reference](https://flet.dev/docs/controls/)
- [Flet GitHub](https://github.com/flet-dev/flet)

Next: Lesson 03 — Layouts and Containers.
