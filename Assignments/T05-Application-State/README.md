<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T05-Application-State
name: T05-Application-State
title: Application State
description: Decorators, declarative components and use_state; where state should
  live (local, lifted, context); derived state; observable model classes; build a
  shopping cart.
category: Assignments
date_due:
  month: 2
  day: 15
  year: 2027
  hour: 2359
```

</details>

# Module 05: Application State

<center><img src="./images/progress-05.svg" width="600"></center>

**Practical application:** Shopping cart

> **Time:** 3–4 hours
> **You need:** Modules 01–04, especially Module 04's counter (Example 08), which ended with "events → actions → one `render()`". This module hands that `render()` job to Flet.

From this module on, the course uses Flet's **declarative style**: `@ft.component` functions and `ft.use_state`. Modules 01–04 used the imperative style. Both are real Flet; you'll meet the imperative style in other people's code and in Flet's docs, so it was worth learning first.

---

## Learning objectives

By the end of this module you can:

1. Explain what **state** is, and why "the screen is a function of the state" prevents a whole family of bugs.
2. Read and write a Python **decorator**, and say what `@ft.component` does.
3. Write **components** with **props**, and give them state with `ft.use_state`.
4. Follow the four rules that bite: **replace, don't mutate**; **updater functions**; **keys**; **hooks in the same order**.
5. Decide **where state lives**: local, lifted to a parent, or shared through **context**.
6. Calculate **derived** values instead of storing them.
7. Put data and rules in a **model class** with `@ft.observable`, separate from the components that show it.
8. Build a multi-screen shopping cart from these pieces.

---

## 1. Background

### 1.1 What is state?

**State** is any data that can change while the app runs and that affects what's on screen: the items in a cart, which tab is open, what's typed in a box, whether a panel is expanded.

In Modules 01–04 you kept the data in variables **and** kept the screen in sync by hand:

```text
IMPERATIVE (Modules 01–04)                  DECLARATIVE (from now on)

data  ──you update──▶ data                   state ──setter──▶ new state
  │                                                               │
  └─you ALSO update──▶ badge.label = ...                   Flet re-runs your
                       total.value = ...                   component function
                       button.disabled = ...                      │
                       page.update()                              ▼
                                                           screen = f(state)
   forget one line → screen is wrong          Flet works out what changed
```

[Example 02](#example-02-the-sync-problem) shows the classic bug: one handler forgets one control, and the badge disagrees with the total. Module 04 fixed this with a `render()` function that rebuilds everything from the data. Components make that idea the framework's job:

> **You write a function that describes the screen for the current state. When the state changes, Flet calls it again and updates only what's different.**

### 1.2 Decorators in five minutes

`@ft.component` is a Python **decorator**. A decorator is a function that takes a function and returns a function (usually a new one that wraps the original):

```python
def shout(fn):
    def wrapper(name):
        return fn(name).upper() + "!"
    return wrapper

@shout                 # means exactly: welcome = shout(welcome)
def welcome(name):
    return f"Welcome, {name}"

welcome("Ada")         # 'WELCOME, ADA!'
```

`@ft.component` **marks** your function as a component and **wraps** it, so calling `Counter("Apples")` doesn't run your code straight away. Flet records the call, runs your function when it's time to draw, keeps its state between runs, and runs it again when that state changes. [Example 01](#example-01-decorators) builds up to this step by step in plain Python.

### 1.3 Components, props and `use_state`

```python
@ft.component                                   # 1. a component
def Counter(label: str):                        # 2. its parameters are PROPS (input from the parent)
    count, set_count = ft.use_state(0)          # 3. STATE: current value + setter

    return ft.Row([                             # 4. RETURN the controls for this state
        ft.Text(f"{label}: {count}"),
        ft.IconButton(ft.Icons.ADD, on_click=lambda: set_count(count + 1)),
    ])

def main(page: ft.Page):
    page.render(lambda: ft.Column([Counter("Apples"), Counter("Pears")]))
```

- **Props** come in from the parent. A component never changes its props.
- **State** belongs to *this* copy of the component. The two counters above count separately.
- Calling the **setter** stores the new value and schedules a re-run. There's no `page.update()`.
- Names of components use `CapitalisedWords`, like classes, so you can tell them apart from plain helper functions.

What happens on a tap:

```mermaid
sequenceDiagram
    participant U as User
    participant F as Flet
    participant C as Counter()
    F->>C: first run: use_state(0) gives 0
    C-->>F: Row [Text "Apples: 0", +]
    U->>F: taps +
    F->>C: handler calls set_count(1)
    Note over F: 1 != 0, so schedule a re-run
    F->>C: run again: use_state(0) now gives 1
    C-->>F: Row [Text "Apples: 1", +]
    Note over F: compare old and new, send only the Text change
```

`use_state(0)` only uses the `0` the **first** time. After that it returns whatever was last set.

### 1.4 Where should state live?

| Kind              | Where it lives                                                                                                       | Use it when                                             | Example                                               |
| ----------------- | -------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------- | ----------------------------------------------------- |
| **Local**         | `use_state` in the component that uses it                                                                            | Only this component cares                               | a row's "show details" toggle; text being typed       |
| **Lifted**        | `use_state` in the closest **common parent**; values go down as props, functions to change them go down as props too | Two or more siblings need the same data                 | quantities shown by product rows *and* the cart badge |
| **Context**       | provided by an ancestor, read with `use_context` anywhere below                                                      | Many components at different depths need it             | the cart, the signed-in user, settings                |
| **Module global** | a variable at the top of the file                                                                                    | **Constants only** (prices, colours, product catalogue) | `TAX_RATE = 0.0825`                                   |

Start local. Lift when a second component needs it. Reach for context when you're passing the same prop through layers that don't use it (**prop drilling**).

Why not module globals for changing data? Changing a global doesn't trigger a re-run, so the screen doesn't update. Also, in a web app every visitor's session runs `main()` and gets its **own** components and state, but a module-level variable is shared by **everyone** connected to that server. One student's cart would show up on another student's phone.

### 1.5 Derived state: calculate, don't store

If a value can be **calculated** from other state, calculate it on every run instead of storing it:

```python
quantities, set_quantities = ft.use_state({})
count = sum(quantities.values())                                    # derived
total = sum(PRICE[pid] * qty for pid, qty in quantities.items())    # derived
```

A stored `count` is a second copy of the truth, and copies drift apart; that's exactly Example 02's badge bug. A calculated one can't be wrong. In a model class, derived values become `@property` methods (`cart.total`).

### 1.6 Two ways to hold data

**Immutable values in `use_state`.** Good for simple values and small collections. You **replace** the value: `set_items(items + [x])`, `set_qty({**qty, pid: 3})`. The setter compares old and new with `!=`, so changing a list in place and passing back the *same* list does nothing ([Example 05](#example-05-rules-that-bite), rule 1).

**An observable model.** Good when the data comes with rules. `@ft.observable` on a dataclass makes the object report its own changes, so its methods can change it **in place**, and every component holding it re-runs:

```python
@ft.observable
@dataclass
class Cart:
    lines: dict[str, int] = field(default_factory=dict)

    @property
    def count(self):             # derived
        return sum(self.lines.values())

    def add(self, pid):          # the rule lives HERE, not in a button handler
        if self.lines.get(pid, 0) < MAX_PER_ITEM:
            self.lines[pid] = self.lines.get(pid, 0) + 1

cart, _ = ft.use_state(Cart)     # Flet calls Cart() once and keeps the object
```

The model is plain Python: no controls, testable without a screen (`python examples/07_observable_model.py --demo`). This **model/view separation** is a theme you'll see again in Module 15 (architecture).

### 1.7 The hooks

Functions whose names start with `use_` are **hooks**. They only work inside a component, and they must be called at the **top** of it, **every run, in the same order**: Flet tells them apart by order, not by name.

| Hook                          | What it does                                                    | Where             |
| ----------------------------- | --------------------------------------------------------------- | ----------------- |
| `ft.use_state(initial)`       | A value that survives re-runs, and a setter that triggers one   | this module       |
| `ft.use_context(SomeContext)` | Read a value provided by an ancestor                            | this module       |
| `ft.use_effect(fn, deps)`     | Run code *after* drawing: start a timer, load data, clean up    | Module 13 (async) |
| `ft.use_memo(fn, deps)`       | Remember an expensive calculation until its inputs change       | when you need it  |
| `ft.use_ref(initial)`         | A box whose contents survive re-runs **without** triggering one | when you need it  |

---

## 2. The examples

Run each from this module's folder with the venv active, e.g. `flet run examples/03_components.py`. Example 01 is plain Python: `python examples/01_decorators.py`.

| #   | File                                                                       | Topic                                                                   |
| --- | -------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| 01  | [`examples/01_decorators.py`](examples/01_decorators.py)                   | Python decorators from scratch, ending with what `@ft.component` does   |
| 02  | [`examples/02_the_sync_problem.py`](examples/02_the_sync_problem.py)       | An imperative mini-shop with a deliberate out-of-sync bug               |
| 03  | [`examples/03_components.py`](examples/03_components.py)                   | First components: props, `use_state`, two independent counters          |
| 04  | [`examples/04_club_app_components.py`](examples/04_club_app_components.py) | Module 01's CS Club app rebuilt declaratively; `page.render_views()`    |
| 05  | [`examples/05_state_rules.py`](examples/05_state_rules.py)                 | Four rules that bite, each one breakable on screen                      |
| 06  | [`examples/06_lifting_state.py`](examples/06_lifting_state.py)             | Lifting state up; callbacks as props; derived totals; local vs shared   |
| 07  | [`examples/07_observable_model.py`](examples/07_observable_model.py)       | A `Cart` model class with `@ft.observable`; testing it without a screen |
| 08  | [`examples/08_context.py`](examples/08_context.py)                         | Context: share the cart and the currency without prop drilling          |
| 09  | [`examples/09_shopping_cart.py`](examples/09_shopping_cart.py)             | **Shopping cart**: everything together, two screens and a receipt       |

---

### Example 01: Decorators

Plain Python, no window. Read the output next to the code, section by section:

1. Functions are objects: you can store them in variables and pass them around.
2. A decorator takes a function and returns a new one (`shout`).
3. `@shout` above a `def` is a shortcut for `welcome = shout(welcome)`.
4. A reusable decorator with `*args, **kwargs` and `functools.wraps` (`log_calls` times any function).
5. A decorator that **registers** a function instead of wrapping it (`@command`).
6. `@ft.component` does both: marks and wraps.

---

### Example 02: The sync problem

The imperative style, on purpose. One dictionary, `cart`, and **five** controls that depend on it. Each handler calls four `update_...()` helpers, and `remove_one()` "forgets" `update_badge()`.

Add two apples, remove one: the list and total say 1, the badge says 2. In a real app the forgotten line would be buried among dozens of others. Keep this file in mind: every later example makes this bug impossible.

---

### Example 03: Components

Module 01's Example 06 rebuilt with components:

- `StatusText(status)`: a component with a **prop** and no state.
- `Counter(label)`: a component with its **own state**. Two copies, two separate counts.
- `App()`: the root. Its state is a status string and a **list of strings** (data, not controls). The log is *described* from the list on every run: `ft.Column(controls=[ft.Text(line) for line in log])`. No `append` on controls, no `clear`.

Notice `add_line()` builds a new list: `set_log(log + [...])`. Example 05 shows why.

---

### Example 04: The CS Club app, declaratively

Put this file next to Module 01's `07_basic_application.py`. The imperative version keeps references (`interested_text`, `about_box`) and changes their properties. This one has two pieces of state (`interested`, `show_about`) and *describes* the screen from them: `visible=show_about`, `f"{interested} {word} interested"`.

The root component returns an `ft.View` (a whole screen with app bar, floating button and bottom bar) and is started with `page.render_views(App)` instead of `page.render(App)`.

---

### Example 05: Rules that bite

Four panels. In each, press the "wrong" button first.

1. **Replace, don't mutate.** `names.append(...)` then `set_names(names)` does nothing: it's the same list, so the setter sees no change. Press `names + [...]` and the "lost" names appear too, because they *were* in the list. The screen was just never told.
2. **Updater functions.** `count` is the value from when this run started, so `set_count(count + 1)` twice gives +1. `set_count(lambda c: c + 1)` gets the latest value each time: +2. Use the function form whenever the new value depends on the old one and you might set it more than once.
3. **Position vs `key=`.** Star *Banana*, press *Remove first*. Without keys, the star jumps to *Cherry*: Flet matched cards by position, so the card in position 2 kept its star but now shows Cherry. Turn on keys and try again: the star stays with Banana. Give components in a list that can change a `key=` that identifies the item, not its position.
4. **Hooks in the same order.** Rename to Grace, then switch the badge on. *name* goes back to Ada, and *badge* says Grace: the badge's `use_state` (inside an `if`) took name's slot. There's no error message, just wrong data. Never put a hook inside an `if`, a loop or a handler.

---

### Example 06: Lifting state up

Four product rows and a cart bar. The quantities live in `App`, because the rows **and** the bar need them.

```mermaid
flowchart TD
    App["App<br/>state: quantities"] -->|"count, total (derived)"| Bar[CartBar]
    App -->|"product, qty, on_add, on_remove"| Row1[ProductRow apple]
    App -->|"..."| Row2[ProductRow bread]
    Row1 -.->|"on_add('apple')"| App
```

- Values go **down** as props; requests to change go **up** through callback props.
- `App` passes the function itself (`on_add=add`), and the row says which product: `on_click=lambda: on_add(product["id"])`. Because `product` is the row's own parameter, every row's lambda sees its own product. There's no loop variable to get wrong.
- `count` and `total` are calculated in `App` on every run, never stored.
- Each row's "show info" toggle is **local** state: nobody else needs it, so it isn't lifted.

---

### Example 07: An observable model

The same shop, but the cart is a `Cart` class: data, derived properties (`count`, `total`) and the rules (`add`, `remove`, `clear`, at most 5 of each item). Components receive the cart as a prop and call its methods directly: `on_click=lambda: cart.add(pid)`. `on_click=cart.clear` works too: it's a function that takes no arguments.

Run the screenless demo too:

```bash
python examples/07_observable_model.py --demo
```

It subscribes a listener (the same mechanism Flet uses) and prints a line each time the cart changes. Notice that adding a 6th and 7th egg prints nothing: the model refused, so nothing changed.

---

### Example 08: Context

Now the cart button sits in the header and the Add buttons sit three levels down (`Shop → Aisle → ProductTile → AddButton`). Instead of drilling `cart` through every layer:

```python
CartContext = ft.create_context(None)          # 1. create, once, at module level

return CartContext(cart, lambda: Shop(...))    # 2. provide (in App)

cart = ft.use_context(CartContext)             # 3. read, in any component below
```

`Shop`, `Aisle` and `ProductTile` never mention the cart. The second context, `CurrencyContext`, holds a plain string from `App`'s state: switch to EUR and every `Price` and the `Total` change together.

Note the `lambda:` in step 2. Components must be **created inside** the provider's callback to see the value. A component created before the call (`screen = Shop()` then `CartContext(cart, lambda: screen)`) gets the default value instead. We tested this: it silently reads `None`.

---

### Example 09: Shopping cart (practical application)

A campus store with two tabs, a promo code, a free-shipping meter, Texas sales tax and a receipt. Read the docstring's diagram first:

| Piece                                        | Where it lives                                     | Why                                          |
| -------------------------------------------- | -------------------------------------------------- | -------------------------------------------- |
| Cart lines, promo code, all prices and rules | `Cart` model (observable), shared by `CartContext` | many components on both screens need it      |
| Which tab; the last order                    | `App`'s state                                      | the navigation bar *and* the screens need it |
| Category filter                              | `ShopScreen`'s state                               | only the shop screen cares                   |
| Text typed in the promo box; its error       | `PromoBox`'s state                                 | only the box cares, until Apply              |
| Product catalogue, tax rate                  | module constants                                   | never changes                                |

Things to notice:

- **`QuantityStepper` is used on both screens.** Change a quantity in the cart, switch to Shop: the card shows the same number, because both read the same cart.
- **Every total is a property** (`subtotal`, `discount`, `shipping`, `tax`, `total`, `to_free_shipping`). Nothing is stored twice.
- **The receipt is a snapshot.** `Order` is a frozen dataclass made at checkout, so it doesn't change when the cart is cleared a moment later.
- **The promo box is a controlled input:** `value=draft`, with `on_change` storing each keystroke. That's why `set_draft("")` can empty the box after a code is accepted.
- **Keys:** product cards and cart lines use `key=` with the product id, so state follows the product when the filter or the cart changes.

Try:

1. Add a "Clear cart" button to `CartScreen`. (One line: the model already has `clear()`.)
2. Add a product to `PRODUCTS`. Count how many other places you had to change. (None.)
3. Make `FLET20` valid only when the subtotal is at least $30. Change only the model; `PromoBox` already shows whatever message `apply_promo()` returns.

---

## 3. Common mistakes

| Symptom                                                         | Cause                                                                                                                                  | Fix                                                                                    |
| --------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| Screen doesn't update after a change                            | List or dict changed in place, then the same object passed to the setter                                                               | Make a new one: `items + [x]`, `{**d, k: v}`, `[x for x in items if ...]`              |
| Changes to a module-level variable never show                   | Globals don't trigger re-runs, and they're shared by every user                                                                        | `use_state` or a model in `use_state`                                                  |
| Counter goes up by 1 when you set it twice                      | `set_count(count + 1)` uses this run's `count`                                                                                         | `set_count(lambda c: c + 1)`                                                           |
| State jumps to the wrong row after a delete                     | Components matched by position                                                                                                         | `key=item_id` on components in a changing list                                         |
| A value suddenly belongs to a different variable                | A hook inside an `if`, loop or handler                                                                                                 | All hooks at the top of the component, every run                                       |
| `use_context` returns `None` (the default)                      | Component created outside the provider's callback, or no provider above it                                                             | Create the components *inside* `Context(value, lambda: ...)`                           |
| `RuntimeError: Hooks must be called inside a component render.` | Forgot `@ft.component`. If a decorated component is further up, there's no error: the hooks quietly become part of that parent instead | Add the decorator to every function that calls a hook                                  |
| Handler gets the event object instead of your value             | `on_click=lambda pid=p.id: add(pid)`: Flet counts **all** parameters, defaults included, and passes the event                          | Let the child pass the value (`on_add(product.id)`), or `lambda e, pid=p.id: add(pid)` |
| A stored total disagrees with the items                         | Derived value stored as state                                                                                                          | Calculate it each run, or make it a `@property`                                        |
| Observable listener never fires (in a test)                     | Flet keeps listeners **weakly**; a `lambda` with no variable is garbage-collected                                                      | Keep the listener in a variable                                                        |
| `page.update()` "needed"                                        | Habit from Modules 01–04                                                                                                               | Not with components: call the setter, or change the observable                         |

---

## 4. Exercise: Movie Night seat picker

**Goal:** a seat picker for a cinema. Pick seats on a map, see the price add up, switch showtimes, book, and see your booked seats turn grey.

```text
            ════════ screen ════════
       A  ▢ ▢ ▣ ▣   ▢ ▢ ▢ ▢   $8        ▢ free
       B  ▢ ▢ ■ ■   ▢ ▢ ▢ ▢   $8        ▣ yours
       C  ▢ ▢ ■ ■   ■ ■ ▢ ▢   $11       ■ taken
       ...
       2 seats   A3, A4                  $16.00
       [ Book seats ]
```

Start from [`exercise/seat_picker.py`](exercise/seat_picker.py). It **runs as it is**: a grey seat map with red TODO labels.

### Part A: The model, without a screen

Finish the `Booking` class (an `@ft.observable` dataclass). The docstrings spell out each rule.

| TODO | What                                                                               |
| ---- | ---------------------------------------------------------------------------------- |
| A1   | `status(seat)`: `"taken"`, `"selected"` or `"free"`                                |
| A2   | `toggle(seat)`: pick / un-pick, refusing taken seats and a 7th seat, with messages |
| A3   | `count` and `total`: **derived** properties                                        |
| A4   | `change_showtime(t)`: switch, and clear the picks and the message                  |
| A5   | `book()`: return a `Ticket` snapshot, mark the seats as sold, clear the picks      |

```bash
python exercise/seat_picker.py --test
```

All 10 checks must **PASS** before Part B.

### Part B: The components

```bash
flet run exercise/seat_picker.py
```

| TODO | What                                                                                           | Skills                         |
| ---- | ---------------------------------------------------------------------------------------------- | ------------------------------ |
| B1   | `Seat(seat_id)`: colour by status, tooltip with the price, click calls `booking.toggle()`      | `use_context` (Example 08)     |
| B2   | `ShowtimePicker()`: a SegmentedButton showing the **current** showtime                         | reading and changing the model |
| B3   | `Summary(on_book)`: message, count, sorted seat list, total, Book button (disabled when empty) | derived values; callback prop  |
| B4   | `App`: state for the last `Ticket`                                                             | `use_state` (Example 03)       |
| B5   | `App`: `book()`, and show `Confirmation` while there's a ticket                                | lifted state (Example 06)      |

Read the provided `SeatMap`, `Legend` and `Confirmation` first. `SeatMap` shows you the `key=` pattern, and `Confirmation` shows the props `App` must pass.

### What to submit

1. `seat_picker.py`
2. The output of `python exercise/seat_picker.py --test` (10/10)
3. Two screenshots: six seats picked with the "at most 6" message showing, and the seat map after booking, with your booked seats grey
4. Short answers:
   - **a.** `count` and `total` are properties, not fields that `toggle()` keeps up to date. What could go wrong with fields?
   - **b.** `Seat` calls `booking.toggle()` even for a taken seat, instead of just disabling it. Give one reason to keep that rule in the model.
   - **c.** `SeatMap` gives each seat `key=seat_id`. In this app the seats never move, so would anything break without keys? Describe a change to the app where keys would matter.

### Grading checklist

- [ ] `--test` passes 10/10
- [ ] Seats show free / yours / taken in the right colours, with price tooltips
- [ ] Tapping toggles a seat; tapping a taken seat shows "… is already taken"; a 7th seat is refused with a message
- [ ] Count, sorted seat list and total update with every tap; Book is disabled with nothing picked
- [ ] Switching showtime shows that showtime's taken seats and clears your picks
- [ ] Booking shows the confirmation; "Book more seats" returns to the map with the booked seats taken, for that showtime only
- [ ] No component stores a count or total of its own; no `page.update()` anywhere
- [ ] Written answers

**Stretch (optional):**
- **No lonely seats:** cinemas often refuse picks that leave a single empty seat between two occupied ones. Add the rule to `toggle()` with a message, and a test for it in `_test()`.
- **Child tickets:** a − n + stepper for how many of the seats are child tickets at half price. Where should that number live?
- **Best available:** a button that picks the best N free seats together, as close to the middle of row C or D as possible.

---

## 5. Review questions

1. In your own words, what does "the screen is a function of the state" mean?
2. What does `@ft.component` do to your function? What would `Counter = ft.component(Counter)` do?
3. What's the difference between a prop and state? Who can change each one?
4. `items.append(x); set_items(items)` doesn't update the screen. Why? Write the fix.
5. Why does calling `set_count(count + 1)` twice in one handler only add 1?
6. Two sibling components need the same list. Where should the state live, and how does each sibling change it?
7. When is context better than props? When is a prop better?
8. Why is the cart's `total` a property rather than a field?
9. Why must hooks be called in the same order on every run?
10. Why is a module-level variable a bad place for a user's cart in a web app?

---

## 6. Key terms

| Term                 | Meaning                                                                                             |
| -------------------- | --------------------------------------------------------------------------------------------------- |
| **State**            | Data that changes while the app runs and affects what's on screen                                   |
| **Imperative UI**    | You change controls yourself, step by step (Modules 01–04)                                          |
| **Declarative UI**   | You describe the screen for the current state; the framework updates it                             |
| **Decorator**        | A function that takes a function and returns a function; `@name` is shorthand                       |
| **Component**        | A function decorated with `@ft.component` that returns controls                                     |
| **Props**            | A component's parameters: input from its parent, read-only                                          |
| **Hook**             | A `use_...` function that gives a component memory or access to things; called at the top, in order |
| **Setter**           | The function from `use_state` that stores a new value and triggers a re-run                         |
| **Updater function** | Passing a function to a setter (`lambda c: c + 1`) so it gets the latest value                      |
| **Lifting state up** | Moving state to the nearest common parent so siblings can share it                                  |
| **Prop drilling**    | Passing a prop through components that don't use it, just to reach one that does                    |
| **Context**          | A value an ancestor provides and any component below can read                                       |
| **Derived state**    | A value calculated from state, not stored                                                           |
| **Key**              | A stable identity for a component in a list (`key=item.id`)                                         |
| **Observable**       | An object that notifies listeners when it changes (`@ft.observable`)                                |
| **Model / view**     | Data and rules (model) kept apart from the code that shows them (view)                              |

---

## 7. Completion checklist

- [ ] Ran Example 01 and can explain what `@shout` does
- [ ] Saw Example 02's badge bug for yourself
- [ ] Broke all four rules in Example 05 and can explain each result
- [ ] Ran Example 07's `--demo`
- [ ] Did at least one **Try** in Example 09
- [ ] Exercise submitted

**Next:** [Module 06: Forms and validation](../T06-Forms-and-Validation/). The promo box in Example 09 was a tiny form: one field, one rule, one error message. Module 06 builds a full registration form with many fields, validation as you type, and a submit button that's only enabled when everything is valid.

## References

- [Flet documentation](https://flet.dev/docs/)
- [PEP 318: Decorators for functions and methods](https://peps.python.org/pep-0318/)
- [Python `functools.wraps`](https://docs.python.org/3/library/functools.html#functools.wraps)
- [Python `dataclasses`](https://docs.python.org/3/library/dataclasses.html)
- Flet's components follow React's model, so React's guides apply almost word for word: [Managing state](https://react.dev/learn/managing-state), [Rules of hooks](https://react.dev/reference/rules/rules-of-hooks), [Passing data deeply with context](https://react.dev/learn/passing-data-deeply-with-context)
