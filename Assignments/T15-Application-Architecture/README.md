<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T15-Application-Architecture
name: T15-Application-Architecture
title: Application Architecture
description: Why one-file apps get hard to change; layers (domain, data, service,
  presentation) and the dependency rule; models that hold the rules; repositories
  as contracts (typing.Protocol) with contract tests; a service layer for what the
  app can do; a view model with commands and outcomes; dependency injection, the composition
  root and settings from the environment; translating errors between layers; checking
  every layer without a screen; refactor an inventory manager.
category: Assignments
date_due:
  month: 4
  day: 14
  year: 2027
  hour: 2359
```

</details>

# Module 15: Application Architecture

<center><img src="./images/progress-15.svg" width="600"></center>

**Practical application:** a refactored inventory manager

> **Time:** 5 hours
> **You need:** Module 05 (components, `use_state`, `@ft.observable`, context), Module 06 (parsing and validating forms, field errors), Module 09 (`ft.Router`, route parameters, context for route screens), Module 11 (`use_dialog`, SnackBars) and Module 14 (SQLite, migrations, transactions, the data folder). Every app so far fit in one file. This module is about what to do when it doesn't: where each piece of code should live, so that the app stays easy to change, test and extend as it grows.

---

## Learning objectives

By the end of this module you can:

1. Recognise the signs of a tangled app (one rule written in two places, one change that touches many handlers, nothing you can test without clicking) and explain what causes them.
2. Split an app into **layers** (domain, data, service, presentation) and say what each layer may know about.
3. Keep each business rule in **one** place, and keep "turn this text into a number" out of the rules.
4. Hide storage behind a **repository** with a written contract (`typing.Protocol`), and check any repository with the same **contract tests**.
5. **Translate errors** at the edge of each layer, so screens only ever see a message and a field.
6. Write a **view model** that holds what the screens show and offers commands that return an outcome.
7. Use **dependency injection** (hand in repositories, clocks and settings) and plug the app together in one **composition root**.
8. Read settings from the environment once, at startup.
9. Check every layer below the screen from the terminal, in under a second.

---

## 1. Background

### 1.1 One file that does everything

Run Example 01 first and use it for a few minutes. It's a working inventory manager for a makerspace (Arduinos, filament, safety glasses). It's also written the way most first versions are: one component, with the SQL, the rules, the parsing and the screen mixed together in its handlers. That's called a **monolith**.

It works. It also has bugs that are hard to see in the code, because nothing is in one place:

| Try this in Example 01                                         | What happens                                    | Why                                                                                   |
| -------------------------------------------------------------- | ----------------------------------------------- | ------------------------------------------------------------------------------------- |
| Count the **LOW** labels, then read the summary line           | The summary says **4 low**; only 3 rows say LOW | Two versions of the rule: the summary uses `<=`, the list uses `<`. Ear defenders (4 of 4) are low in one and not the other |
| Open Arduino Uno, set the unit cost to `4.35`, Save, open it again | It says **4.34**                            | Two parsers: adding uses `round(float(...) * 100)`, editing uses `int(float(...) * 100)`, and `4.35 * 100` is `434.99999999999994` (Module 14) |
| Receive `-5`, or issue `-5`                                    | Receiving takes stock away; issuing adds it     | Nobody checks that a quantity is positive                                             |
| Type `abc` as the quantity and press Receive                   | Nothing happens; a traceback in the terminal    | `int("abc")` in a handler, with no form check                                         |
| Edit an item and clear its name                                | It's saved with no name                          | Adding checks the name; editing doesn't                                               |
| Delete an item with 9 in stock                                 | It's gone, with no question and no record        | No rule, and no history to look at                                                    |
| Ask "who took the last breadboard?"                            | Nobody can tell                                  | Quantities are overwritten; changes aren't recorded                                   |

None of these is hard to fix. The trouble is **where** the fixes go. "Is this item low?" is decided in two handlers; the money parser is in two handlers; the "is this a number?" checks are in four. Each fix has to be made in several places, and nothing tells you when you've missed one. Then come the questions the monolith can't answer at all:

- **How do you test** "you can't issue more than you have"? Only by running the app and clicking.
- **How do you keep the data in memory** for a demo or a test? The database is opened when the file is imported.
- **Where would a stock history go?** In every handler that changes a quantity.

Architecture is the answer to "where does each piece of code live?", chosen so that each of those questions has a short answer.

### 1.2 Layers

The usual answer is to split the app into **layers**. Each one has one job, and each one only uses the layers **below** it:

```text
  ┌─────────────────────────────────────────────────────────────────────┐
  │ PRESENTATION   ui/  screens, dialogs, tiles   (Flet)                │  what you see and tap
  │                state.py  the view model:  screen state + commands   │
  │                forms.py  text from fields -> values                 │
  ├─────────────────────────────────────────────────────────────────────┤
  │ SERVICE        service.py  receive, issue, adjust, create, delete   │  what the app can DO
  ├─────────────────────────────────────────────────────────────────────┤
  │ DATA           repository.py         the contract + MemoryRepository│  where data is KEPT
  │                sqlite_repository.py  the same contract, in SQLite   │
  ├─────────────────────────────────────────────────────────────────────┤
  │ DOMAIN         models.py  Item, Movement, Summary + their rules     │  what the things ARE
  │                errors.py  the errors every layer understands        │
  └─────────────────────────────────────────────────────────────────────┘
        imports point DOWN only:  ui -> state -> service -> repository -> models
```

| Layer            | Its job                                              | It knows about                | It must **not** know about                    |
| ---------------- | ---------------------------------------------------- | ----------------------------- | --------------------------------------------- |
| **Domain**       | The things (Item, Movement) and the rules about them | Nothing else                  | Flet, SQL, files, the clock, the screen       |
| **Data**         | Keeping and finding things                           | The domain                    | Flet, the rules, the screen                   |
| **Service**      | One method per thing a user can do                   | Domain, a repository contract | Flet, SQL, which repository it has            |
| **Presentation** | Showing the state, turning taps and text into calls  | Everything below              | SQL, files (it asks the service)              |

That last column is the **dependency rule**: code may import from the layers below it, never from the layers above. The rule is what lets you change one layer without touching the others. Example 06 checks it: it imports the bottom layers in a fresh Python process and confirms that `flet` was never loaded.

### 1.3 The domain: models and rules

[`inventory/models.py`](examples/inventory/models.py) is plain data and the rules about it:

```python
@dataclass(frozen=True)
class Item:
    sku: str
    name: str
    category: str
    quantity: int = 0
    reorder_level: int = 0
    unit_cost_cents: int = 0

    @property
    def is_low(self) -> bool:
        """THE low-stock rule. At or below the reorder level (so 0 is always low)."""
        return self.quantity <= self.reorder_level
```

- **One rule, one place.** The summary card counts `item.is_low`; the Low badge shows `item.is_low`; the "low only" filter keeps `item.is_low`. They can't disagree any more, because there's nothing to disagree with.
- **Frozen dataclasses.** An `Item` can't be changed after it's made. To change one you make a new one: `replace(item, quantity=12)`. A screen can't accidentally change an item that the service is still checking, and "old" and "new" can be compared.
- **No Flet, no SQL, no clock.** When a rule needs the time, it's given `now` (the exercise's `Loan.is_overdue(now)`). That's what lets a check ask "is this overdue ten days from now?" without waiting ten days.

[`inventory/errors.py`](examples/inventory/errors.py) is part of the domain too: the errors that every layer understands. `InsufficientStock`, `DuplicateSku`, `NotFound` and `StorageError` all inherit from `InventoryError`, and each has a `.message` written for people. A screen can then catch **one** type and show **one** attribute.

### 1.4 The data layer: repositories

A **repository** is the only part of the app that knows where the data is kept. Everything above it asks for `Item`s and gets `Item`s.

[`inventory/repository.py`](examples/inventory/repository.py) starts with the **contract**: the methods every repository must have.

```python
class ItemRepository(Protocol):
    def get(self, sku: str) -> Item | None: ...
    def all(self) -> list[Item]: ...
    def add(self, item: Item, movement: Movement | None = None) -> None: ...
    def update(self, item: Item) -> None: ...
    def record(self, item: Item, movement: Movement) -> None: ...
    def delete(self, sku: str) -> None: ...
    def movements(self, sku: str) -> list[Movement]: ...
```

`typing.Protocol` describes a shape: **any** class with these methods counts as an `ItemRepository`, without inheriting from anything. That's Python's "duck typing", written down so that you (and your editor) can see what's expected. The service is written against the contract, so it works with all of these:

| Repository               | Where                                              | Good for                                         |
| ------------------------ | -------------------------------------------------- | ------------------------------------------------ |
| `MemoryRepository`       | `repository.py`: two dicts                         | Checks and demos: fast, starts empty, saves nothing |
| `SqliteRepository`       | `sqlite_repository.py`: everything from Module 14 | The real app                                     |
| `LoggingRepository`      | Example 03: wraps another one, prints every call   | Seeing what the service asks for                 |
| `FlakyRepository`        | Example 04: wraps another one, fails every 2nd save | Seeing what the app does when storage fails     |

The last two are **wrappers** (the *Decorator* pattern): they hold another repository, do something extra, and pass each call on. Neither one changes a line of the service.

A contract is more than method names. It also says what each method **promises**: `all()` is sorted by name, `movements()` are newest first, `add()` of a used SKU raises `DuplicateSku`. Example 03 writes those promises as **contract tests** and runs the same tests on every repository, including a `SloppyRepository` that looks fine and breaks two of them. When you write a new repository (Postgres, a web API, a JSON file), the contract tests tell you whether it's right.

Two jobs a repository does that are easy to forget:

1. **Translate errors.** `sqlite3.IntegrityError` on a used SKU becomes `DuplicateSku`; any other `sqlite3.Error` becomes `StorageError`. The original is kept as `__cause__` (`raise StorageError(...) from e`), so nothing is lost for debugging. Nothing above the repository ever sees a `sqlite3` exception, so swapping the storage never means changing an `except` in a screen.
2. **Hand out objects, not rows.** The service gets `Item` and `Movement`, never a `sqlite3.Row`. Dates are text in the file and `datetime`s outside it.

The methods are shaped around what the **service** needs, not around SQL. `record(item, movement)` saves a new quantity **and** the movement that explains it. The SQLite repository does both in one transaction (Module 14), so you never get one without the other.

### 1.5 The service layer: what the app can do

[`inventory/service.py`](examples/inventory/service.py) has one method per thing a user can do: `create`, `receive`, `issue`, `adjust`, `update_details`, `delete`. Each one:

1. checks the rules (raising `ValidationError`, `InsufficientStock`, ...)
2. works out the new state (a new `Item`, and a `Movement` that explains the change)
3. asks the repository to save it

```python
def issue(self, sku: str, quantity: int, note: str = "") -> Item:
    _positive(quantity)
    item = self.item(sku)
    if quantity > item.quantity:
        raise InsufficientStock(item.sku, item.quantity, quantity)
    return self._move(item, -quantity, ISSUE, note)
```

It takes **typed values** (`12`, not `"12"`) and returns models. It doesn't know whether it was called from a screen, a script or a check. Rules that belong to the whole app, like "only an empty item can be deleted", live here, so they're enforced whoever calls.

There are two kinds of checking, and they go in different places:

| Question                          | Who can answer it          | Where                         | Example                         |
| --------------------------------- | -------------------------- | ----------------------------- | ------------------------------- |
| "Is this text a number?"          | Only the form: it saw the text | `forms.py` (presentation) | `"two"` → "Enter a whole number" |
| "Is this allowed?"                | The rules                  | `models.py` / `service.py`    | issue 50 of 8 → "Only 8 in stock" |
| "Is this SKU already taken?"      | The storage                | the repository                | `UNIQUE` / primary key → `DuplicateSku` |

The service checks its rules **even if** the form already did. A form is one way in; a script, an import or a future web API are others.

### 1.6 The presentation layer: a view model and plain screens

Between the screens and the service sits a **view model**: [`inventory/state.py`](examples/inventory/state.py). It holds what the screens show (the search text, the filters, the list, the totals) and offers **commands** that take what the user typed and return an `Outcome`:

```python
outcome = state.move("ELC-101", "issue", "5", "Robotics club")
outcome.ok          # False
outcome.errors      # {"quantity": "Only 3 in stock"}       field -> message ("form" = not one field)
outcome.message     # "Issued 5 × Arduino Uno" when it worked (for a SnackBar)
```

Inside, a command parses the text (`forms.py`), calls the service, and turns any `InventoryError` into an `Outcome`. After a change it calls `refresh()`, which reloads the list and the totals. Because the class is `@ft.observable` (Module 05), every screen that reads it re-renders. The screens, then, contain **no rules and no `try`/`except`**. They draw the state and pass on what the user did:

```python
def save():
    outcome = state.create(draft)
    if outcome.ok:
        set_draft(None)
        snack(outcome.message)
    else:
        set_errors(outcome.errors)          # each message lands under its field
```

Not everything goes in the view model. What's typed into an **open dialog** belongs to that screen alone, so it stays in the screen's `use_state`. What **other screens need** (the items, the filters, the totals) lives in the view model. That's Module 05's local vs shared state, applied to a whole app.

The pieces of screen in [`inventory/ui/components.py`](examples/inventory/ui/components.py) are plain functions: data and callbacks in, controls out (`item_tile(item, on_open)`, `summary_card(summary, ...)`). Plain functions are easy to reuse; Example 04 draws its panel with the same `summary_card` and `stock_badge` as the real app.

### 1.7 Dependency injection and the composition root

Look at how the service gets its repository:

```python
class InventoryService:
    def __init__(self, repo: ItemRepository, clock=datetime.now):
        self._repo = repo
        self._clock = clock
```

It doesn't create one. It's **handed** one, along with a clock. That's **dependency injection**: an object is given the things it depends on, instead of making them. It's what makes the parts swappable:

```python
InventoryService(SqliteRepository("inventory.db"))                     # the app
InventoryService(MemoryRepository(), clock=lambda: datetime(2026, 12, 17, 12, 0))   # a check
```

The clock is a dependency too. A service that calls `datetime.now()` itself gives different answers every time it runs. One that's handed a clock can be handed one that never moves (the checks), or one you can wind forward (the exercise's "+1 day" button).

Something still has to create the real parts and plug them together. That happens in **one** place, the **composition root**. Here it's `build_state()` in [Example 07](examples/07_inventory_manager.py):

```python
def build_state(config) -> InventoryState:
    if config.storage == "memory":
        repo = MemoryRepository()
    else:
        repo = SqliteRepository(config.db_path)
    service = InventoryService(repo)
    if config.demo_data and not service.items():
        seed(service)
    return InventoryState(service)

def main(page: ft.Page):
    page.render_views(App, build_state(load_config()))
```

It's the only code that knows the whole app. Change one line here and the app keeps its data in memory; nothing else changes.

**Settings** come from the environment, read **once**, by [`inventory/config.py`](examples/inventory/config.py): `INVENTORY_STORAGE`, `INVENTORY_DB`, `INVENTORY_DEMO`. `load_config(environ)` takes the environment as an argument, so a check can pass a plain `dict`:

```bash
INVENTORY_STORAGE=memory flet run examples/07_inventory_manager.py       # macOS, Linux
$env:INVENTORY_STORAGE="memory"; flet run examples/07_inventory_manager.py   # Windows PowerShell
```

How do the **screens** get the view model? Route screens get no props (Module 09), so the root **provides** it through a context and every screen reads it:

```python
StateContext(state, lambda: ft.Router(ROUTES, manage_views=True))      # App(), once
state = ft.use_context(StateContext)                                   # in any screen
```

That's dependency injection, the Flet way: a screen asks for "the state" and gets whatever the root provided. Example 04 provides three different ones, built on three different repositories, to the **same** panel.

### 1.8 Errors across the layers

Each layer stops the problems it's responsible for, and only those:

```text
  Screen      Forms           Service             Repository
  "Save"  ->  "a number?" ->  "allowed?"     ->   "saved?"
               FieldError      ValidationError     sqlite3.IntegrityError -> DuplicateSku
                               InsufficientStock   sqlite3.OperationalError -> StorageError
                               NotFound
                    \______________ all come back up as an InventoryError __________/
                                          |
  Shown   <-  View model: Outcome(errors={"quantity": "Only 8 in stock"})
```

Example 05 draws this trip for whatever you type. Three habits make it work:

- **Translate at the edge.** A layer turns the errors of the thing it uses into the app's own errors (`sqlite3.Error` → `StorageError`). Use `raise ... from e` so the original stays attached for debugging.
- **Say which field.** `ValidationError("quantity", ...)` carries the field it's about, so the screen can put the message under the right box.
- **Catch your own errors, not everything.** The view model catches `InventoryError` and nothing else. A `TypeError` or a `KeyError` is a **bug**; turning it into a friendly red message would hide it. Let it crash loudly while you're developing.

### 1.9 The payoff: checks without a screen

Once the rules live below the screen, you can check them without one. Example 06 runs **62 checks** on every layer (models, forms, service, both repositories, the view model, the config and the layer boundaries) in about half a second, with no window and no database file:

```text
service
  ✓ issue more than there is: InsufficientStock
  ✓ a refused change saves nothing
  ✓ movements use the injected clock
...
62/62 checks passed in 557 ms
```

Compare that with testing the monolith: start the app, click, type, look. Every time, for every rule. Each check in Example 06 is a tiny function, and `check()` records ✓ or ✗; that's all a test runner is. Module 18 replaces the hand-made runner with **pytest**, and the checks barely change.

### 1.10 How much architecture is enough?

Layers cost something: more files, more names, and a call that passes through four of them. A 100-line app with one screen doesn't need a repository protocol. Reach for the next piece when you feel the pain it removes:

| You notice                                                  | Add                                             |
| ----------------------------------------------------------- | ----------------------------------------------- |
| The same rule in two handlers                               | A model property or a service method            |
| You can't test a rule without clicking                      | A service, with its storage handed in           |
| SQL or file code in your screens                            | A repository                                    |
| `try`/`except` and parsing in every handler                 | A view model with commands and outcomes         |
| "Which database does this use?" has several answers         | A composition root and a config                 |
| You want a second kind of storage, or a fake one for tests  | A contract (`Protocol`) and contract tests      |

The goal isn't a particular set of folders. It's that each question in 1.1 has a short answer.

### 1.11 Packages and imports

The refactored app is a **package**: a folder with an `__init__.py`, imported by name (`from inventory.service import InventoryService`). Inside the package, modules import each other with **relative** imports:

```python
from .models import Item               # a module in the same package
from ..forms import money              # from ui/components.py: one package up
```

Python finds `inventory` because it puts the running script's folder on `sys.path`. Running `python examples/02_layers_in_terminal.py` or `flet run examples/07_inventory_manager.py` puts `examples/` there, and `inventory/` sits in `examples/`. Two things that go wrong:

- `python examples/inventory/service.py` gives `ImportError: attempted relative import with no known parent package`. Package modules aren't programs: run something that imports them.
- Two modules that import each other give `ImportError: cannot import name ... (most likely due to a circular import)`. Imports pointing down only (1.2) avoid it. When two modules at the same level both need a thing, give it its own module. That's why `StateContext` lives alone in `ui/context.py`.

### 1.12 New tools in this module

| Tool                                         | What it's for                                                        |
| -------------------------------------------- | -------------------------------------------------------------------- |
| `typing.Protocol`                            | Write down a contract: the methods a class must have                  |
| `@dataclass(frozen=True)`, `dataclasses.replace()` | Values that can't change; a changed copy                      |
| `@property`                                  | A rule that reads like a field: `item.is_low`                         |
| `raise NewError(...) from e`, `e.__cause__`  | Translate an error and keep the original                              |
| `@contextlib.contextmanager`                 | A reusable `with` block (`_translated("save")` in the SQLite repository) |
| `threading.RLock`                            | One SQLite connection, safe even if two threads use it at once        |
| `ft.create_context`, `ft.use_context`        | Hand the view model to every screen                                   |
| `@ft.observable`                             | Screens re-render when the view model changes (Module 05)             |
| `os.environ`, `load_config(environ)`         | Settings, read once at startup                                        |

---

## 2. The examples

| #   | File                                                                       | Topic                                                                    |
| --- | -------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| 01  | [`examples/01_monolith.py`](examples/01_monolith.py)                       | The monolith: a working app with everything in one component, and its bugs |
| 02  | [`examples/02_layers_in_terminal.py`](examples/02_layers_in_terminal.py)   | The rules without a screen: a morning at the makerspace in the terminal  |
| 03  | [`examples/03_swap_storage.py`](examples/03_swap_storage.py)               | One scenario on three repositories; contract tests catch a sloppy one    |
| 04  | [`examples/04_dependency_injection.py`](examples/04_dependency_injection.py) | One panel, three sets of parts: SQLite, memory, flaky                  |
| 05  | [`examples/05_errors_across_layers.py`](examples/05_errors_across_layers.py) | Follow an error from the form to the database and back                 |
| 06  | [`examples/06_check_inventory.py`](examples/06_check_inventory.py)         | 62 checks of every layer in about half a second                           |
| 07  | [`examples/07_inventory_manager.py`](examples/07_inventory_manager.py)     | **The refactored inventory manager**: the composition root                |
| —   | [`examples/inventory/`](examples/inventory/__init__.py)                    | The layered app itself. Read `__init__.py` first: it gives the reading order |

Run every example **from the module folder** (`15-Application-Architecture/`). The terminal ones use `python`; the apps use `flet run`.

---

### Example 01: The monolith

- Before reading any code, use the app for five minutes and try the table in 1.1. Which bug would a user notice first?
- Find the two lines that decide whether an item is low. Then find the two that turn a cost into cents.
- You're asked to add a history of stock changes. List every function you'd have to change.
- How would you check "you can't issue more than you have" without the window? (You can't, yet. Keep the question for Example 02.)

### Example 02: The rules, without a screen

```bash
python examples/02_layers_in_terminal.py
```

- Read the output next to the code. Every ✗ line is a rule doing its job: where is each one enforced?
- Section 3 prints the history with every time 09:00. Why is it the same every run? Find `fixed_clock` and where it's handed in.
- The last line says `'flet' in sys.modules: False`. What does that prove about the layers below the view model?

### Example 03: Swap the storage

```bash
python examples/03_swap_storage.py
```

- The same scenario runs on three repositories and gives identical results. Which file would you change to add a fourth?
- Read the calls the `LoggingRepository` printed for one `issue()`. Why does the service `get` the item before it `record`s?
- In the contract table, `SloppyRepository` keeps 6 of 8 promises. Read its two bugs. Which one would cause a bug in the app, and what would the user see?

### Example 04: Dependency injection

- Change some counts on **SQLite file**, switch to **Memory**, and back. Which kept your changes? Why does Memory start fresh each time?
- Switch to **Flaky** and press + a few times. Every second save fails: where does the message come from, and why doesn't the count change?
- `StockPanel` never imports a repository. How does it get the state? What does `key=choice` do (Module 10)?

### Example 05: Errors across layers

- Tap each preset and press **Save**. For each one, which layer stopped it?
- In "New item", **Blank** shows three errors at once and **Typos** two; **Too many** (in "Issue stock") shows one. Why can the form report every problem at once, while the service stops at the first broken rule?
- Turn on **Storage read-only** and save **Works**. Read the Repository line: which `sqlite3` error happened, and what did it become?
- Why does the service "pass it up" instead of catching it?

### Example 06: Check every layer

```bash
python examples/06_check_inventory.py
```

- How long did 62 checks take? How long would they take by hand in the app?
- Break a rule on purpose: change `<=` to `<` in `Item.is_low` and run it again. Which checks fail? (Put it back.)
- The boundary checks start a new Python process. Why not just look at `sys.modules` in this one?

### Example 07: The refactored inventory manager (practical application)

```text
  ┌──────────────────────────────┐        ┌──────────────────────────────┐
  │ Inventory                    │        │ ⇦ ELC-101              ✎  🗑  │
  │ ┌──────────────────────────┐ │        │ ┌──────────────────────────┐ │
  │ │ 11    82    $644.37    4 │ │        │ │ ▣ Arduino Uno            │ │
  │ │ items units value     low│ │        │ │ 8  in stock              │ │
  │ └──────────────────────────┘ │        │ │ Category     Electronics │ │
  │ ( 🔍 Search name or SKU    ) │  tap   │ │ Reorder at             4 │ │
  │ [All] [3D printing] [Electr…]│  ───▶  │ │ Unit cost         $24.50 │ │
  │ ▣ Arduino Uno              8 │        │ └──────────────────────────┘ │
  │   ELC-101 · Electronics      │        │ (Receive) (Issue) (Count)    │
  │ ▣ Breadboard               3 │        │ History                      │
  │   ELC-103 · Electronics  Low │        │ Issued: Robotics club     -2 │
  │ ▣ Ear defenders            4 │        │ Received: Order #1042     +4 │
  │   SAF-302 · Safety       Low │        │ Starting stock            +6 │
  └──────────────────────────────┘        └──────────────────────────────┘
```

```bash
flet run examples/07_inventory_manager.py
INVENTORY_STORAGE=memory flet run examples/07_inventory_manager.py       # nothing is saved
```

- Try the table in 1.1 again. Which bugs are gone, and which line of which file fixed each one?
- Tap the **4 low** box: the list shows the low items. How many places in the code decide "low" now?
- Issue more than there is, count a different number without a reason, delete an item with stock. Where is each refusal written?
- Read `main()` and `build_state()` from top to bottom. Which one line would you change to keep the inventory on a server instead?
- Read `inventory/__init__.py` and open the files in its order. For each one, name the layer and one thing it is **not** allowed to import.
- How many lines of Example 01 were rules, and how many were screen? Where did each kind go?

---

## 3. Common mistakes

| Symptom                                                              | Cause                                                          | Fix                                                                      |
| -------------------------------------------------------------------- | -------------------------------------------------------------- | ------------------------------------------------------------------------ |
| `ModuleNotFoundError: No module named 'inventory'`                   | The script's folder isn't the one that holds the package       | Run the examples as `python examples/...` or `flet run examples/...` (1.11) |
| `ImportError: attempted relative import with no known parent package` | You ran a module inside the package directly                  | Run the app or a script that imports it                                  |
| `ImportError: ... (most likely due to a circular import)`            | Two modules import each other                                  | Imports point down only; move a shared thing into its own module         |
| Two screens give different answers to the same question              | The rule is written twice                                      | One property or function in the model; everyone calls it                  |
| A screen has `except sqlite3.IntegrityError`                         | The storage leaked out of the repository                       | The repository translates it (`DuplicateSku`, `StorageError`)            |
| A bug shows up as a polite red message and is never fixed            | `except Exception` in the view model                           | Catch only your own base error (`InventoryError`)                        |
| A check passes today and fails tomorrow                              | The service calls `datetime.now()` itself                      | Hand in a clock                                                           |
| The checks write into the real database                              | The service creates its own repository                         | Hand the repository in; use `MemoryRepository` in checks                  |
| The quantity changed, but the history doesn't show why               | Two separate saves, and the second failed                      | One repository method (`record`) that does both in one transaction        |
| The screen doesn't update after a command                            | The view model changed a private (`_`) field, or changed a list in place | Assign public fields; `refresh()` after every change            |
| Changing a column name breaks screens                                | Screens read `row["unit_cost_cents"]` themselves               | The repository turns rows into objects                                    |
| The same file path or option is in three files                       | Settings scattered as constants                                | `config.py`, read once in the composition root                            |
| `isinstance(repo, ItemRepository)` raises `TypeError`                | A `Protocol` isn't a base class                               | Don't check: call the methods (or add `@runtime_checkable` if you must)   |
| Ten files for a to-do list                                           | Layers added before they were needed                           | Start simple; add a layer when you feel its pain (1.10)                   |

---

## 4. Exercise: Tool shed

**Goal:** a lending app for a club's tool shed. Members borrow a drill for a week, a hedge trimmer for the weekend. The app lists every tool with where it is, lends tools out, takes them back, renews loans once, and shows what's overdue. You build it **in layers**, the same way as Example 07's inventory: the rules and the storage first, checked from the terminal, then the screens.

```text
  ┌──────────────────────────────┐        ┌──────────────────────────────┐
  │ Tool shed           ⏩ +1 day│        │ ⇦ Cordless drill    ⏩ +1 day│
  │ Fri 18 Dec                   │        │   Fri 18 Dec                 │
  │ ( 🔍 Search tools          ) │        │ DR-01 · Power tools          │
  │ [All 12][On loan 5][Overdue 1]│       │ ┌──────────────────────────┐ │
  │ ⚒ Bar clamps (pair) Available│        │ │ 👤 With Ana Lopez         │ │
  │   CL-01 · Hand tools         │  tap   │ │ Out Wed 09 Dec · due Wed 16 Dec
  │ ⚒ Claw hammer      Ben Okafor│  ───▶  │ │ 2 days late              │ │
  │   HM-01 · Hand  Due tomorrow │        │ │ [Return]  (Renew)        │ │
  │ ⚡ Cordless drill   Ana Lopez│        │ │ It's overdue: bring it back instead
  │   DR-01 · Power  2 days late │        │ └──────────────────────────┘ │
  │ ⚡ Hand saw         Available│        │ History                      │
  │ ...                      (+) │        │ Ana Lopez · out Wed 09 Dec   │
  └──────────────────────────────┘        └──────────────────────────────┘
```

The rules of the shed:

- A loan lasts **7 days**. A tool is overdue from the day **after** its due date.
- A member can have at most **3 tools** out, and can't borrow anything while one of theirs is overdue.
- A loan can be **renewed once**, adding 7 days to the due date, but not once it's overdue.

Start from [`exercise/`](exercise/). It's laid out like `examples/inventory/`:

| File                                                                 | Layer          | What's in it                                                     | TODO        |
| -------------------------------------------------------------------- | -------------- | ---------------------------------------------------------------- | ----------- |
| [`toolshed/__init__.py`](exercise/toolshed/__init__.py)              |                | The reading order. **Read it first**                              |             |
| [`toolshed/errors.py`](exercise/toolshed/errors.py)                  | Domain         | `ShedError` and its kinds; each has `.message` and `.field`      |             |
| [`toolshed/models.py`](exercise/toolshed/models.py)                  | Domain         | `Tool`, `Loan`, `Summary`, and the rules                          | A1, A5      |
| [`toolshed/clock.py`](exercise/toolshed/clock.py)                    |                | `DemoClock`: the real time plus some days                         |             |
| [`toolshed/repository.py`](exercise/toolshed/repository.py)          | Data           | The `ShedRepository` contract and `MemoryRepository`              | A2          |
| [`toolshed/json_repository.py`](exercise/toolshed/json_repository.py) | Data          | `JsonFileRepository`: **your** `MemoryRepository` plus a JSON file | (read it)  |
| [`toolshed/service.py`](exercise/toolshed/service.py)                | Service        | `ShedService`: lend, give back, renew                             | A3, A4, A5  |
| [`toolshed/state.py`](exercise/toolshed/state.py)                    | Presentation   | `ShedState` (the view model) and `due_text`                       | A6, A7      |
| [`toolshed/sample.py`](exercise/toolshed/sample.py), [`config.py`](exercise/toolshed/config.py) |  | Demo data; settings from the environment                    |             |
| [`toolshed/ui.py`](exercise/toolshed/ui.py)                          | Presentation   | The screens                                                       | B1–B4       |
| [`toolshed_app.py`](exercise/toolshed_app.py)                        | Composition root | `build()` and `main()`                                          | A8          |
| [`check_toolshed.py`](exercise/check_toolshed.py)                    |                | The 10 checks for Part A. Don't change it                         |             |

Every TODO has a docstring that says exactly what to do. The method around it, and the files without TODOs, show you how the rest of the app does it.

### Part A: The layers below the screen

| TODO | Where                       | What                                                                                       |
| ---- | --------------------------- | ------------------------------------------------------------------------------------------ |
| A1   | `models.py`                 | `Loan.is_overdue(now)` and `Loan.days_late(now)`: count in **dates**, not times            |
| A2   | `repository.py`             | `MemoryRepository.save_loan()` (new loans get the next id; a loan with an id replaces that one) and `loans()` (filters, newest first) |
| A3   | `service.py`                | `ShedService.lend()`: five checks in order, then a loan due in 7 days, saved               |
| A4   | `service.py`                | `ShedService.give_back()`: returned **now** (the injected clock)                            |
| A5   | `models.py`, `service.py`   | `renew_problem(loan, now)`: why a loan can't be renewed, or `None`; then `ShedService.renew()` uses it |
| A6   | `state.py`                  | `ShedState._run()`: a service call in, an `Outcome` out. Catch `ShedError` only             |
| A7   | `state.py`                  | `due_text(loan, now)`: "Due in 3 days", "Due tomorrow", "Due today", "1 day late", "4 days late", "Returned" |
| A8   | `toolshed_app.py`           | `build(environ)`: the composition root. Pick the repository and the clock from the settings, add the sample data, return the view model |

```bash
python exercise/check_toolshed.py
```

The checks never touch your real data and never wait: they give the service a clock that always says **Friday 18 December 2026, 10:00**, and wind it forward when they need a loan to be late. Work through the TODOs **in order**. Later checks use earlier TODOs, so a check for A4 may say "not written yet (TODO A3)" until A3 is done. All 10 checks must pass before Part B, and the app won't start until they do.

Two things to notice while you work:

- `renew_problem` is in the **model**, not the service. The service uses it to refuse a renewal; the screen (B3) uses it to grey out the Renew button and say why. One rule, two users, and they can't disagree.
- You never write a JSON repository. `JsonFileRepository` inherits your `MemoryRepository` and only adds "load the file at the start, write it after each change". Check A2 runs the same contract on both.

### Part B: The screens

```bash
flet run exercise/toolshed_app.py
TOOLSHED_STORAGE=memory flet run exercise/toolshed_app.py       # nothing is saved
```

| TODO | Function       | What                                                                                     | Skills                                    |
| ---- | -------------- | ---------------------------------------------------------------------------------------- | ----------------------------------------- |
| B1   | `tool_tile`    | One tool: category icon, name, code and category; "Available", or the member and `due_text` (in the error colour when overdue) | `ListTile`, colour roles (Module 07) |
| B2   | `filter_bar`   | "All 12", "On loan 5", "Overdue 1"; choosing one filters the list                         | `SegmentedButton`                         |
| B3   | `loan_card`    | Where the tool is: "On the shelf" with **Lend**, or who has it, the dates, **Return** and **Renew** (greyed out with the reason) | `Card`, buttons, `disabled`  |
| B4   | `lend_dialog`  | Who's borrowing it: a field with its error, chips for recent members, Cancel / Lend        | `AlertDialog`, `TextField(error=...)`, `Chip` (Module 11) |

They're plain functions: data and callbacks in, controls out. The screens that call them (`ToolsScreen`, `ToolScreen`) are provided; read them to see what each function is given. Until you write them, each shows a red TODO box; the list still opens a tool when you tap its name.

Use the **+1 day** button in the app bar to watch loans become due, then late, without waiting a week. Where does that button's day go? Follow it: `ShedState.next_day()` → `DemoClock.advance()` → the clock the service was handed in `build()`.

### What to submit

1. Your `exercise/` folder (the `toolshed` package, `toolshed_app.py`)
2. The output of `python exercise/check_toolshed.py` (10/10)
3. Three screenshots: the list with the **Overdue** filter on; a tool that's on loan, after a renewal; the lend dialog refusing someone, with the reason under the field
4. Short answers:
   - **a.** The club wants a reminder shown the day before a tool is due. Which files would you change, and which would you leave alone? Why?
   - **b.** The club wants the shed kept in SQLite instead of JSON. What would you write, which line of which file would change, and how would you know your new repository is right?
   - **c.** Why does `renew_problem` live in `models.py`, and not in `ui.py` or `service.py`? What could go wrong if the Renew button worked it out for itself?
   - **d.** `check_toolshed.py` checks the overdue rules without waiting a week. How? Name the places where a clock is handed in.

### Grading checklist

- [ ] `check_toolshed.py` passes 10/10
- [ ] In the `toolshed` package, only `state.py` and `ui.py` import `flet`; `ui.py` imports nothing from `service.py`, `repository.py` or `json_repository.py`
- [ ] The list shows every tool with where it is; the search and the three filters work, with the right counts
- [ ] Lending works; each refusal (blank name, already out, 3 tools, an overdue tool) shows under the field or in a SnackBar
- [ ] Return and Renew work; Renew is greyed out with the reason when it isn't allowed
- [ ] **+1 day** makes loans due and then late, everywhere at once
- [ ] Your loans are still there after you close and reopen the app (JSON storage)
- [ ] Written answers

**Stretch (optional):**
- **SQLite storage:** write `SqliteShedRepository` (Module 14: a migration, one connection, a lock) and add `TOOLSHED_STORAGE=sqlite` in `build()`. Copy check A2's `try_repo` and run it on your new repository.
- **A members screen:** `/members/:name` lists one member's loans, open and past. Which layers change? (Try to add nothing to the service that isn't a read.)
- **Late fees:** 25 cents a day late, shown when a tool comes back. Where does the rule go, and how do you keep money exact (Module 14)?
- **A logging repository:** wrap any `ShedRepository` like Example 03's `LoggingRepository`, switched on by `TOOLSHED_LOG=1` in `build()`. How many repository calls does one lend make?

---

## 5. Review questions

1. Name three signs that an app is tangled. Which bug in Example 01 shows each one?
2. What are the four layers in this module, and what is each one not allowed to know about?
3. State the dependency rule. What does it let you do?
4. Why is `is_low` a property of `Item`, and not a function in a screen?
5. What does a `typing.Protocol` describe? How is it different from a base class?
6. What is a contract test? Why run the same tests on every repository?
7. Name two jobs a repository does besides reading and writing.
8. Why does `record()` take both the item and the movement?
9. What's the difference between "is this a number?" and "is this allowed?", and where does each check go?
10. What does a view model hold, and what does a command return? Why do the screens have no `try`/`except`?
11. Which state belongs in the view model, and which in a screen's `use_state`?
12. What is dependency injection? Give two things the service is handed instead of creating.
13. What is a composition root? Where is it in Example 07, and what is the only code that should know the whole app?
14. Why should the view model catch `InventoryError` and not `Exception`?
15. When is a single file the right architecture?

---

## 6. Key terms

| Term                          | Meaning                                                                                    |
| ----------------------------- | ------------------------------------------------------------------------------------------ |
| **Architecture**              | Where each piece of code lives, and which pieces may use which                             |
| **Monolith**                  | One block of code that does everything: screen, rules, storage                             |
| **Separation of concerns**    | Each part of the code has one job                                                          |
| **Layer**                     | A group of modules with one job, used only by the layers above it                          |
| **Dependency rule**           | Imports point down: a layer never imports from a layer above it                            |
| **Domain** (model)            | The things the app is about, and the rules about them                                      |
| **Business rule**             | A rule of the real world the app must follow ("only an empty item can be deleted")         |
| **Repository**                | The part of the app that knows where data is kept, and hands out objects                   |
| **Contract** (interface)      | The methods a class must have, and what each one promises                                  |
| **Protocol**                  | Python's way to write a contract; any class with the methods fits (structural typing)      |
| **Contract test**             | A test of a promise, run on every class that claims to keep it                             |
| **Decorator** (wrapper)       | An object that holds another one of the same kind, adds something, and passes calls on     |
| **Service layer**             | One method per thing a user can do; checks the rules, then asks the repository to save     |
| **View model**                | The screens' state and commands, between the screens and the service                       |
| **Outcome**                   | What a command returns: ok, or errors by field, and a message                              |
| **Dependency injection**      | Handing an object the things it needs, instead of letting it create them                   |
| **Composition root**          | The one place where the real parts are created and plugged together                        |
| **Configuration**             | Settings that change between runs, read once at startup                                    |
| **Fake** (test double)        | A simple stand-in for a real part, like `MemoryRepository` or a fixed clock                 |
| **Error translation**         | Turning another library's error into the app's own, at the edge of a layer                 |
| **Exception chaining**        | `raise New(...) from e`: the new error keeps the original as `__cause__`                   |
| **Coupling**                  | How much one part depends on the details of another (less is better)                       |
| **Cohesion**                  | How well the things in one module belong together (more is better)                         |
| **Refactoring**               | Changing how code is organised without changing what it does                               |

---

## 7. Completion checklist

- [ ] Used Example 01 and found the bugs in 1.1 in the code
- [ ] Ran Examples 02 and 03 in the terminal and read the output next to the code
- [ ] Switched between SQLite, Memory and Flaky in Example 04
- [ ] Followed every preset through the layers in Example 05, with and without read-only storage
- [ ] Ran Example 06, broke a rule on purpose, and saw which checks failed
- [ ] Used Example 07 with SQLite and with `INVENTORY_STORAGE=memory`, and read its files in order
- [ ] Exercise submitted

**Next:** [Module 16: Mobile Device Capabilities](../T16-Mobile-Device-Capabilities/). Your apps can now swap their parts. Next they meet the parts of a phone: location, the camera, motion sensors and notifications, each behind a layer of its own, with a simulated one for the computer.

## References

- [Python: `typing.Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol) and [PEP 544: Protocols](https://peps.python.org/pep-0544/)
- [Python: `dataclasses`](https://docs.python.org/3/library/dataclasses.html)
- [Python: `contextlib`](https://docs.python.org/3/library/contextlib.html)
- [Python tutorial: Packages](https://docs.python.org/3/tutorial/modules.html) and [Exception chaining](https://docs.python.org/3/tutorial/errors.html)
- [Flet: Observable](https://docs.flet.dev/types/observable/)
- [Flet: Router](https://docs.flet.dev/controls/router/)
- [Flet: Environment variables](https://docs.flet.dev/reference/environment-variables/)
- [Martin Fowler: Repository](https://martinfowler.com/eaaCatalog/repository.html), [Service Layer](https://martinfowler.com/eaaCatalog/serviceLayer.html) and [Presentation Model](https://martinfowler.com/eaaDev/PresentationModel.html)
- [Martin Fowler: Inversion of Control Containers and the Dependency Injection pattern](https://martinfowler.com/articles/injection.html)
- [Mark Seemann: Composition Root](https://blog.ploeh.dk/2011/07/28/CompositionRoot/)
- [The Twelve-Factor App: Config](https://12factor.net/config)
- [Architecture Patterns with Python: Repository pattern](https://www.cosmicpython.com/book/chapter_02_repository.html) and [Service layer](https://www.cosmicpython.com/book/chapter_04_service_layer.html) (free online)
- [Refactoring.Guru: Decorator](https://refactoring.guru/design-patterns/decorator)
