<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T11-Dialogs-and-Notifications
name: T11-Dialogs-and-Notifications
title: Dialogs and Notifications
description: Choosing the quietest message that works; alert dialogs, modal and not;
  dialogs as state with use_dialog; awaiting an answer with a Future; SnackBars with
  Undo, banners and badges; bottom sheets and menus; date and time pickers; progress
  dialogs that can be cancelled; in-app reminders and an inbox; build a task manager.
category: Assignments
date_due:
  month: 3
  day: 10
  year: 2027
  hour: 2359
```

</details>

# Module 11: Dialogs and Notifications

<center><img src="./images/progress-11.svg" width="600"></center>

**Practical application:** Task manager

> **Time:** 4 hours
> **You need:** Module 05 (components, `use_state`), Module 06 (forms and validation) and Module 10 (lists, frozen dataclasses, `replace()`, SnackBar with Undo). Until now, everything an app said appeared in the page itself. This module is about the things that appear **on top**: dialogs, sheets, menus, pickers, banners and notifications, and when each is the right choice.

---

## Learning objectives

By the end of this module you can:

1. Choose the **quietest** way to tell or ask the user something: tooltip, badge, SnackBar, banner, bottom sheet, menu or dialog.
2. Show **alert dialogs**, modal and non-modal, and explain when `on_dismiss` runs.
3. Drive a dialog from **state** with `ft.use_dialog`, including a form that validates as you type.
4. Write a helper that **waits for an answer**: `if await confirm(...)`.
5. Show **SnackBars** with an action, **banners** that stay until the problem is fixed, and **badges** that count.
6. Offer choices in a **bottom sheet** or a **popup menu**.
7. Let the user pick a **date and time**, without the time zone trap.
8. Show **progress** for slow work, and let the user **cancel** it.
9. Build **in-app reminders** that also go into an inbox, so nothing important lives only in a SnackBar.

---

## 1. Background

### 1.1 The quietest message that works

Every message interrupts the user a little. Some interrupt a lot. Pick the **least interruption** that still gets the job done:

```text
   quiet ◀──────────────────────────────────────────────────────────▶ loud

   Tooltip     Badge       SnackBar      Banner        Sheet / Menu    Dialog
   "what is    "3 new"     "Saved."      "You're       "What do you    "Delete 3
    this?"                 [Undo]        offline."      want to do?"    tasks?"
                                         [Retry]                        [Cancel][Delete]
   on hover    on an       a few sec,    stays until   until you        blocks EVERYTHING
               icon        then gone     you act       choose           until you answer
```

| Use a…           | When                                                         | Example                                     |
| ---------------- | ------------------------------------------------------------ | ------------------------------------------- |
| **Tooltip**      | An icon needs a label                                        | "Sort", "Notifications (2 new)"             |
| **Badge**        | Something is waiting, but needn't be seen now                | 2 unread notifications on the bell          |
| **SnackBar**     | "That worked", with at most one action (often Undo)          | "Deleted “Read chapter 7”" [Undo]           |
| **Banner**       | A problem that stays until it's fixed or dismissed           | "You're offline", "2 tasks are overdue"     |
| **Bottom sheet** | A few choices or a small form, within thumb reach            | Actions for a task; quick add               |
| **Menu**         | A short list of commands from a button                       | ⋮ Edit / Delete; Sort by…                   |
| **Dialog**       | A decision the user **must** make before going on            | "Discard your draft?"                       |
| **Inline**       | Anything about one field or one place on the page            | "A task needs a title" under the field      |

Two rules of thumb:

- **Don't ask "Are you sure?" if you can offer Undo** (Module 10). Save dialogs for things that can't be undone.
- **Never put the only copy of something important in a SnackBar.** It disappears after a few seconds, and a new one replaces it (1.6).

### 1.2 Showing and closing a dialog

Dialogs, sheets, banners, SnackBars and pickers are all **dialog controls**. They aren't placed in the page; they're shown on top of it:

```python
page.show_dialog(ft.AlertDialog(
    title=ft.Text("Delete this task?"),
    actions=[ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog()),
             ft.FilledButton("Delete", on_click=delete_it)],
))
...
page.pop_dialog()          # closes the dialog on top
```

Dialogs **stack**: show a second dialog from the first and `pop_dialog()` closes only the top one.

**Modal or not?**

| `modal=False` (default)                                  | `modal=True`                                          |
| -------------------------------------------------------- | ----------------------------------------------------- |
| Tap outside, or press Esc, to close it                   | Only its buttons close it                             |
| Information, or a choice where "no answer" is fine       | A decision that needs an answer; a half-typed form    |

**`on_dismiss` runs whenever a dialog closes**: a tap outside, Esc, `pop_dialog()` after OK, or `use_dialog` closing it. (One exception we found: a date or time picker closed by choosing a value runs `on_change` only.) So `on_dismiss` is the place for "whatever happened, it's closed now" work, not for "the user said no".

### 1.3 Dialogs as state: `use_dialog`

In a component, a dialog can be **part of the state**, like everything else:

```python
editing, set_editing = ft.use_state(None)

ft.use_dialog(
    ft.AlertDialog(title=ft.Text(f"Edit {editing.title}"), ...)
    if editing else None
)
```

While `editing` is set, the dialog is open; set it to `None` and it closes. Because the dialog is rebuilt on every render like the rest of the screen, its contents update live: an error under a field, a disabled Save button, a progress bar filling up.

The trap: **a non-modal dialog closed by a tap outside doesn't change your state.** `editing` still holds the task, so the next tap on "Edit" sets the same value, nothing re-renders, and the dialog never opens again. Always reset the state in `on_dismiss`:

```python
ft.AlertDialog(..., on_dismiss=lambda e: set_editing(None))
```

`use_dialog` needs the dialog itself: build it inline or in a plain function, not in an `@ft.component`.

### 1.4 Waiting for an answer

With Example 01's style, "what happens next" goes inside the dialog's button handlers. Two questions in a row become a tangle. Instead, write a helper that **waits**:

```python
async def confirm(page, question, yes="OK") -> bool:
    future = asyncio.get_running_loop().create_future()

    def answer(value):
        if not future.done():
            future.set_result(value)
        page.pop_dialog()

    page.show_dialog(ft.AlertDialog(
        modal=True, title=ft.Text(question),
        actions=[ft.TextButton("Cancel", on_click=lambda e: answer(False)),
                 ft.FilledButton(yes, on_click=lambda e: answer(True))],
        on_dismiss=lambda e: future.done() or future.set_result(None),
    ))
    return bool(await future)
```

```python
async def clear_completed(e):
    if await confirm(page, "Clear 3 completed tasks?", "Clear"):
        ...
```

An **`asyncio.Future`** is a box for a result that doesn't exist yet. `await future` pauses this handler (not the app) until a button puts a value in the box. Module 13 explains async properly; for now, the shape above is all you need.

| Style                        | Good for                                                                 |
| ---------------------------- | ------------------------------------------------------------------------ |
| `show_dialog` + handlers     | One-off messages: About, a single confirm                                |
| `use_dialog` (state)         | Dialogs whose contents change: forms, progress, anything shown "while X" |
| `await confirm(...)`         | Questions in the middle of a sequence of steps                           |

### 1.5 SnackBars, banners and badges

```python
page.show_dialog(ft.SnackBar(
    ft.Text("Deleted “Read chapter 7”"),
    action="Undo", on_action=undo,     # one short verb
    duration=4000,                     # milliseconds
    behavior=ft.SnackBarBehavior.FLOATING, show_close_icon=True,
))
```

A **Banner** sits at the top, under the app bar, and pushes the page down. It stays until your code closes it, so show it **while a condition holds** (`use_dialog(Banner(...) if offline else None)`) and give it one or two actions: "Retry", "Mark done", "Dismiss".

A **Badge** is a small count on an icon:

```python
ft.IconButton(icon=ft.Icon(ft.Icons.NOTIFICATIONS_OUTLINED,
                           badge=ft.Badge(label="2") if unread else None))
```

### 1.6 One SnackBar at a time

Show three SnackBars in a row and you see **only the last one**: each new SnackBar replaces the one on screen. Example 04's "Three in a row" button shows it.

This is why Example 07 puts every reminder in an **inbox** (the bell) as well as in a SnackBar. If an Undo SnackBar replaces the reminder, or the user looks away, the reminder is still there.

### 1.7 Bottom sheets and menus

```python
ft.BottomSheet(show_drag_handle=True, content=ft.Column(tight=True, controls=[...]))

ft.PopupMenuButton(icon=ft.Icons.MORE_VERT, items=[
    ft.PopupMenuItem("Edit", icon=ft.Icons.EDIT, on_click=...),
    ft.PopupMenuItem(),                                   # a divider
    ft.PopupMenuItem("Delete", icon=ft.Icons.DELETE, on_click=...),
])
ft.PopupMenuItem("Title", checked=True)                   # a tick: "sort by"
```

A bottom sheet suits a **thumb**: it rises from the bottom of a phone, and drags away. A menu suits a **mouse**. Many apps offer both: tap a row for a sheet, or use its ⋮ menu. A sheet can hold a small **form** too, which is quicker than a new screen and less in the way than a dialog.

### 1.8 Date and time pickers

```python
ft.use_dialog(ft.DatePicker(value=..., first_date=..., last_date=...,
                            on_change=date_picked, on_dismiss=...) if picking == "date" else None)
ft.use_dialog(ft.TimePicker(value=datetime.time(9, 0),
                            on_change=time_picked, on_dismiss=...) if picking == "time" else None)
```

Pickers are dialog controls, so `use_dialog` opens them. Two traps:

1. **Close it yourself in `on_change`.** If the state still says "picking" after a choice, the next render opens the picker again.
2. **The DatePicker returns local midnight, written in UTC.** In Texas (UTC−6), choosing 19 December gives `2026-12-19 06:00 UTC`: still the 19th. In Berlin (UTC+1) it gives `2026-12-18 23:00 UTC`, and `.date()` says the **18th**. Convert first:

```python
def date_picked(e):
    day = e.control.value.astimezone().date()     # UTC -> your time zone, THEN the date
```

### 1.9 Progress, and cancelling it

For work the user must wait for, show a **modal** dialog (so a stray tap doesn't hide it), with:

- a `ProgressRing` when you can't tell how long it will take ("Talking to the server…"), or
- a `ProgressBar(value=done / total)` when you can count the steps ("4 of 7 done").

And a **Cancel** button that really stops the work. Keep the running task in a ref, and cancel it:

```python
worker = ft.use_ref(None)
worker.current = asyncio.create_task(work())     # start
worker.current.cancel()                          # Cancel button
```

Inside `work()`, `except asyncio.CancelledError:` tidies up (closes the dialog, says "cancelled") and then `raise`s, so the task ends as cancelled.

### 1.10 Notifications: in the app, not the phone

The notifications in this module are **in-app**: SnackBars, banners, badges and an inbox, shown while the app is open. Core Flet has no API for **system** notifications (the ones in the phone's notification shade, which arrive while the app is closed). Those need a platform push service or an extension package, and some thought about permissions, so they wait for Module 16 (device features).

Core Flet does give you two helpers worth knowing: `ft.HapticFeedback` (a small buzz on phones) and `ft.SemanticsService` (`announce_message`, which makes screen readers read a message aloud).

### 1.11 New tools in this module

| Tool                                                                     | What it's for                                               |
| ------------------------------------------------------------------------ | ----------------------------------------------------------- |
| `page.show_dialog(d)`, `page.pop_dialog()`                               | Show a dialog control; close the top one                    |
| `ft.AlertDialog(modal=, title=, content=, actions=, on_dismiss=)`        | A dialog                                                    |
| `ft.use_dialog(d if condition else None)`                                | A dialog that's open while a state condition holds          |
| `asyncio.get_running_loop().create_future()`, `await future`             | Wait for an answer                                          |
| `ft.SnackBar(content, action=, on_action=, duration=, behavior=)`        | A short message at the bottom                               |
| `ft.Banner(leading=, content=, actions=)`                                | A message at the top that stays                             |
| `ft.Icon(..., badge=ft.Badge(label=...))`                                | A count on an icon                                          |
| `ft.BottomSheet(content=, show_drag_handle=True)`                        | A sheet that rises from the bottom                          |
| `ft.PopupMenuButton(items=[ft.PopupMenuItem(...)])`                      | A drop-down menu; `PopupMenuItem()` is a divider            |
| `ft.DatePicker(...)`, `ft.TimePicker(...)`                               | Choose a date or a time                                     |
| `ft.ProgressRing()`, `ft.ProgressBar(value=)`                            | "Working…" and "this far"                                   |
| `asyncio.create_task(...)`, `task.cancel()`, `asyncio.CancelledError`    | Start work you can stop                                     |
| `ft.use_effect(async_fn, [])`                                            | A loop that runs while the component is on screen (a clock) |

---

## 2. The examples

Run each from this module's folder with the venv active, e.g. `flet run examples/01_alert_dialogs.py`.

| #   | File                                                                         | Topic                                                                    |
| --- | ---------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| —   | [`examples/tasks.py`](examples/tasks.py)                                     | Sample tasks, `describe_due()` and priority icons (`python examples/tasks.py` checks them) |
| 01  | [`examples/01_alert_dialogs.py`](examples/01_alert_dialogs.py)               | `show_dialog`, modal vs non-modal, `on_dismiss`, a three-way choice       |
| 02  | [`examples/02_dialog_as_state.py`](examples/02_dialog_as_state.py)           | `use_dialog`: a live-validating edit dialog, and the `on_dismiss` trap    |
| 03  | [`examples/03_await_an_answer.py`](examples/03_await_an_answer.py)           | `confirm`, `choose` and `ask_text`: helpers that wait for an answer       |
| 04  | [`examples/04_snackbars_and_banners.py`](examples/04_snackbars_and_banners.py) | SnackBar options, one at a time, an offline Banner, a Badge             |
| 05  | [`examples/05_sheets_and_menus.py`](examples/05_sheets_and_menus.py)         | Action sheet, quick-add sheet, row ⋮ menu, "sort by" with ticks           |
| 06  | [`examples/06_pickers_and_progress.py`](examples/06_pickers_and_progress.py) | Date then time picker; spinner and progress bar dialogs with Cancel       |
| 07  | [`examples/07_task_manager.py`](examples/07_task_manager.py)                 | **Task manager**: everything together, with reminders and an inbox        |

---

### Example 01: Alert dialogs

- Press **About** (ⓘ), then tap outside it. It closes, and the log says `on_dismiss` ran. Open it again and press OK: `on_dismiss` runs again. It runs on **every** close.
- Delete a task with its 🗑. The dialog is **modal**: tap outside and nothing happens. The red Delete button uses the ERROR colour role, because it can't be undone.
- Press **Leave the new-task form**: "Save your draft?" with three choices (Discard, Cancel, Save). The docstring explains why "Keep editing" became "Cancel" (long labels stack vertically).

---

### Example 02: Dialogs as state

- Tap a task to edit it. Empty the title, then type 41 characters: the error and the disabled Save update as you type. Pick **High** and press Enter.
- Turn off the switch **Tips: reset state in on_dismiss**, open the tips (💡), and tap outside. `showing_tips` stays `True` (in red), and the 💡 button no longer works. Turn the switch back on and press **Reset showing_tips to False**: fixed.

---

### Example 03: Wait for an answer

- **Clear completed**: a modal confirm. Press Esc: nothing. Cancel: "Kept them."
- **Archive old…** asks two questions, one after the other, and the code reads top to bottom. Find the two `await`s.
- **Rename list**: press OK with the field empty, then type, then press Enter.
- Read `confirm()`. Every path (OK, Cancel, tap outside) puts **something** in the Future. What would happen to the handler if one didn't?

---

### Example 04: SnackBars, banners and badges

- Try each SnackBar. Press **Three in a row** and count how many you see.
- Archive a task, then Undo.
- Turn on **Offline**: a Banner appears and pushes the page down. Save a few times (the count of waiting changes goes up), then **Retry**: "Reconnecting…", then a SnackBar says how many synced.
- Press **Something happened** a few times, then the bell.

---

### Example 05: Bottom sheets and menus

- Tap a task: an **action sheet**. Drag it down, or tap above it, to close it.
- Use the ⋮ on a row: the same actions, as a menu.
- Sort by **Title** from the app bar: the tick moves.
- Press **+**: a form in a sheet. Add is disabled until you type; Enter adds.

---

### Example 06: Pickers and progress

- **Set due date**: pick a day, and the time picker opens next. Cancel the date picker: no time picker. Read `date_picked()` and the UTC trap (1.8).
- **Sync now**: a spinner, because nobody knows how long a server takes. Tap outside: nothing (it's modal). Press **Cancel**.
- **Export 7 tasks**: a bar that fills up, step by step.

---

### Example 07: Task manager (practical application)

```text
  ┌──────────────────────────────┐
  │ Tasks                  🔔² ⋮ │   bell: the inbox; ⋮ Clear completed
  │ ⚠ 2 tasks are overdue.       │   Banner: Dismiss / Mark done
  │            Dismiss Mark done │
  │ 🕑 14:57 (demo, +30) +15 min │   the demo clock
  │ [✓ To do (6) ][ Done (1)   ] │
  │ ☐ Email the project group  ⋮ │   tap: the edit sheet; ⋮ Edit / Delete
  │   — Overdue by 2 h           │
  │ ☐ Book a study room        ⋮ │
  │   ! Overdue by 10 min        │
  │                          (+) │   + : the add sheet, with pickers
  │ Reminder: “Book a study…” [Snooze] │
  └──────────────────────────────┘
```

The **demo clock** saves you waiting: **+15 min** moves the app's clock forward.

- Press **+15 min** once. "Book a study room" is due in 5 minutes: a reminder SnackBar appears, and the bell gets a badge. Open the bell, then close it: the badge goes.
- Press **+15 min** again. The task is late, and the Banner now says **2 tasks are overdue**. Press **Mark done**, then Undo: the tasks and the Banner come back.
- **Dismiss** the Banner. It stays away until a **new** task becomes overdue.
- Tap a task: the edit sheet. Set a due date and time with the pickers (they open on top of the sheet). Add a new task with **+**.
- Delete a task from its ⋮ menu, then Undo. Use the app bar's ⋮ to **Clear completed**: an awaited confirm.
- Read `needs_reminder()` and `check_reminders()`. Why is the reminder check in a `use_effect` instead of in the render?

---

## 3. Common mistakes

| Symptom                                                                    | Cause                                                                     | Fix                                                                        |
| -------------------------------------------------------------------------- | ------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| A dialog opens once, then its button stops working                         | A non-modal `use_dialog` dialog was closed by a tap outside; the state still says "open" | Reset the state in `on_dismiss`                              |
| The user taps outside a half-typed form and loses it                       | The dialog isn't modal                                                    | `modal=True` for forms and decisions                                       |
| Code in `on_dismiss` runs after the user pressed OK too                    | `on_dismiss` runs on every close                                          | Do "user said no" work in the Cancel button; in `on_dismiss`, only tidy up |
| `await confirm(...)` never returns                                         | One way of closing (tap outside, Esc) never set the Future                | Set a result on **every** path, and only `if not future.done()`            |
| `InvalidStateError` from a Future                                          | Set twice (a button, then `on_dismiss`)                                    | `if not future.done():` before `set_result`                                |
| Only the last of several SnackBars appears                                 | A new SnackBar replaces the current one                                   | One SnackBar per action; keep important things somewhere else too          |
| The Banner never goes away                                                 | It's shown with `show_dialog` and never popped, or its condition never changes | Show it with `use_dialog` while a condition holds                     |
| After Undo, the Banner doesn't come back                                   | Its `on_dismiss` ran when it closed, and marked it dismissed              | Undo clears that mark too (Example 07's `mark_done`)                       |
| A picker reopens right after you choose                                    | The "picking" state wasn't reset in `on_change`                           | Reset it in `on_change`, and in `on_dismiss`                               |
| The date is one day early for users east of Greenwich                      | `.date()` on the DatePicker's UTC value                                   | `e.control.value.astimezone().date()`                                      |
| `use_dialog` raises an error about a component                             | The dialog was built by an `@ft.component`                                | Build it inline or in a plain function                                     |
| Three dialog buttons appear in a column                                    | Their labels don't fit in one row                                         | Shorter labels ("Cancel", not "Keep editing")                              |
| Cancel closes the progress dialog but the work carries on                  | Cancel only changed the state                                             | Keep the task in a ref and call `.cancel()`                                |
| The app freezes during slow work                                           | `time.sleep()` in a handler                                               | `await asyncio.sleep()`, in an async handler or task                       |
| A Banner's `leading` doesn't change when you swap an Icon for a ProgressRing | A known limit: the Banner doesn't rebuild a changed `leading` type      | Change the Icon's `icon` instead (Example 04 swaps CLOUD_OFF for SYNC)     |

---

## 4. Exercise: Plant care

**Goal:** an app that tracks when each plant needs water, and reminds you, politely.

```text
  ┌──────────────────────────────┐        ┌──────────────────────────────┐
  │ Plant care                   │        │ Plant care                   │
  │ 💧 Fern, Basil and Peace lily│        │ ╭──────────────────────────╮ │
  │    need water                │        │ │ New plant                │ │
  │            Later   Water all │        │ │ [Name: basil           ] │ │
  │ 📅 Thu 17 Dec      ⏩ Next day│        │ │ You already have a basil │ │
  │ 💧 Fern                    ⋮ │  ───▶  │ │ [Water every: 7   days ] │ │
  │    1 day late · every 3 days │        │ │          Cancel   [Add]  │ │
  │ 💧 Basil                   ⋮ │        │ ╰──────────────────────────╯ │
  │    Water today · every 2 days│        │                              │
  │ ✿ Mint                     ⋮ │        │                              │
  │    Water tomorrow · every 2 d│        │                              │
  │                          (+) │        │                              │
  │ Watered 3 plants      [Undo] │        │                              │
  └──────────────────────────────┘        └──────────────────────────────┘
```

Start from [`exercise/plant_care.py`](exercise/plant_care.py). It **runs as it is**, with red TODO labels. **Next day** moves the app's date forward, so you can watch plants get thirsty.

### Part A: The rules, without a screen

| TODO | What                                                                                      |
| ---- | ----------------------------------------------------------------------------------------- |
| A1   | `next_watering(plant)`: the day it next needs water                                       |
| A2   | `days_left(plant, today)`: days until then; negative means late                           |
| A3   | `describe(days)`: "Water in 3 days", "Water tomorrow", "Water today", "2 days late"        |
| A4   | `thirsty(plants, today)`: due or late, the latest first                                   |
| A5   | `banner_text(names)`: "Fern needs water", "Fern, Basil and 2 more need water"             |
| A6   | `water(plants, ids, today)`: a new tuple with those plants watered                         |
| A7   | `check_plant(name, every_text, taken)`: the form's errors, as a dict                       |

```bash
python exercise/plant_care.py --test
```

All 10 checks must **PASS** before Part B.

### Part B: The app

```bash
flet run exercise/plant_care.py
```

| TODO | What                                                                         | Skills                                                  |
| ---- | ---------------------------------------------------------------------------- | ------------------------------------------------------- |
| B1   | `PlantRow`: icon, name, when to water, a ⋮ menu                              | `ListTile`, `PopupMenuButton` (Example 05)              |
| B2   | `plant_form`: the add/edit dialog with live errors                           | `use_dialog`, controlled fields (Example 02)            |
| B3   | `confirm`: ask "Delete Fern?" and wait for the answer                        | A Future (Example 03)                                   |
| B4   | `thirsty_banner`: "… need water", with Later and Water all                   | `Banner` (Example 04)                                   |
| B5   | `water_with_undo`: water, then a SnackBar with Undo                          | SnackBar, updater functions (Module 10, Example 07)     |

The plants, `join_names()`, the self-test and `App` are provided. `App` holds all the state and decides **when** each dialog shows; your B functions decide what it looks like and what its buttons do. Read `App` first.

### What to submit

1. `plant_care.py`
2. The output of `python exercise/plant_care.py --test` (10/10)
3. Three screenshots: the thirsty Banner; the form showing an error; the "Delete …?" dialog
4. Short answers:
   - **a.** Press **Water all**, then add a new plant, then press Undo. Is the new plant still there? Which line of B5 makes sure?
   - **b.** Why is the form dialog `modal=True`, but a "What's new" dialog wouldn't be?
   - **c.** In B3, what happens if the user closes the dialog some way other than the two buttons, and your `on_dismiss` doesn't set a result?

### Grading checklist

- [ ] `--test` passes 10/10
- [ ] Rows show the right icon and colour for late, today and later; the ⋮ menu has Water now, Edit, a divider and Delete
- [ ] The form validates as you type, Save/Add is disabled while there's an error, and Enter saves
- [ ] An empty field doesn't show red text, but can't be saved
- [ ] Delete asks first, and Cancel really cancels
- [ ] The Banner lists the thirsty plants; **Later** hides it until the next day; **Water all** waters them
- [ ] Undo after watering restores the old dates and keeps any other change
- [ ] **Next day** makes plants thirsty, and the Banner follows
- [ ] Written answers

**Stretch (optional):**
- **Action sheet:** tap a plant to open a bottom sheet with its details and the same actions (Example 05).
- **Watering history:** keep each plant's last five waterings, and show them in the sheet.
- **Inbox:** each new "needs water" goes into a list behind a bell with a Badge (Example 07).

---

## 5. Review questions

1. Put these in order from quietest to loudest, and give a use for each: Banner, Dialog, Tooltip, SnackBar, Badge.
2. Why is "Undo" usually better than "Are you sure?" When is a confirm dialog still right?
3. What's the difference between a modal and a non-modal dialog? Give one good use of each.
4. When does `on_dismiss` run? Why is it the wrong place for "the user pressed Cancel" logic?
5. Explain the `use_dialog` trap with a non-modal dialog, and its fix.
6. What is an `asyncio.Future`? Walk through what happens, step by step, when `await confirm(...)` runs and the user presses OK.
7. Three SnackBars are shown in quick succession. What does the user see? How does Example 07 make sure a reminder isn't lost?
8. When should you use a `ProgressRing`, and when a `ProgressBar`? What must a Cancel button really do?
9. A user in Tokyo picks 1 March in your DatePicker and your app saves 28 February. Why, and what's the fix?
10. Why does Example 07 check reminders in a `use_effect` rather than in the render function?

---

## 6. Key terms

| Term                   | Meaning                                                                                 |
| ---------------------- | --------------------------------------------------------------------------------------- |
| **Dialog control**     | A control shown on top of the page (dialogs, sheets, banners, SnackBars, pickers)       |
| **Modal**              | A dialog that blocks the page until one of its buttons is pressed                      |
| **Dismiss**            | Closing a dialog, by any means                                                          |
| **Future**             | A placeholder for a result that doesn't exist yet; `await` waits for it                 |
| **SnackBar**           | A brief message at the bottom, with at most one action                                  |
| **Banner**             | A message at the top that stays until the user acts or the problem is fixed             |
| **Badge**              | A small count or dot on an icon                                                         |
| **Bottom sheet**       | A panel that rises from the bottom of the screen                                        |
| **Action sheet**       | A bottom sheet listing what you can do to one item                                     |
| **Popup menu**         | A short list of commands that drops down from a button                                  |
| **Picker**             | A dialog for choosing a value, such as a date or time                                   |
| **Indeterminate / determinate progress** | "Working, no idea how long" (spinner) / "this far out of that much" (bar) |
| **Cancellation**       | Stopping work that has started: `task.cancel()`, `CancelledError`                       |
| **In-app notification** | A message shown by the app while it's open (SnackBar, banner, inbox)                   |
| **System notification** | A message in the phone's notification area, even when the app is closed (Module 16)   |

---

## 7. Completion checklist

- [ ] Saw `on_dismiss` run after OK as well as after a tap outside, in Example 01
- [ ] Broke and fixed the `use_dialog` trap in Example 02
- [ ] Found the two `await`s in Example 03's "Archive old…"
- [ ] Pressed "Three in a row" in Example 04, and counted
- [ ] Used both the action sheet and the ⋮ menu in Example 05
- [ ] Cancelled a sync in Example 06
- [ ] Got a reminder, opened the inbox and used the Banner's Undo in Example 07
- [ ] Exercise submitted

**Next:** [Module 12: Networking and REST APIs](../T12-Networking-and-REST-APIs/). Every app so far kept its data in memory. Next, the data lives on a server: fetching it, sending it, and handling the waits and failures, which is where this module's spinners, banners and SnackBars earn their keep.

## References

- [Flet: `AlertDialog`](https://docs.flet.dev/controls/alertdialog/)
- [Flet: `CupertinoAlertDialog`](https://docs.flet.dev/controls/cupertinoalertdialog/) and [`CupertinoActionSheet`](https://docs.flet.dev/controls/cupertinoactionsheet/) (the iOS look)
- [Flet: `SnackBar`](https://docs.flet.dev/controls/snackbar/)
- [Flet: `Banner`](https://docs.flet.dev/controls/banner/)
- [Flet: `Badge`](https://docs.flet.dev/types/badge/)
- [Flet: `Tooltip`](https://docs.flet.dev/types/tooltip/)
- [Flet: `BottomSheet`](https://docs.flet.dev/controls/bottomsheet/)
- [Flet: `PopupMenuButton`](https://docs.flet.dev/controls/popupmenubutton/)
- [Flet: `DatePicker`](https://docs.flet.dev/controls/datepicker/)
- [Flet: `TimePicker`](https://docs.flet.dev/controls/timepicker/)
- [Flet: `ProgressRing`](https://docs.flet.dev/controls/progressring/) and [`ProgressBar`](https://docs.flet.dev/controls/progressbar/)
- [Flet: `Page` (`show_dialog`, `pop_dialog`)](https://docs.flet.dev/controls/page/)
- [Flet source: the `use_dialog` hook](https://github.com/flet-dev/flet/blob/main/sdk/python/packages/flet/src/flet/components/hooks/use_dialog.py)
- [Flet: Async apps](https://docs.flet.dev/cookbook/async-apps/)
- [Flet: `HapticFeedback`](https://docs.flet.dev/services/hapticfeedback/) and [`SemanticsService`](https://docs.flet.dev/services/semanticsservice/)
- [Material Design 3: Dialogs](https://m3.material.io/components/dialogs/overview)
- [Material Design 3: Snackbar](https://m3.material.io/components/snackbar/overview)
- [Material Design 2: Banners](https://m2.material.io/components/banners)
- [Material Design 3: Badges](https://m3.material.io/components/badges/overview)
- [Material Design 3: Bottom sheets](https://m3.material.io/components/bottom-sheets/overview)
- [Material Design 3: Menus](https://m3.material.io/components/menus/overview)
- [Material Design 3: Date pickers](https://m3.material.io/components/date-pickers/overview) and [Time pickers](https://m3.material.io/components/time-pickers/overview)
- [Material Design 3: Progress indicators](https://m3.material.io/components/progress-indicators/overview)
- [Python: `asyncio` Futures](https://docs.python.org/3/library/asyncio-future.html)
- [Python: `asyncio` tasks and cancellation](https://docs.python.org/3/library/asyncio-task.html)
- [Python: `datetime` (aware datetimes, `astimezone`)](https://docs.python.org/3/library/datetime.html)
