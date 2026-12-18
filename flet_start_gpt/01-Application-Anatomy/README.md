<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L01
name: L01
title: Application Anatomy
description: Explore pages, control trees, composition and callbacks.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 01 — Application Anatomy

<center><img src="./images/progress-01.svg" width="600"></center>

> Estimated time: 60–90 minutes. Prerequisite: Lesson 00 and basic Python.

## Learning objectives

- Explain the application entry point and Page object.
- Distinguish classes, instances, properties and references.
- Construct and diagram a control tree.
- Create reusable components using composition.
- Distinguish interface construction from imperative updates.

## Environment

Reuse the virtual environment from Lesson 00. If necessary, install dependencies using `python -m pip install -r requirements.txt` in an activated environment. Run `flet --version` and retain the same working version across lessons. Run each example independently using `flet run examples/01_page.py` (substitute the desired filename). Add `--web` after `run` for browser testing. Use Lesson 00's mobile preview instructions.

## 1. The application entry point

![Entry illustration](./images/entry.svg)

Example: [`01_page.py`](examples/01_page.py)

```python
import flet as ft

def main(page: ft.Page):
    page.title = 'Application Anatomy'
    page.padding = 20
    page.add(ft.Text('Hello, Flet!', size=28))

if __name__ == '__main__':
    ft.run(main)
```

Flet calls `main` with a Page for the application session. The annotation `ft.Page` describes the expected type; it does not instantiate a page. `ft.run(main)` registers the entry point and starts Flet. The main guard prevents startup when the module is imported. The title is not necessarily a visible toolbar on mobile; an AppBar serves that purpose.

**Experiment:** Change the title, padding and font size independently. Predict what changes before running the application.

## 2. Controls are objects

![Objects illustration](./images/objects.svg)

Example: [`02_objects.py`](examples/02_objects.py)

```python
import flet as ft

def main(page: ft.Page):
    heading = ft.Text('Student Profile', size=28)
    heading.weight = ft.FontWeight.BOLD
    page.add(heading, ft.Text('Ada Lovelace'))

if __name__ == '__main__':
    ft.run(main)
```

`ft.Text` is a class. `heading` refers to an instance. `heading.weight` is a property. Constructing an object does not automatically display it: `page.add()` attaches it to the interface. Python assignment does not clone an object. If `other = heading`, both names refer to the same instance.

**Experiment:** Construct a fourth control without adding it. Run the application, then attach it and compare.

## 3. The control tree

![Tree illustration](./images/tree.svg)

Example: [`03_tree.py`](examples/03_tree.py)

```python
import flet as ft

def main(page: ft.Page):
    page.appbar = ft.AppBar(title=ft.Text('Directory'))
    page.add(ft.Container(
        padding=16,
        content=ft.Column(controls=[
            ft.Text('Ada Lovelace', size=24),
            ft.Row(controls=[ft.Icon(ft.Icons.SCHOOL), ft.Text('Student')])
        ])
    ))

if __name__ == '__main__':
    ft.run(main)
```

A Container wraps one content control. A Column or Row holds multiple controls. The Page has dedicated slots such as `appbar`. The tree describes containment, not execution order.

```mermaid
flowchart TD
    P[Page] --> A[AppBar]
    A --> T[Text: Directory]
    P --> C[Container]
    C --> L[Column]
    L --> N[Text: Ada Lovelace]
    L --> R[Row]
    R --> I[Icon]
    R --> S[Text: Student]
```

A Column arranges children vertically; a Row arranges children horizontally. The Container adds padding. Layout constraints flow through the hierarchy.

**Experiment:** Move the icon and Student label directly into the Column. Draw the new tree and predict the layout.

## 4. Reusable components and composition

![Components illustration](./images/components.svg)

Example: [`04_components.py`](examples/04_components.py)

```python
import flet as ft

def profile_card(name: str, major: str) -> ft.Container:
    return ft.Container(
        padding=16, border_radius=12,
        bgcolor=ft.Colors.BLUE_100,
        content=ft.Column(controls=[
            ft.Text(name, size=24, color=ft.Colors.BLACK),
            ft.Text(major, color=ft.Colors.BLACK)
        ])
    )

def main(page: ft.Page):
    page.scroll = ft.ScrollMode.AUTO
    page.add(profile_card('Ada Lovelace', 'Computing'),
             profile_card('Grace Hopper', 'Computer Science'))

if __name__ == '__main__':
    ft.run(main)
```

The factory function returns a fresh control tree on every call. This is composition: building a larger object from smaller objects without requiring inheritance. The caller decides where to attach the returned control. Do not attach one control instance to multiple parents.

**Experiment:** Add a third card, then extend the factory with a graduation-year parameter. Notice how changing one function changes the structure of all cards.

## 5. Construction versus updates

![Callback illustration](./images/callback.svg)

Example: [`05_updates.py`](examples/05_updates.py)

```python
import flet as ft

def main(page: ft.Page):
    status = ft.Text('Ready', size=24)
    def start(e):
        status.value = 'Running'
        page.update()
    def reset(e):
        status.value = 'Ready'
        page.update()
    page.add(status, ft.Button(content='Start', on_click=start),
             ft.Button(content='Reset', on_click=reset))

if __name__ == '__main__':
    ft.run(main)
```

Nested constructor arguments describe the interface in a declarative style. Changing an existing control property is an imperative operation. This example does not use a fully declarative reactive state model.

The event handler receives an event object. `on_click=start` passes a function reference, while `on_click=start()` calls the function immediately. `page.update()` explicitly synchronizes changes; newer Flet versions may also automatically update after event handlers. We keep the explicit call to illustrate synchronization.

```mermaid
flowchart LR
    A[Button press] --> B[Callback]
    B --> C[Change status.value]
    C --> D[Update UI]
```

`status` refers to a control object; `status.value` is the displayed string. Later lessons will separate business state from UI objects.

**Experiment:** Add a Pause button. Confirm that pressing it changes existing text rather than adding another control.

## 6. Mini-lab — My Courses

![Courses illustration](./images/courses.svg)

Use [starter.py](exercises/starter.py) to create a mobile course directory. The starter is intentionally incomplete.

1. Display an AppBar titled My Courses.
2. Implement `course_card(title, code)` returning a Container containing a Column and two Text controls.
3. Display three independently constructed course cards.
4. Add a status Text and a button that changes its value.
5. Test at a narrow phone viewport and verify scrolling.
6. Draw the resulting control tree.

**Challenge:** Store course data in a list of dictionaries and generate cards in a loop. Explain why course data and UI controls are different objects.

## 7. Common mistakes

| Symptom                       | Cause                                     | Fix                                       |
| ----------------------------- | ----------------------------------------- | ----------------------------------------- |
| Missing control               | Object not attached                       | Add to page or layout                     |
| Callback executes immediately | Passed `handler()`                        | Pass `handler`                            |
| Container rejects children    | Used `controls` instead of `content`      | Wrap multiple children in a Column        |
| Duplicate or missing items    | Reused control instance                   | Create fresh instances                    |
| Text unchanged                | Changed a variable rather than a property | Set `.value` and update                   |
| Content clipped               | Fixed sizing or no scrolling              | Test narrow layouts                       |
| Unknown API                   | Version mismatch                          | Check installed version and documentation |

## 8. Review questions

1. Who creates the Page passed to main?
2. How does a class differ from an instance?
3. Why does constructing a Text object not necessarily display it?
4. How do `content` and `controls` differ?
5. How does a control tree differ from a call stack?
6. Why should a factory return fresh control instances?
7. How do `on_click=start` and `on_click=start()` differ?
8. Identify declarative construction and imperative updates in the examples.

## 9. Completion checklist

- [ ] Run all five examples.
- [ ] Modify properties and predict their effects.
- [ ] Draw a control tree.
- [ ] Implement the course card factory.
- [ ] Update an existing control from a callback.
- [ ] Test the mini-lab at a phone viewport.

## References

- [Flet documentation](https://flet.dev/docs/)
- [Flet controls](https://flet.dev/docs/controls/)
- [Flet source and releases](https://github.com/flet-dev/flet)

Next: Lesson 02 — Controls and Widgets.
