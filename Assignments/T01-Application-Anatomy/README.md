<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T01-Application-Anatomy
name: T01-Application-Anatomy
title: Application Anatomy
description: Take a Flet app apart, from entry point and Page to the control tree,
  building blocks and updates, then build a basic application.
category: Assignments
date_due:
  month: 1
  day: 27
  year: 2027
  hour: 2359
```

</details>

# Module 01: Application Anatomy


<center><img src="./images/progress-01.svg" width="600"></center>

**Practical application:** Basic application

> **Time:** 90–120 minutes
> **You need:** Module 00 done, an active venv with Flet installed, and Python functions, lists and dicts.

---

## Learning objectives

By the end of this module you can:

1. Say **what runs when** in a Flet app: module level, `main()`, and event handlers.
2. Configure the **Page** and use its **slots** (app bar, floating action button, bottom bar).
3. Treat controls as **objects**: create them, set properties, and attach them to the screen.
4. Read and draw a **control tree**, and know when to use `content` and when to use `controls`.
5. Write **building-block functions** that turn data into controls.
6. **Update** the screen by changing properties or changing the tree.
7. Organise a complete **basic application** with a standard file layout.

---

## 1. Background

In Module 00 you ran a few apps. Now we open one up. Every Flet app, from "Hello World" to the capstone, is built from the same small set of parts:

```mermaid
flowchart TD
    R["ft.run(main)"] -->|"new session (tab, window, phone)"| M["main(page)"]
    M --> B["Build the control tree<br/>(page properties, slots, body)"]
    B --> W["Wait for events"]
    W -->|"tap, type, resize…"| H["Event handler"]
    H --> C["Change controls<br/>(properties or tree)"]
    C --> U["Update → client redraws"]
    U --> W
```

1. **`ft.run(main)`** starts Flet.
2. For every new **session**, Flet creates a **Page** and calls **`main(page)`**.
3. `main` **builds a tree of controls** on that page.
4. The app then **waits for events**.
5. **Event handlers** change controls, and the changes are **sent to the client**.

Steps 4–5 repeat for as long as the app is open. That loop is the whole app.

### Declarative vs imperative (a word you'll see in docs)

In this module, you build the screen once and then **change specific controls** when something happens (`status.value = "Running"`). This is called the **imperative** style. It is the classic Flet style and the easiest place to start.

Flet 1.x also offers a **declarative** style (`@ft.component`, `ft.use_state`), where you describe what the screen should look like for a given state and Flet works out the changes. **From Module 05 on, this course uses the declarative style.** Module 05 introduces it, along with Python decorators (the `@` syntax). Everything in this module still applies there, because components return the same controls and build the same control tree.

---

## 2. The examples

All commands are run **from this module's folder** with the venv active.

| #   | File                                                                         | Big idea                                           |
| --- | ---------------------------------------------------------------------------- | -------------------------------------------------- |
| 01  | [`examples/01_lifecycle.py`](examples/01_lifecycle.py)                       | What runs when: module level, `main()` per session |
| 02  | [`examples/02_the_page.py`](examples/02_the_page.py)                         | Page properties, slots, and the body               |
| 03  | [`examples/03_controls_are_objects.py`](examples/03_controls_are_objects.py) | Controls are Python objects                        |
| 04  | [`examples/04_control_tree.py`](examples/04_control_tree.py)                 | The control tree, printed for you                  |
| 05  | [`examples/05_building_blocks.py`](examples/05_building_blocks.py)           | Functions that return controls, and data → UI      |
| 06  | [`examples/06_updating_the_screen.py`](examples/06_updating_the_screen.py)   | Changing the screen after it is built              |
| 07  | [`examples/07_basic_application.py`](examples/07_basic_application.py)       | **Basic application**: everything together         |

Several examples `print()` to the terminal on purpose, so **keep an eye on the terminal** as well as the window.

---

### Example 01: The life of a Flet app

```bash
flet run --web examples/01_lifecycle.py
```

Once it opens, **copy the URL into a second browser tab** (or open it on your phone). Then look at the terminal:

```text
>>> module level: the file is being loaded
>>> calling ft.run(main)
>>> main() called - session #1 (id VumJ7OLWl2HdJabF)
>>> main() finished for session #1 - now waiting for events
>>> main() called - session #2 (id ...)
>>> main() finished for session #2 - now waiting for events
```

The file has three regions, and each runs at a different time:

| Region                                               | Runs                                            | Shared?                                         |
| ---------------------------------------------------- | ----------------------------------------------- | ----------------------------------------------- |
| **Module level** (top of file, outside any function) | **Once**, when Python loads the file            | Shared by **every** session                     |
| **`main(page)`**                                     | **Once per session**: each tab, window or phone | Local variables belong to **that session only** |
| **Event handlers** (Example 06)                      | Each time the event happens                     | Belong to the session that created them         |

Two things to notice:

- **`main()` returning does not end the app.** The session stays alive and Flet waits for events. Close the tab and you'll see the `disconnected` line.
- **Module-level variables are shared by everyone.** `sessions_started` counts every session, which is fine for a demo. If you stored one user's shopping cart there, every user would see the same cart. Per-user data belongs inside `main()`. (Module 05 is all about this.)

> **Why `if __name__ == "__main__":`?** It means "only start the app if this file was run directly, not imported". This matters later, when tests and other files import your code.

---

### Example 02: The Page

```bash
flet run examples/02_the_page.py
```

`page` is the root of the screen. It has three kinds of things:

```mermaid
flowchart TD
    P[Page] --> props["Properties<br/>title, padding, spacing, bgcolor,<br/>scroll, alignment…"]
    P --> slots["Slots (fixed places)"]
    P --> body["Body: page.controls (a list)"]
    slots --> A[appbar]
    slots --> F[floating_action_button]
    slots --> BB[bottom_appbar]
    body --> c0["controls[0]"]
    body --> c1["controls[1]"]
    body --> c2["…"]
```

- **Properties** configure the page itself. `padding` is the space around the body, `spacing` is the gap between body controls, and `scroll` makes the body scrollable when it is too tall for the screen.
- **Slots** are special positions. You **assign** to them (`page.appbar = ...`) rather than `add` them, because an app bar always sits at the top and a floating action button always floats bottom-right.
- **The body** is `page.controls`, an ordinary **Python list** of controls stacked top to bottom. `page.add(...)` appends to it.

The terminal prints `Body has 3 controls`: the app bar and the buttons are **not** in `page.controls`.

**Try:** change each line marked `# <-- try` and save. Hot reload shows the effect immediately.

> `page.title` sets the **window/tab** title. On a phone there is no title bar, so use an `AppBar` for a visible title.

---

### Example 03: Controls are objects

```bash
flet run examples/03_controls_are_objects.py
```

`ft.Text` is a **class**. `ft.Text("hi")` creates an **instance**, a Python object. The object has **properties** (`value`, `size`, `color`, `visible`, …) that you can read and change like any attribute.

| Code                                               | Lesson                                                             |
| -------------------------------------------------- | ------------------------------------------------------------------ |
| `ft.Text("…", size=28)`                            | Set properties in the constructor…                                 |
| `subtitle = ft.Text()` then `subtitle.value = "…"` | …or afterwards. Same result                                        |
| `ghost = ft.Text("…")` never added                 | **Created ≠ displayed.** Only controls attached to the page appear |
| `ft.Text("…", visible=False)`                      | Attached but hidden. Set `visible = True` later to show it         |
| `same_label = label` then `same_label.value = …`   | Assignment **does not copy**. Both names point to one object       |
| `page.controls.append(…)`, `.insert(0, …)`         | The body is a list, and list methods work                          |

Compare the terminal output with the code:

```text
ghost on page?   = False
label is same_label? = True
body control count = 6
```

**Try:** add `ghost` to the page with `page.add(ghost)`. Then make the hidden text visible.

---

### Example 04: The control tree

```bash
flet run examples/04_control_tree.py
```

A screen is a **tree** of controls. Controls hold their children in one of two ways:

| Property    | Holds                  | Used by                                                    |
| ----------- | ---------------------- | ---------------------------------------------------------- |
| `content=`  | **One** child control  | `Container`, `Card`, `BottomAppBar`, …                     |
| `controls=` | A **list** of children | `Column` (vertical), `Row` (horizontal), and the page body |

The example builds a profile card, then **prints its own tree**, both to the terminal and on screen:

```text
Page
    appbar: AppBar
        title: Text "Directory"
    controls[0]: Card
        content: Container
            content: Column
                controls[0]: Text "Ada Lovelace"
                controls[1]: Row
                    controls[0]: Icon SCHOOL
                    controls[1]: Text "Computer Science"
                controls[2]: Row
                    controls[0]: Icon EMAIL
                    controls[1]: Text "ada@example.edu"
```

As a diagram:

```mermaid
flowchart TD
    P[Page] --> A[AppBar] --> T0["Text: Directory"]
    P --> Card --> Container --> Column
    Column --> T1["Text: Ada Lovelace"]
    Column --> R1[Row] --> I1[Icon SCHOOL] & T2["Text: Computer Science"]
    Column --> R2[Row] --> I2[Icon EMAIL] & T3["Text: ada@example.edu"]
```

Three views of the same thing: **the code's indentation, the printed tree, and the pixels on screen all match.** Learning to move between them is the most useful skill in this module.

Why the nesting? Each layer does one job. `Card` draws the raised surface. `Container` adds padding. `Column` stacks its children vertically, and each `Row` lines up an icon with its label. (Module 03 covers layout in depth.)

**Try:**
1. Before running, sketch the tree you expect if you move the `Icon(SCHOOL)` out of its `Row` and directly into the `Column`. Then do it and compare.
2. Try `ft.Container(controls=[...])`. Read the error. A `Container` takes one `content`. To hold several children, put a `Column` inside it.

---

### Example 05: Building blocks

```bash
flet run examples/05_building_blocks.py
```

Big nested expressions get unreadable fast. Professional Flet code breaks the screen into **small functions that build and return part of the tree**:

```python
def person_card(person: dict) -> ft.Card:
    return ft.Card(content=ft.Container(padding=16, content=ft.Row([...])))
```

Three habits shown here that you'll use for the rest of the course:

1. **One function, one piece of UI.** `section_title`, `stat_tile` and `person_card` each have a clear job, and `main()` reads like a table of contents.
2. **Every call returns fresh controls.** `person_card` runs four times and makes four separate cards. A control object can only be in **one place** in the tree, so never add the same instance twice. Call the function again instead.
3. **Data is separate from UI.** `PEOPLE` is a plain list of dicts with no Flet in it. One line turns data into controls:

   ```python
   *[person_card(p) for p in PEOPLE]
   ```

   The `*` unpacks the list so each card becomes a separate argument to `page.add()`. Add a person to `PEOPLE`, save, and a new card appears with no UI changes. Derived values come from the data too (`len(PEOPLE)`, `min(...)`), so they are never out of date.

These functions are sometimes called *factory functions* or *components*. Module 15 develops them into a full app architecture.

**Try:** add a fifth pioneer, and add an `"field"` key to every dict and show it on the card.

---

### Example 06: Updating the screen

```bash
flet run examples/06_updating_the_screen.py
```

After `main()` builds the screen, the app changes by **modifying the tree** in event handlers. There are two kinds of change:

| Kind                                         | Example                                                     | Effect                    |
| -------------------------------------------- | ----------------------------------------------------------- | ------------------------- |
| Change a **property** of an existing control | `status.value = "Running"`                                  | Same control, new look    |
| Change the **structure** of the tree         | `log.controls.append(ft.Text(...))`, `log.controls.clear()` | Controls added or removed |

**Controls you plan to change need a name.** `status` and `log` are variables created in `main()`, so the handler functions defined inside `main()` can reach them.

#### Getting changes to the screen

Changing `status.value` changes the **Python object**, but the **client** also needs to hear about it. There are three ways:

| How                | What it sends                                                                                              | Used in                          |
| ------------------ | ---------------------------------------------------------------------------------------------------------- | -------------------------------- |
| `page.update()`    | Every pending change on the page                                                                           | `start`, `add_line`, `clear_log` |
| `control.update()` | Changes to just that control and its children (less work)                                                  | `pause`                          |
| **Auto-update**    | Flet 1.x sends pending changes **automatically when an event handler returns** (and when `main()` returns) | `reset` (no update call at all)  |

Press all three buttons: they all work. So why call `update()` at all?

- **It shows intent.** A reader can see exactly where the screen changes.
- **It is required outside event handlers.** Timers, background tasks and live data (Module 13) do not get auto-update.
- **Most Flet tutorials, docs and AI-generated code use it**, so you need to recognise it.

**Course convention:** we call `page.update()` (or `control.update()`) at the end of handlers that change the screen. It is harmless with auto-update and essential without it.

#### Handler details

- `on_click=start` passes **the function**. `on_click=start()` would **call it immediately** while building the screen and pass its return value (`None`). This is a classic bug.
- A handler can take the event `e` (`def start(e):`) or nothing (`def reset():`). Flet checks which one you wrote.
- `e.control` is the control that fired the event. `add_line` uses it to read the button's label.
- `nonlocal log_count` lets a handler **reassign** a variable that belongs to `main()`. You need it for `count += 1`, but not for `status.value = ...`, because that changes an attribute of an object and does not reassign the variable.

Module 04 covers events in depth and Module 05 covers state.

**Try:** add a **Stop** button that sets the status to "Stopped" in red. Then try `on_click=start()` (with the parentheses) and explain what happens.

---

### Example 07: A basic application

```bash
flet run examples/07_basic_application.py
flet run --android examples/07_basic_application.py   # or --ios
```

This is the module's practical application: a home screen for a CS club. It has an app bar with an **info** action that shows and hides an "about" box. Below that come a header and meeting cards built from data, a **floating action button** that counts interested people, and a **bottom bar** that shows the count.

The new idea here is **organisation**. The file follows a layout we will reuse in every module:

```text
1. imports
2. constants and data            APP_TITLE, ACCENT, MEETINGS: plain Python
3. building-block functions      header(), section_title(), meeting_card()
4. main(page)
     a. page setup               title, padding, scroll, phone-sized window
     b. controls that change     interested_text, about_box: named variables
     c. event handlers           toggle_about(), im_interested()
     d. assemble the screen      slots first, then page.add(body)
5. ft.run(main)
```

Each idea from this module appears somewhere in it:

| Idea                          | Where                                                                              |
| ----------------------------- | ---------------------------------------------------------------------------------- |
| Module level vs `main()`      | Data and constants at top; per-session `interested_count` inside `main()`          |
| Page properties and slots     | `page.padding`, `page.scroll`; `appbar`, `floating_action_button`, `bottom_appbar` |
| Controls as objects           | `about_box.visible = not about_box.visible`                                        |
| Control tree                  | `meeting_card` builds a Card → Container → Row → Icon and Column tree              |
| Building blocks and data → UI | `*[meeting_card(m) for m in MEETINGS]`, and `len(MEETINGS)` in the header          |
| Updating                      | Both handlers change existing controls, then call `page.update()`                  |

**Try:** open it on your phone, tap 👍 a few times, then open it in a browser at the same time. Each session has its own count. Why? (Hint: Example 01.)

---

## 3. Common mistakes

| Symptom                                                     | Cause                                                                | Fix                                                         |
| ----------------------------------------------------------- | -------------------------------------------------------------------- | ----------------------------------------------------------- |
| A control doesn't appear                                    | Created but never attached                                           | `page.add(it)` or put it in a parent's `content`/`controls` |
| Handler runs at startup, then never again                   | `on_click=handler()`                                                 | `on_click=handler` (no parentheses)                         |
| `TypeError` about `controls` on a Container                 | Container takes one `content`                                        | Wrap the children in a `Column` or `Row`                    |
| `RuntimeError: ... Control must be added to the page first` | Called `.update()` on a control that isn't on the page               | Add it first, or call `page.update()`                       |
| Text doesn't change                                         | Reassigned a variable (`status = "Running"`) instead of the property | `status.value = "Running"`                                  |
| `UnboundLocalError` in a handler                            | `count += 1` on a variable from `main()`                             | Add `nonlocal count`                                        |
| Every user sees the same data                               | Data stored at module level                                          | Keep per-user data inside `main()`                          |
| Content cut off at the bottom                               | Body too tall                                                        | `page.scroll = ft.ScrollMode.AUTO`                          |

---

## 4. Exercise: My Semester

**Goal:** build a basic application about your current semester, using the layout from Example 07.

Start from [`exercise/my_semester.py`](exercise/my_semester.py):

```bash
flet run exercise/my_semester.py
```

Complete the numbered `TODO`s:

1. Set `STUDENT_NAME` and `SEMESTER`.
2. Fill `COURSES` with **at least three** courses (code, title, credits, instructor).
3. `header()` returns a styled `Container` with your name and semester.
4. `course_card(course)` returns a `Card` showing all four fields, using **at least one `Row` and one `Column`**. Build the cards from `COURSES` with a list comprehension.
5. Show **total credit hours, computed from `COURSES`**. Don't hard-code the number.
6. Add a motivation `Text` and a **floating action button** that changes **that same Text** to the next message in `MOTIVATION`, wrapping around at the end. *(This changes a property.)*
7. Add a `TextField` and an **Add note** button. Each press **adds a new `Text`** to a notes `Column` and clears the field. *(This changes the structure.)*
8. Add an `AppBar` with a title and at least one `IconButton` action. What the action does is up to you. Showing or hiding something with `visible` is a good choice.
9. Run the app and save the **tree printed in the terminal** as `tree.txt`.

### What to submit

1. `my_semester.py`
2. `tree.txt` (the printed tree)
3. A **screenshot** of the app running on a phone (or browser device mode)
4. Short answers (2–3 sentences each):
   - **a.** Point to one place where your app changes a **property** and one where it changes the **structure** of the tree.
   - **b.** If you moved `COURSES` inside `main()`, would anything change for the user? What if `notes` were created at module level and two people used the app at once?
   - **c.** In `tree.txt`, find one `content:` and one `controls[...]:` line. Explain why each control uses the one it does.

### Grading checklist

- [ ] Runs without errors; follows the five-part file layout
- [ ] At least three courses, rendered by `course_card` from data
- [ ] Total credits computed from data
- [ ] FAB changes an **existing** Text (no new Text created per press)
- [ ] Add note **adds** a new control each press and clears the field
- [ ] AppBar with an action
- [ ] `tree.txt` matches the code
- [ ] Written answers show understanding of property vs structure, module vs session, and content vs controls

**Stretch (optional):**
- Colour-code each course card by credit hours (e.g. 4-credit courses get a different `bgcolor`).
- Add a **Clear notes** button.
- Make the AppBar action toggle between showing all course details and a compact view (hide the instructor line using `visible`).

---

## 5. Review questions

1. How many times does module-level code run? How many times does `main()` run if three people open the app?
2. What is the difference between `page.appbar = ...` and `page.add(...)`?
3. Why does `ft.Text("hi")` on its own not show anything?
4. When do you use `content=` and when `controls=`?
5. Why should `person_card()` return a **new** card on each call instead of reusing one?
6. Name the three ways a change reaches the screen. Which one doesn't work from a background task?
7. What is the difference between `on_click=save` and `on_click=save()`?
8. Why does `status.value = "x"` work in a handler without `nonlocal`, but `count += 1` doesn't?

---

## 6. Key terms

| Term                         | Meaning                                                                                                                              |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| **Session**                  | One connected client (tab, window, phone). Each gets its own `main(page)`                                                            |
| **Page**                     | The root of a session's screen: properties, slots and body                                                                           |
| **Slot**                     | A fixed position on the page, such as `appbar`, `floating_action_button` or `bottom_appbar`                                          |
| **Body**                     | `page.controls`, the list of controls stacked on the page                                                                            |
| **Control tree**             | The hierarchy of controls: parents hold children via `content` or `controls`                                                         |
| **Property**                 | An attribute of a control (`value`, `size`, `visible`, …)                                                                            |
| **Building-block function**  | A function that builds and returns part of the tree                                                                                  |
| **Event handler**            | A function Flet calls when something happens (`on_click=…`)                                                                          |
| **Auto-update**              | Flet 1.x sending pending changes after each handler and after `main()`                                                               |
| **Imperative / declarative** | Change specific controls yourself (Modules 01–04) / describe the screen for a state and let Flet work out the changes (Module 05 on) |

---

## 7. Completion checklist

- [ ] Ran Examples 01–07 and watched the terminal output
- [ ] Opened Example 01 in two tabs and explained the session numbers
- [ ] Sketched a control tree before running code, then checked it
- [ ] Used every `Try:` prompt at least once
- [ ] Exercise submitted

**Next:** Module 02: Controls and widgets. A tour of the controls you'll use most (text, buttons, inputs, images, icons), built into an interactive control gallery.

## References

- [Flet docs: getting started](https://flet.dev/docs/)
- [Flet controls reference](https://flet.dev/docs/controls/)
- [Flet icons browser](https://flet.dev/docs/reference/icons)
