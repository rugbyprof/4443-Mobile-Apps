<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T04-Events-and-Callbacks
name: T04-Events-and-Callbacks
title: Events and Callbacks
description: Respond to clicks, input, gestures, keys and app events; pass data to
  handlers; keep handlers fast; build a counter and a dice roller.
category: Assignments
date_due:
  month: 2
  day: 8
  year: 2027
  hour: 2300
```

</details>

# Module 04: Events and Callbacks

<center><img src="./images/progress-04.svg" width="600"></center>

**Practical application:** Counter and dice roller

> **Time:** 2–3 hours
> **You need:** Modules 01–03. You've already written simple `on_click` and `on_change` handlers; this module explains what's really going on and covers every kind of event you'll need.

---

## Learning objectives

By the end of this module you can:

1. Explain **event-driven programming**: why `main()` finishes and the app keeps running.
2. Write handlers in the right shape and attach, swap and remove them.
3. Use the **event object**: `e.control`, `e.data` and gesture/keyboard details.
4. Give a handler extra information **without** falling into the loop-and-lambda trap.
5. Choose the right event: `on_change` vs `on_submit` vs `on_blur`, `on_change` vs `on_change_end`.
6. Handle **gestures** (double tap, long press, drag, hover) and **keyboard** shortcuts.
7. React to **page and app events**: resize, dark mode, the app going into the background.
8. Keep handlers **fast**, and use `async` when something takes time.
9. Structure an app as **events → actions → one `render()`**.

---

## 1. Background

### 1.1 Event-driven programming

The programs you wrote in your first course ran top to bottom and stopped. A Flet app is different:

```text
main(page) runs once: builds the screen, attaches handlers, then RETURNS.
              │
              ▼
     ┌──── the app waits ◀───────────────────────────┐
     │                                               │
     ▼                                               │
 user taps a button  →  Flet calls your handler(e)  →  handler changes controls,
                                                       page.update() sends changes
```

Nothing of yours runs unless an **event** happens. Every feature of an app is "when *this* happens, do *that*". That pairing is a **handler** (also called a **callback**, because Flet "calls you back").

```mermaid
sequenceDiagram
    participant U as User
    participant C as Flet client (phone/browser)
    participant P as Your Python code
    U->>C: taps "Roll"
    C->>P: event: click on that button
    P->>P: roll_clicked(e) changes controls
    P->>C: page.update() sends the changes
    C->>U: screen shows the new dice
```

### 1.2 Anatomy of a handler

```python
def roll_clicked(e: ft.Event):        # 1. one parameter: the event
    total.value = str(random.randint(1, 6))
    page.update()                      # 2. send the changes (course convention)

roll_button.on_click = roll_clicked    # 3. attach it: NO brackets
```

- `on_click=roll_clicked` hands Flet **the function**. `on_click=roll_clicked()` would **call** it immediately, while the screen is being built, and attach its return value (`None`).
- Handlers are just properties. Assign a different function to swap behaviour; assign `None` to switch it off (Example 01).
- Flet also accepts a handler with **no** parameters, and lambdas for one-liners.
- Flet 1.x sends changes automatically when a handler returns. This course still calls `page.update()` at the end of handlers (Module 01 explains why).

### 1.3 The event object

| Attribute   | What it is                                                             |
| ----------- | ---------------------------------------------------------------------- |
| `e.control` | The control that fired the event. Lets one handler serve many controls |
| `e.name`    | The event's name: `"click"`, `"change"`, `"long_press"`, …             |
| `e.data`    | Extra information. **Its type depends on the event** (table below)     |

Specialised events add more: gestures carry **positions** (`e.local_position`, `e.local_delta`), keyboard events carry `e.key`, `e.shift`, `e.ctrl`, …, page resizes carry `e.width`, `e.height`.

What `e.data` holds, measured with Example 03 (Flet 1.1):

| Event                               | `e.data`                         | Type       |
| ----------------------------------- | -------------------------------- | ---------- |
| Button `on_click`                   | `None`                           | `NoneType` |
| TextField `on_change`, `on_submit`  | the text                         | `str`      |
| TextField `on_focus`, `on_blur`     | `None`                           | `NoneType` |
| Slider `on_change`, `on_change_end` | the value                        | `float`    |
| Checkbox `on_change`                | the value                        | `bool`     |
| Container `on_hover`                | `True` entering, `False` leaving | `bool`     |

> Rather than relying on `e.data`, it's usually clearer to read the control itself (`slider.value`, `field.value`), as you did in Module 02.

### 1.4 Kinds of events

| Family         | Where                             | Examples                                                                      | Example file           |
| -------------- | --------------------------------- | ----------------------------------------------------------------------------- | ---------------------- |
| **Action**     | Buttons, Containers               | `on_click`, `on_long_press`                                                   | 01, 02                 |
| **Input**      | TextField, Slider, Dropdown, …    | `on_change`, `on_submit`, `on_focus`, `on_blur`, `on_change_end`, `on_select` | 03                     |
| **Gesture**    | `GestureDetector` around anything | `on_tap`, `on_double_tap`, `on_long_press_start`, `on_pan_update`, `on_hover` | 04                     |
| **Keyboard**   | `page.on_keyboard_event`          | any key, with Shift/Ctrl/Alt/Meta                                             | 05                     |
| **Page / app** | `page.on_*`                       | `on_resize`, `on_platform_brightness_change`, `on_app_lifecycle_state_change` | 06                     |
| **Animation**  | animated controls                 | `on_animation_end`                                                            | 09                     |
| **Device**     | services such as `ShakeDetector`  | `on_shake`                                                                    | 09 (more in Module 16) |

---

## 2. The examples

Run each from this module's folder with the venv active, e.g. `flet run examples/01_event_basics.py`. Several print to the terminal as well, so keep it visible.

| #   | File                                                                       | Topic                                                                             |
| --- | -------------------------------------------------------------------------- | --------------------------------------------------------------------------------- |
| 01  | [`examples/01_event_basics.py`](examples/01_event_basics.py)               | Handler shapes, the event object, one handler for many buttons, swapping handlers |
| 02  | [`examples/02_passing_data.py`](examples/02_passing_data.py)               | The lambda-in-a-loop bug and four fixes                                           |
| 03  | [`examples/03_input_events.py`](examples/03_input_events.py)               | change / submit / focus / blur / change_end, with live counts and `e.data` types  |
| 04  | [`examples/04_gestures.py`](examples/04_gestures.py)                       | Tap, double tap, long press, right-click, drag, hover, hold-to-delete             |
| 05  | [`examples/05_keyboard.py`](examples/05_keyboard.py)                       | Keyboard shortcuts and a moving square; shortcuts vs typing                       |
| 06  | [`examples/06_page_and_app_events.py`](examples/06_page_and_app_events.py) | Resize/rotation, system dark mode, app lifecycle                                  |
| 07  | [`examples/07_slow_handlers.py`](examples/07_slow_handlers.py)             | Why `time.sleep` freezes the app; `async` handlers; disable while busy            |
| 08  | [`examples/08_counter.py`](examples/08_counter.py)                         | **Counter**: taps, long presses, double tap, steps, limits, keys                  |
| 09  | [`examples/09_dice_roller.py`](examples/09_dice_roller.py)                 | **Dice roller**: hold dice, keyboard, shake to roll, animation events             |

---

### Example 01: Event basics

Click every button and read the **event log**.

1. **Three handler shapes:** `def h(e)`, `def h()` and `lambda e: ...` all work. Use `def` for anything longer than one expression.
2. **One handler, many buttons:** `fruit_clicked` serves three buttons and reads `e.control.content` to know which was clicked. Ten buttons, one function.
3. **Swap the handler at run time:** the segmented button assigns `polite`, `grumpy` or `None` to `target.on_click`. Handlers really are just properties.

Notice the first log line: *"main() finished"*. Everything after that is triggered by events.

---

### Example 02: Giving a handler extra information

Flet calls a handler with exactly one argument, the event. When you build buttons in a loop, you need each one to know *which* button it is. The obvious code is wrong:

```python
for n in [1, 2, 3, 4, 5]:
    buttons.append(ft.Button(str(n), on_click=lambda e: show(n)))   # BUG
```

Every button shows **5**. The lambda doesn't store `n`; it looks `n` up **when it runs**, and by then the loop has finished and `n` is 5. This is Python's **late binding**, and it catches professional programmers too.

The four fixes in the example, from simplest:

| Fix                     | Code                                                       | When to use                                    |
| ----------------------- | ---------------------------------------------------------- | ---------------------------------------------- |
| **`data`**              | `ft.Button(..., data=n, on_click=show)` → `e.control.data` | Most of the time. Simple and readable          |
| **Default argument**    | `lambda e, n=n: show(n)`                                   | Quick one-liners. Defaults are evaluated *now* |
| **`functools.partial`** | `partial(show, n)` with `def show(n, e)`                   | When the handler needs several extra arguments |
| **Handler factory**     | `make_handler(n)` returns a new function                   | When each handler needs its own setup          |

---

### Example 03: Input events

Type in the field, press Enter, drag the slider, then read the table.

| Event                   | Fires                                                      | Use it for                              |
| ----------------------- | ---------------------------------------------------------- | --------------------------------------- |
| `on_change` (TextField) | every keystroke                                            | live previews, search-as-you-type       |
| `on_submit`             | Enter / the keyboard's ✓                                   | "go": send a message, add an item       |
| `on_focus`              | the field is tapped                                        | show help text                          |
| `on_blur`               | focus leaves the field                                     | check the value (validation, Module 06) |
| `on_change` (Slider)    | **many times** while dragging (20 for one drag in testing) | updating a preview                      |
| `on_change_end`         | **once**, when the finger lifts                            | slow work: saving, network requests     |

**Rule of thumb:** cheap work can run on every change; expensive work belongs on the "end" or "submit" event.

---

### Example 04: Gestures

Buttons have `on_click` and `on_long_press`. For anything else, wrap the control in a **`GestureDetector`**:

```python
ft.GestureDetector(
    content=pad_box,
    on_tap=..., on_double_tap=..., on_long_press_start=..., on_secondary_tap=...,
)
```

- **Double tap delays single taps.** When `on_double_tap` is set, Flet waits briefly after a tap to see whether a second one follows. Only use double tap where that small delay is fine.
- **Drag:** `on_pan_update` fires repeatedly while dragging; `e.local_delta` is how far the pointer moved since the last event. The ball adds it to its `left`/`top` (it's a positioned child of a `Stack`, Module 03) and clamps it inside the area.
- **Hover** needs a mouse, so it never fires on a phone. Don't hide anything important behind hover.
- **Hold to confirm:** a destructive action on `on_long_press` can't be triggered by an accidental tap.
- `on_size_change` (on the Stack) is how the code learns the area's real width.

---

### Example 05: Keyboard

```python
def on_key(e: ft.KeyboardEvent):
    if e.key == "Arrow Up": ...
    elif e.key == "R": ...

page.on_keyboard_event = on_key
```

- Key names: letters are reported in capitals (`"A"` even without Shift), arrows as `"Arrow Up"`, space as `" "`, plus `"Enter"`, `"Escape"`, digits `"1"`…
- Modifiers: `e.shift`, `e.ctrl`, `e.alt`, `e.meta` (⌘ on a Mac).
- Keyboard events come from **physical** keyboards: desktop, web, and tablets or phones with a keyboard attached. The on-screen phone keyboard types into text fields and doesn't trigger shortcuts.
- ⚠️ **Shortcuts fire while the user types in a TextField too.** Type "r" in the field with the guard switched off and the game resets. The fix tracks focus with `on_focus`/`on_blur` and ignores shortcuts while typing.

---

### Example 06: Page and app events

| Event                                | When                                       | Typical use                                     |
| ------------------------------------ | ------------------------------------------ | ----------------------------------------------- |
| `page.on_resize`                     | window resized, phone rotated              | switch layouts (Module 08)                      |
| `page.on_platform_brightness_change` | the device switched light/dark             | follow it (or use `ThemeMode.SYSTEM`, as here)  |
| `page.on_app_lifecycle_state_change` | the app was hidden, paused, shown, resumed | pause games and timers, save work, refresh data |
| `page.on_disconnect`                 | a web user's connection closed             | clean up per-user resources                     |

Phone users leave apps constantly: a call comes in, they switch apps, the screen locks. The lifecycle event tells you, via `e.state` (`INACTIVE`, `HIDE`, `PAUSE`, `SHOW`, `RESUME`, …). **Run this one on a phone** and switch apps to watch the log.

---

### Example 07: Slow handlers

Press the **time.sleep** button, then immediately press **Tap me**. Nothing changes for three seconds: not the status, not the progress bar, not the tap count. Then everything jumps to the end. While a normal handler runs, Flet can't send anything to the screen, and other events wait in a queue.

Now press the **async** button and tap again. The progress bar moves and taps count straight away.

```python
async def work(e):
    work_button.disabled = True        # no double starts
    page.update()
    for step in range(10):
        await asyncio.sleep(0.3)       # waits WITHOUT blocking
        progress.value = (step + 1) / 10
        page.update()
    work_button.disabled = False
    page.update()
```

- **Never `time.sleep()` in a handler.** Use `async def` and `await asyncio.sleep()`.
- **Disable a button while its work runs**, so impatient users can't start it twice.
- `asyncio.sleep` stands in for real slow work (downloads, databases). Module 13 covers async properly.

---

### Example 08: Counter (practical application, part 1)

```bash
flet run examples/08_counter.py
```

Five ways to change one number: tap, hold (×10), double-tap to reset, step buttons, keyboard. The structure keeps it manageable:

```mermaid
flowchart LR
    T[tap + / −] --> CB["change_by()"]
    H[hold + / −] --> CB
    K[keys ↑ ↓ + −] --> CB
    D[double tap] --> R["reset()"]
    K2[key R] --> R
    S[step buttons / keys 1-3] --> SS["set_step()"]
    CB --> RN["render()"]
    R --> RN
    SS --> RN
```

- **Handlers** only translate an event into an **action** (`change_by`, `reset`, `set_step`).
- **Actions** change the **data** (`count`, `step`), then call `render()`.
- **`render()`** is the only function that touches the controls: number, colour, disabled buttons, status line.

Add a sixth way to change the count and you write one line, not another copy of the update logic. This is also the idea behind Module 05's declarative style, where Flet calls `render()` for you.

---

### Example 09: Dice roller (practical application, part 2)

```bash
flet run examples/09_dice_roller.py
flet run --android examples/09_dice_roller.py   # then shake the phone
```

- **Hold dice:** each die is a Container with `data=index` and `on_click`; tapping toggles `held[index]` (Example 02's `data` pattern).
- **Three ways to roll:** button, Space/Enter, and shaking the phone. All call the same `roll()`.
- **A roll spans two events.** `roll()` hides the faces and starts a spin (`rotate.angle += 2π`, animated by the client). Each die's **`on_animation_end`** fires when its spin finishes and reveals its new value. The Roll button stays disabled until every die has landed.
- **`ft.ShakeDetector`** supports Android, iOS and the web, and raises an error in desktop apps, so the example creates it only when `page.platform.is_mobile()`. Creating it inside `main()` registers it with the page.
- The die faces are a 3×3 grid of pips: Module 03 layout (`Row`/`Column` with `SPACE_BETWEEN`, `spacing=0`).

**Try:**

1. Add a **"Roll all"** key (`A`) that releases every die and rolls.
2. Show the **highest** total so far under the history.
3. Make the counter (Example 08) **vibrate** on a phone when it hits a limit. Look up `ft.HapticFeedback`; its methods are `async`, so the handler must be too.

---

## 3. Common mistakes

| Symptom                                                                      | Cause                                                                                              | Fix                                                                     |
| ---------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| Handler runs once at start-up, then never                                    | `on_click=handler()` (brackets)                                                                    | `on_click=handler`                                                      |
| All buttons made in a loop do the same thing                                 | Lambda in a loop (late binding)                                                                    | `data=` + `e.control.data`, or `lambda e, n=n:`                         |
| `TypeError: … takes 0 positional arguments but 1 was given` (or the reverse) | A helper called with the wrong arguments; often a `partial` whose function lacks the `e` parameter | Handler functions take `(e)`; with `partial(f, x)`, write `def f(x, e)` |
| App freezes, then jumps to the end                                           | `time.sleep()` (or other slow work) in a normal handler                                            | `async def` + `await asyncio.sleep()` (Module 13 for real work)         |
| A job starts twice                                                           | User tapped again while it ran                                                                     | Disable the button until it finishes                                    |
| Shortcut keys fire while typing                                              | `page.on_keyboard_event` sees all keys                                                             | Ignore shortcuts while a TextField has focus                            |
| Single taps feel slow                                                        | `on_double_tap` is set on the same control                                                         | Drop double tap, or accept the delay                                    |
| Hover feature does nothing on the phone                                      | Phones have no hover                                                                               | Use tap or long press instead                                           |
| Slider handler makes the app laggy                                           | Slow work in `on_change` (fires dozens of times)                                                   | Move it to `on_change_end`                                              |
| Dropdown handler never runs                                                  | `on_change` on a Dropdown                                                                          | `on_select` (Module 02)                                                 |
| Error about `ShakeDetector` in a desktop app                                 | Not supported on desktop                                                                           | Create it only when `page.platform.is_mobile()`                         |
| Controls changed but screen doesn't update                                   | Changes made outside a handler without `update()`                                                  | Call `page.update()` (Module 01)                                        |

---

## 4. Exercise: Light Grid

**Goal:** build a puzzle game driven entirely by events: taps, long presses, keys and buttons.

**The rules:** some tiles are lit. Tapping a tile flips it **and** its neighbours above, below, left and right. Switch every light off in as few moves as you can.

```text
before tapping the centre      after
  .  .  .                        .  ●  .
  .  .  .           →            ●  ●  ●
  .  .  .                        .  ●  .
```

Start from [`exercise/light_grid.py`](exercise/light_grid.py). It already has the data, the board layout and a self-test, and **runs as it is**: a dark board that ignores you.

### Part A: The rules, without Flet

Write `press()`, `is_solved()` and `affected()`. They're **pure functions**: data in, data out, no Flet. Check them:

```bash
python exercise/light_grid.py --test
```

All 10 checks must say **PASS** before you start Part B. `press()` must **return a new grid** and leave the old one alone, because undo keeps a list of old grids.

### Part B: The events

```bash
flet run exercise/light_grid.py
```

| TODO   | What                                                                                      | Event skills                                             |
| ------ | ----------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| B1     | Finish `render()`: borders for cursor and peek, moves, message, best score, Undo disabled | events → actions → `render()` (Example 08)               |
| B2     | `do_press()`: history, press, count, best                                                 |                                                          |
| B3, B4 | `undo()`, `new_game()`                                                                    | button handlers                                          |
| B5     | `tile_tapped()`: which tile was tapped?                                                   | `e.control.data` (Example 02)                            |
| B6     | `peek()` / `unpeek()`: while a tile is **held**, outline the tiles it would flip          | `on_long_press_start` / `on_long_press_end` (Example 04) |
| B7     | `change_size()`: 3×3 / 4×4 / 5×5                                                          | SegmentedButton `on_change`                              |
| B8     | `on_key()`: arrows move a cursor, Space/Enter presses, U undo, N new game                 | keyboard (Example 05)                                    |
| B9     | Connect the buttons, picker and keyboard to their handlers                                | attaching handlers                                       |

Read `build_board()` (provided) before you start: it shows how each tile's `GestureDetector` gets `data=(row, col)` and its three handlers.

### What to submit

1. `light_grid.py`
2. The output of `python exercise/light_grid.py --test` (10/10)
3. Two screenshots: a long-press peek in progress, and a solved board showing "Solved in N moves!"
4. Short answers:
   - **a.** `build_board()` passes `(row, col)` with `data=`. Why would `on_tap=lambda e: do_press(r, c)` inside those loops be a bug? Name another correct way to do it.
   - **b.** Why must `press()` return a **new** grid instead of changing the one it's given? What breaks if it doesn't?
   - **c.** Your keyboard handler and your tap handler both end up calling `do_press()`. Why is that better than each one updating the tiles itself?

### Grading checklist

- [ ] `--test` passes 10/10
- [ ] Tapping a tile flips the right tiles; moves count up
- [ ] Undo goes back one move at a time and is disabled when there's nothing to undo
- [ ] Holding a tile outlines exactly the tiles it would flip, without making a move
- [ ] Arrow keys move a visible cursor that stays on the board; Space/Enter press; U and N work
- [ ] Size picker rebuilds the board and starts a new game
- [ ] Solving shows "Solved in N moves!", stops further presses, and records the best score per size
- [ ] Every handler ends by calling `render()`; no handler changes tile colours directly
- [ ] Written answers

**Stretch (optional):**
- **Hint button:** light up one tile that's part of a solution. (Hint: pressing a tile twice cancels out, and order doesn't matter, so a solution is a *set* of tiles. For 3×3 you can try all 512 sets.)
- **Shake to scramble** on a phone (`ft.ShakeDetector`, as in Example 09).
- **Pause on hide:** add a move timer that stops when the app is hidden and continues on resume (Example 06's lifecycle event).

---

## 5. Review questions

1. What does "event-driven" mean? What is your code doing between events?
2. What's wrong with `button.on_click = save()`?
3. Buttons are created in a loop with `on_click=lambda e: pick(i)`. What happens, and why? Give two fixes.
4. Which TextField event would you use to add a chat message? To check an email address after the user moves to the next field?
5. A slider controls a value that's saved to a server. Which event should trigger the save, and why?
6. Why does `time.sleep(3)` in a handler freeze the app? What should you write instead?
7. What does `e.local_delta` tell you during a drag?
8. Name a lifecycle state, and what your app should do when it happens.
9. In the counter, why does every action end with `render()`?

---

## 6. Key terms

| Term                   | Meaning                                                                        |
| ---------------------- | ------------------------------------------------------------------------------ |
| **Event**              | Something that happens: a tap, a key press, a value change, a resize           |
| **Handler / callback** | A function you give Flet to call when an event happens                         |
| **Event-driven**       | A program that runs code only in response to events                            |
| **Event object**       | The `e` passed to a handler: `e.control`, `e.data`, and event-specific details |
| **Late binding**       | Python looks up a lambda's variables when it *runs*, not when it's *created*   |
| **Closure**            | A function that remembers variables from where it was made (a handler factory) |
| **Gesture**            | A touch or mouse pattern: tap, double tap, long press, drag                    |
| **Lifecycle**          | The app's states as the user leaves and returns: hide, pause, show, resume     |
| **Async handler**      | `async def` handler that can `await` without freezing the app                  |
| **render()**           | A course pattern: one function that makes the screen match the data            |

---

## 7. Completion checklist

- [ ] Ran Examples 01–09 and read the logs/readouts
- [ ] Saw the late-binding bug (Example 02) and the freeze (Example 07) for yourself
- [ ] Ran Example 06 and Example 09 on a phone (switch apps; shake)
- [ ] Did at least one **Try** in Example 09
- [ ] Exercise submitted

**Next:** [Module 05: Application state](../T05-Application-State/). Keeping data and screen in sync gets harder as apps grow; Module 05 introduces Flet's declarative components, where `render()` becomes Flet's job.

## References

- [Flet controls reference](https://flet.dev/docs/controls/) (event properties are listed on each control's page)
- [Python FAQ: why do lambdas defined in a loop all return the same result?](https://docs.python.org/3/faq/programming.html#why-do-lambdas-defined-in-a-loop-with-different-values-all-return-the-same-result)
- [Python `asyncio`](https://docs.python.org/3/library/asyncio.html)
