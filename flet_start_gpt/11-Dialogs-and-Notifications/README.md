<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L11
name: L11
title: Dialogs and Application Feedback
description: Modal decisions, snackbars, bottom sheets, validated drafts, and undo.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 11 — Dialogs and Application Feedback

<!-- progress:start -->
<p align="center"><img src="./images/progress-11.svg" width="600" alt="Tutorial series progress"></p>
<!-- progress:end -->

> Estimated time: 90–120 minutes. Prerequisites: Lessons 00–10.

## Learning objectives

Choose appropriate feedback, implement modal decisions, validate drafts, preserve state on cancellation, and undo destructive operations using stable IDs.

## 1. Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
flet run examples/01_information.py
```

On Windows PowerShell use `.venv\Scripts\Activate.ps1`. Use `flet run --web examples/01_information.py` for browser testing. Examples target the modern `page.show_dialog()` / `page.pop_dialog()` API; older Flet releases used different dialog APIs. Check your installed version and [Flet documentation](https://flet.dev/docs/) if these methods are unavailable.

## 2. Choosing feedback

![Feedback choices](./images/feedback.svg)

| Mechanism    | Appropriate use                                  | Avoid                                        |
| ------------ | ------------------------------------------------ | -------------------------------------------- |
| Inline error | Invalid form field                               | Unrelated global messages                    |
| Snackbar     | Saved, copied, restored                          | Critical decisions or sole error explanation |
| AlertDialog  | Confirm removal or explain important information | Every routine success                        |
| BottomSheet  | Contextual choices                               | Long, complicated workflows                  |
| Full screen  | Complex multi-step form                          | Tiny yes/no decisions                        |

A modal blocks interaction with underlying controls until closed. A snackbar is transient feedback, not a reliable record of a transaction. A bottom sheet can be modal; its position does not determine modality. Do not use color alone to communicate errors. Use clear action labels and allow cancellation. Test keyboard focus, screen reader labels, and narrow screens.

## 3. Informational dialogs

A dialog has a title, content and actions. Construct it on demand; show it through the page and close the active dialog with pop_dialog. This example changes no domain data.

Run `flet run examples/01_information.py`.

```python
import flet as ft

def main(page: ft.Page):
    page.title = "Dialogs and feedback"
    page.padding = 16
    def show(e):
        dialog = ft.AlertDialog(title=ft.Text("About Lab Monitor"),
            content=ft.Text("Readings are simulated."),
            actions=[ft.TextButton("OK", on_click=lambda e: page.pop_dialog())])
        page.show_dialog(dialog)
    page.add(ft.Button(content="About", on_click=show))

if __name__ == "__main__":
    ft.run(main)
```

## 4. Confirmation dialogs

![Confirmation flow](./images/confirmation.svg)

Opening a dialog is not permission to mutate state. Only the confirm callback performs the operation. Cancel, escape or platform dismissal must not remove anything. The example changes a status label; the inventory example performs an actual model mutation.

Run `flet run examples/02_confirmation.py`.

```python
import flet as ft

def main(page: ft.Page):
    page.title = "Dialogs and feedback"
    page.padding = 16
    status = ft.Text("Device registered")
    def ask(e):
        def confirm(e):
            page.pop_dialog()
            status.value = "Device removed"
            page.update()
        page.show_dialog(ft.AlertDialog(modal=True,
            title=ft.Text("Remove device?"),
            content=ft.Text("Remove Lab A from this session?"),
            actions=[ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog()),
                     ft.TextButton("Remove", on_click=confirm)]))
    page.add(status, ft.Button(content="Remove device", on_click=ask))

if __name__ == "__main__":
    ft.run(main)
```

## 5. Snackbars

Use a short, specific message after success. This example simulates saving; it does not write to disk. For important errors, keep a persistent inline explanation. Avoid stacking many transient messages.

Run `flet run examples/03_snackbar.py`.

```python
import flet as ft

def main(page: ft.Page):
    page.title = "Dialogs and feedback"
    page.padding = 16
    def save(e):
        page.show_dialog(ft.SnackBar(content=ft.Text("Preferences saved for this session")))
    page.add(ft.Button(content="Save", on_click=save))

if __name__ == "__main__":
    ft.run(main)
```

## 6. Bottom sheets

![Bottom sheet flow](./images/sheet.svg)

A sheet offers contextual choices. The shared callback uses control.data to identify the selected filter. This example displays the selection; it does not yet filter a real collection. Dismissal does not change the selected value.

Run `flet run examples/04_bottom_sheet.py`.

```python
import flet as ft

def main(page: ft.Page):
    page.title = "Dialogs and feedback"
    page.padding = 16
    status = ft.Text("No filter")
    def choose(e):
        status.value = e.control.data
        page.pop_dialog()
        page.update()
    def open_sheet(e):
        page.show_dialog(ft.BottomSheet(content=ft.Container(padding=20,
            content=ft.Column([ft.Text("Filter devices", size=22)] + [
                ft.TextButton(x, data=x, on_click=choose)
                for x in ("All", "Online", "Offline")], tight=True))))
    page.add(status, ft.Button(content="Filters", on_click=open_sheet))

if __name__ == "__main__":
    ft.run(main)
```

## 7. Dialog forms

![Draft and commit](./images/draft.svg)

Create temporary controls when opening the form. Normalize and validate only when Save is pressed. Keep invalid drafts visible and explain the error. Cancel discards the draft. Do not bind every keystroke directly to the authoritative record.

Run `flet run examples/05_dialog_form.py`.

```python
import flet as ft

def main(page: ft.Page):
    page.title = "Dialogs and feedback"
    page.padding = 16
    saved = ft.Text("No device registered")
    def open_form(e):
        name = ft.TextField(label="Device name", max_length=40)
        def save(e):
            value = (name.value or "").strip()
            if not 1 <= len(value) <= 40:
                name.error_text = "Enter 1–40 characters"
                page.update()
                return
            saved.value = value
            page.pop_dialog()
            page.update()
        page.show_dialog(ft.AlertDialog(modal=True, title=ft.Text("Register device"),
            content=name, actions=[ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog()),
                                   ft.TextButton("Save", on_click=save)]))
    page.add(saved, ft.Button(content="Register", on_click=open_form))

if __name__ == "__main__":
    ft.run(main)
```

## 8. Undo and stable identity

![Undo lifecycle](./images/undo.svg)

Undo is a compensating operation, not a magical reversal of time. Save the immutable record before removing it. Restoring through `add()` would allocate a new UUID, breaking identity. Restore the original record instead. Our policy supports only one pending removal, until another removal or session termination. The undo button is persistent rather than tied to the snackbar lifetime.

```python
from inventory import Inventory

class Removal:
    """One pending undo snapshot; a later removal replaces it."""
    def __init__(self, inventory: Inventory):
        self.inventory = inventory
        self.last = None

    def remove(self, key):
        device = self.inventory.devices[key]
        self.inventory.remove(key)
        self.last = device
        return device

    def undo(self):
        if self.last is None:
            return False
        if self.last.id in self.inventory.devices:
            return False
        self.inventory.devices[self.last.id] = self.last
        self.last = None
        return True
```

For a real backend, use authorization, conflict checks and transactional operations. A local confirmation dialog is not a security boundary. A remote delete may fail; report success only after the server confirms it.

## 9. Complete Lab Monitor inventory

Run `flet run examples/06_inventory.py`. This standalone extension reuses Lesson 10's Inventory model and stable UUIDs. Search remains independent of the model. Register and edit use temporary dialog controls; removal captures the ID and checks it again at confirmation. The persistent Undo button restores the latest removed record. This version intentionally omits Lesson 10's status and sort controls to focus on feedback; add them back as an extension.

```mermaid
flowchart TD
    A[Remove clicked] --> B[Show confirmation]
    B --> C{User confirms?}
    C -->|No| D[Close without mutation]
    C -->|Yes| E[Check ID and remove]
    E --> F[Render and notify]
    F --> G[Undo available]
    G --> H[Restore snapshot and render]
```

### Complete source

```python
import flet as ft
from inventory import seeded, KINDS
from feedback_model import Removal

def main(page: ft.Page):
    page.title = "Lab Monitor — Feedback"
    model = seeded()
    removal = Removal(model)
    query = ft.TextField(label="Search")
    listing = ft.Column(spacing=8)
    summary = ft.Text()
    undo_button = ft.Button(content="Undo last removal", disabled=True)

    def render(e=None):
        rows = model.select(query.value or "")
        summary.value = f"Showing {len(rows)} of {len(model.devices)} devices"
        listing.controls = [card(d) for d in rows] or [ft.Text("No matching devices" if model.devices else "No devices registered")]
        undo_button.disabled = removal.last is None
        page.update()

    def notify(message):
        page.show_dialog(ft.SnackBar(content=ft.Text(message)))

    def undo(e):
        if removal.undo():
            render()
            notify("Device restored")

    def ask_remove(e):
        key = e.control.data
        device = model.devices.get(key)
        if device is None:
            return
        def confirm(e):
            page.pop_dialog()
            if key not in model.devices:
                notify("Device no longer exists")
                return
            removal.remove(key)
            render()
            notify(f"Removed {device.name}. Undo is available.")
        page.show_dialog(ft.AlertDialog(modal=True,
            title=ft.Text(f"Remove {device.name}?"),
            content=ft.Text("This removes the device from the current session. Only the most recent removal can be undone."),
            actions=[ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog()),
                     ft.TextButton("Remove", on_click=confirm)]))

    def form(key=None):
        device = model.devices.get(key)
        if key is not None and device is None:
            return
        name = ft.TextField(label="Name", value=device.name if device else "", max_length=40)
        kind = ft.Dropdown(label="Type", value=device.kind if device else KINDS[0],
            options=[ft.DropdownOption(key=x, text=x) for x in KINDS])
        online = ft.Switch(label="Online", value=device.online if device else True)
        def save(e):
            try:
                if key is None:
                    model.add(name.value or "", kind.value, online.value)
                else:
                    model.edit(key, name.value or "", kind.value, online.value)
            except ValueError as exc:
                name.error_text = str(exc)
                page.update()
                return
            except KeyError:
                page.pop_dialog()
                notify("Device no longer exists")
                return
            page.pop_dialog()
            render()
            notify("Device saved")
        page.show_dialog(ft.AlertDialog(modal=True, scrollable=True,
            title=ft.Text("Edit device" if device else "Register device"),
            content=ft.Column([name, kind, online], tight=True),
            actions=[ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog()),
                     ft.TextButton("Save", on_click=save)]))

    def card(d):
        return ft.Container(padding=12, border_radius=8, border=ft.border.all(1, ft.Colors.OUTLINE),
            content=ft.Column([ft.Text(d.name, size=20), ft.Text(f"{d.kind} · {'Online' if d.online else 'Offline'}"),
                ft.Row([ft.Button(content="Edit", data=d.id, on_click=lambda e: form(e.control.data)),
                        ft.Button(content="Remove", data=d.id, on_click=ask_remove)], wrap=True)]))

    query.on_change = render
    undo_button.on_click = undo
    page.add(ft.SafeArea(expand=True, content=ft.Column([
        ft.Text("Device inventory", size=26), query, summary,
        ft.Row([ft.Button(content="Register", on_click=lambda e: form()), undo_button], wrap=True), listing
    ], scroll=ft.ScrollMode.AUTO, expand=True)))
    render()

if __name__ == "__main__":
    ft.run(main)
```

## 10. Testing

```bash
python -m unittest discover -s tests -v
```

Pure Python tests cover removal, restoring identity and fields, repeated undo, empty undo, replacement of the undo snapshot, missing IDs and collisions. They do not test GUI callbacks.

| Manual action                                         | Expected result                              |
| ----------------------------------------------------- | -------------------------------------------- |
| Open Remove, then Cancel                              | Record and count unchanged                   |
| Dismiss confirmation using platform back if supported | No mutation                                  |
| Confirm removal                                       | Exactly one record removed; success feedback |
| Undo                                                  | Original ID and fields restored              |
| Undo again                                            | Button disabled                              |
| Remove two records, undo                              | Only latest record restored                  |
| Edit then Cancel                                      | Original fields unchanged                    |
| Save blank name                                       | Dialog remains open with error               |
| Save valid name                                       | Dialog closes and list refreshes             |
| Search for missing record                             | No matching devices message                  |
| Test at 360 and 768 logical pixels                    | Actions remain reachable; no clipping        |

## 11. Mini-lab — Equipment checkout feedback

Start with `exercises/starter.py` or your Lesson 10 solution. Implement a checkout dialog with quantity, a return action, and a contextual bottom sheet for filtering available equipment. Keep a draft quantity separate from committed inventory. Validate integer quantities from 1 through available stock; return quantities must not exceed checked-out stock. Confirm checkout before committing, report success with a snackbar, and implement one-level undo with a snapshot or inverse operation. If an intervening mutation would invalidate undo, disable it or reject it with an explanation. Use stable equipment identifiers, preserve counts on cancellation, and keep error messages visible until corrected.

Acceptance tests: invalid quantity, zero stock, cancellation, successful checkout, successful return, undo, repeated undo, and narrow viewport. Write at least five pure Python tests for your domain model. Submit source, test output, and screenshots of confirmation, validation error, and successful feedback.

## 12. Common mistakes

| Mistake                                 | Correction                         |
| --------------------------------------- | ---------------------------------- |
| Delete before showing confirmation      | Commit only in confirm callback    |
| Use a list index as identity            | Capture stable ID                  |
| Save on every keystroke                 | Keep draft separate                |
| Close on invalid input                  | Keep dialog open and explain       |
| Undo by creating a new UUID             | Restore original identity          |
| Treat snackbar as durable history       | Maintain separate activity records |
| Assume all dismissals mean confirmation | Default to no mutation             |

## 13. Review questions

1. When is inline feedback preferable to a modal?
2. Why must cancellation leave the model unchanged?
3. Why is a stable ID safer than a list index in a confirmation callback?
4. What happens if the target record disappears before confirmation?
5. How would undo change if records lived in a remote database?
6. Why should validation run on the server as well as the client?
7. How could you extend the one-level undo policy to a bounded stack?

## 14. Completion checklist

- [ ] Run all six examples.
- [ ] Verify cancel and dismiss do not mutate state.
- [ ] Verify invalid forms preserve draft values.
- [ ] Run the model tests.
- [ ] Complete the equipment checkout mini-lab.
- [ ] Test on narrow and wide viewports.

Next: Lesson 12 — Networking. Replace simulated data with HTTP requests and handle loading, success, failure, and retry states.
