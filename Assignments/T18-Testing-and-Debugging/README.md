<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T18-Testing-and-Debugging
name: T18-Testing-and-Debugging
title: Testing and Debugging
description: Why automated tests find what hand testing misses; what to test at each
  layer; pytest (assert, reading failures, -k/-x/-v), parametrize and boundaries,
  fixtures and conftest, tmp_path and monkeypatch, contract tests; fakes for the clock,
  storage and the network (httpx MockTransport); async tests; screen tests that tap
  and type with no window; Flet's own flet test; reading tracebacks, logging, breakpoint()
  and the VS Code debugger; known bugs with xfail(strict); coverage, and testing the
  tests with mutants; test the inventory manager and a gym booking app.
category: Assignments
date_due:
  month: 4
  day: 26
  year: 2027
  hour: 2359
```

</details>

# Module 18: Testing and Debugging

<center><img src="./images/progress-18.svg" width="600"></center>

**Practical application:** application testing (the inventory manager from Module 15, tested layer by layer)

> **Time:** 5 hours
> **You need:** Module 05 (components, `use_state`), Module 11 (dialogs and SnackBars), Module 12 (`httpx`), Module 13 (`async`/`await`, back-off) and, most of all, **Module 15**: layers, a service with rules, repositories you can swap, and dependency injection. Module 15 made the inventory app *easy* to test. This module tests it, and the tests find real bugs in it.

---

## Learning objectives

By the end of this module you can:

1. Explain what automated tests find that trying the app by hand doesn't, and what they **can't** tell you.
2. Decide what to test at each layer of an app (models, service, repository, view model, screens) and why most tests belong in the lower layers.
3. Write and run **pytest** tests, choose which ones run (`-k`, `-x`, `-v`), and read a failure from the bottom up.
4. Turn a list of cases into one test with `@pytest.mark.parametrize`, and test every limit **on** the line and one step past it.
5. Build each test's world with **fixtures** (`conftest.py`, `tmp_path`, `monkeypatch`, `yield` for clean-up), and run one set of tests against two implementations (contract tests).
6. Replace the clock, the storage and the network with **fakes**, so tests are fast and give the same answer every time, including `async` code with retries.
7. Test a screen with no window: tap, type, and check what the user would see, and make a crashing handler fail the test.
8. Describe Flet's own integration testing (`flet test`): what it adds and what it costs.
9. Find a bug: read a traceback, add logging, pause the app with `breakpoint()` or the VS Code debugger, and turn the bug into a test **before** fixing it.
10. Mark known bugs with `xfail(strict=True)`, measure **coverage**, and check that your tests catch broken code (mutants).

---

## 1. Background

### 1.1 Why test? Because these tests found bugs

Module 15's inventory app was checked by hand, and by 62 checks in `06_check_inventory.py`. It worked. Then, while this module's examples were being written, a few tables of ordinary and strange inputs to `parse_whole()` and `parse_money()` (Example 02, 26 rows) found three bugs in a few milliseconds:

| Input                       | What happened                                    | Why                                                      |
| --------------------------- | ------------------------------------------------ | -------------------------------------------------------- |
| `"²"` as a quantity         | **The app crashed**                              | `"²".isdigit()` is `True`, but `int("²")` raises         |
| `"١٢"` (Arabic-Indic 12)    | Accepted as 12                                   | `isdigit()` and `Decimal()` accept every script's digits  |
| `money(123456)` = `"$1,234.56"`, typed back | "Use a number like 4.35"           | The app shows commas but wouldn't read them              |

Nobody types `²` on purpose. A student with the wrong keyboard layout does, once, in front of the class. A test that **tries everything strange** finds these cases without anyone having to think of them while clicking. (`inventory/forms.py` is fixed in both Module 15 and this module. Read the `PLAIN_NUMBER` and `THOUSANDS` patterns.)

Then a table of strange server answers (Example 07) found a bug in this module's own new code: a supplier sending `{"price": "NaN"}` crashed the app instead of showing an error, because `Decimal("NaN")` is a perfectly good `Decimal` until you compare it.

What tests give you:

- **They try what you didn't.** Hundreds of inputs, every edge, every time.
- **They remember.** A bug fixed with a test can't come back quietly. Without one, it often does.
- **They make change safe.** Rename, split, speed up: if the tests still pass, you didn't break the rules they check.
- **They explain.** `test_a_404_is_not_retried` says what the code is meant to do, and proves it does.

What tests **can't** tell you: whether the app looks right, feels fast, or is the app people wanted. Keep looking at it, and keep showing it to people.

### 1.2 What to test where

Module 15's layers are also a plan for testing. The lower the layer, the faster, simpler and more exact its tests:

```text
                 ┌──────────────────────┐   few      seconds each    "does it all fit together?"
                 │  on a device         │   flet test (1.9), and you, by hand
                 ├──────────────────────┤
                 │  screens             │   some     ~0.2 s each      tap, type, read the screen
                 ├──────────────────────┤
                 │  view model          │   more     milliseconds     Outcome, errors per field
                 ├──────────────────────┤
                 │  service + storage   │   many     milliseconds     every rule, every refusal
                 ├──────────────────────┤
                 │  models, forms, maths│   most     microseconds     tables of inputs
                 └──────────────────────┘
```

This module's 137 example tests follow that shape: 123 never start the app, and 14 do. The whole suite takes about 3 seconds, and 2.6 of those are the 14 that start the app.

Test each **rule** at the lowest layer that has it. "You can't issue more than you have" is a service rule: test it on the service, with a dozen quantities. The screen test then checks only that the screen **shows** the refusal: one case, not twelve.

### 1.3 pytest

[pytest](https://docs.pytest.org/) finds files named `test_*.py`, runs every function named `test_*` in them, and reports each one as passed or failed. A test is plain Python with `assert`:

```python
def test_an_item_at_its_reorder_level_is_low():
    item = Item("ELC-101", "Arduino Uno", "Electronics", quantity=4, reorder_level=4)
    assert item.is_low
```

```bash
python -m pytest examples                 # every test in examples/  (from the module folder)
python -m pytest examples -v              # one line per test, with its name
python -m pytest examples -k low          # only tests with "low" in their name
python -m pytest examples -x              # stop at the first failure
python -m pytest examples --lf            # only the tests that failed last time
python -m pytest examples -s              # show print() output (pytest hides it otherwise)
```

When an `assert` fails, pytest prints the values on both sides. Read a failure **from the bottom up**: the last lines say what was wrong; the lines above say where.

```text
    def test_this_one_fails_on_purpose():
        item = Item("PRT-201", "PLA filament", "3D printing", quantity=2, reorder_level=3, unit_cost_cents=2199)
>       assert item.value_cents == 4400        # 2 x 21.99 is 43.98: pytest will show 4398 == 4400
E       AssertionError: assert 4398 == 4400
E        +  where 4398 = Item(sku='PRT-201', ..., quantity=2, reorder_level=3, unit_cost_cents=2199).value_cents

tests/test_01_first_tests.py:56: AssertionError
```

A good test has three parts, often with a blank line between them: **Arrange** (build the world), **Act** (do one thing), **Assert** (check what should now be true). Its name says what should happen: `test_a_refused_issue_saves_nothing`, not `test_issue_2`.

### 1.4 Tables of cases, and boundaries

`@pytest.mark.parametrize` runs one test function once per row of a table. Each row is reported as its own test:

```python
@pytest.mark.parametrize("text, cents", [
    ("4.35", 435),
    ("$4.35", 435),
    ("1,234.56", 123456),
    ("", 0),
], ids=["plain", "dollar-sign", "thousands", "blank"])
def test_parse_money_accepts(text, cents):
    assert parse_money(text) == cents
```

Bugs gather at **limits**. For every rule with a number in it, test **on** the line and **one step past** it:

| Rule                                   | Test                                                    |
| -------------------------------------- | ------------------------------------------------------- |
| An item is low at its reorder level    | quantity 4 (low) and 5 (not low), with reorder level 4  |
| Booking opens 7 days before the class  | exactly 7 days before (open) and 7 days and 1 minute (not yet) |
| Cancel up to 2 hours before            | exactly 2 hours before (fine) and 1 h 59 min (too late) |

And try the **strange** inputs: blank, spaces, negative, zero, huge, the wrong type, other alphabets, `NaN`. They cost one line each.

### 1.5 Fixtures: a fresh world for every test

Tests must not depend on each other. If test 5 passes only because test 4 left an item behind, then running test 5 alone (or in a different order) fails, and nobody can tell why. A **fixture** builds what a test needs, **fresh for each test**:

```python
# tests/conftest.py: pytest shares the fixtures in this file with every test file next to it
@pytest.fixture
def service(repo, clock):
    return InventoryService(repo, clock=clock)

def test_receiving_adds_stock(service, arduino):     # pytest builds the arguments by name
    ...
```

Fixtures can use other fixtures (`service` uses `repo` and `clock`). A fixture that needs **clean-up** `yield`s its value; the code after `yield` runs when the test is over, even if it failed:

```python
@pytest.fixture(params=["memory", "sqlite"])
def any_repo(request, tmp_path):
    repo = MemoryRepository() if request.param == "memory" else SqliteRepository(tmp_path / "test.db")
    yield repo
    repo.close()
```

That fixture has **params**, so every test that uses it runs twice, once per storage. That's a **contract test**: one set of tests that every implementation of `Repository` must pass (Example 04).

pytest has built-in fixtures too:

| Fixture        | What it gives the test                                                        |
| -------------- | ----------------------------------------------------------------------------- |
| `tmp_path`     | A new empty folder (a `Path`), different for every test                       |
| `monkeypatch`  | `monkeypatch.setenv("INVENTORY_STORAGE", "memory")`, `setattr(...)`: changes undone after the test |
| `capsys`       | What the test printed                                                         |
| `caplog`       | What the test logged                                                          |

### 1.6 Fakes: control what the test can't

Three things make tests slow or unreliable: **time** ("is it overdue?" depends on today), **storage** (files left behind), and **the network** (slow, changing, sometimes down). Module 15 passed all three in from outside (dependency injection). Now that pays off: a test passes in a **fake**.

| Real thing                  | Fake in the tests                                         | Example |
| --------------------------- | --------------------------------------------------------- | ------- |
| `datetime.now`              | `FakeClock`: stands at 17 Dec 2026 12:00 until told to move: `clock.advance(hours=2)` | 03, exercise |
| `SqliteRepository(path)`    | `MemoryRepository()`, or SQLite in `tmp_path`             | 03, 04  |
| The supplier's web server   | `httpx.MockTransport(server)`: every request goes to a function you wrote | 07 |
| `asyncio.sleep` between retries | `fake_sleep`: writes the delay down and returns at once | 07 |

A fake is a small, simple, **working** version of the real thing. (You'll also hear *stub*: returns fixed answers; *spy*: records how it was called; *mock*: a general name for all of them. Module 15's Example 05 used spies.) Prefer fakes you can read over clever mocking libraries: if a test needs ten lines of mocking, the code under test probably needs a parameter instead.

### 1.7 Async tests

`async def` code needs an event loop. The **pytest-asyncio** plugin provides one: with `asyncio_mode = auto` in `pytest.ini`, every `async def test_...` and `async` fixture just works:

```python
async def test_two_server_errors_then_success(client_for, waits):
    server = FakeServer(status(503), status(503), ok())

    quote = await client_for(server).quote("ELC-101")

    assert quote.price_cents == 2450
    assert waits == [0.5, 1.0]          # backed off twice; the test took 2 ms, not 1.5 s
```

Never make a test **wait** for real time to pass. Pass in the clock or the sleep, and move it yourself.

### 1.8 Screen tests, with no window

`examples/apptest.py` (a course helper) starts your app the way `flet run` would, but plugs in a **pretend client** instead of a window. Your components, hooks, Router, dialogs and SnackBars all run for real. A test then acts like a user:

```python
async def test_issuing_too_many_shows_the_error(app):
    await app.tap(text="Arduino Uno")                              # open the item
    await app.tap(text="Issue")                                    # open the dialog
    await app.enter_text("50", label="How many are going out?")
    await app.tap(text="Issue", within=app.dialog)                 # the dialog's button, not the screen's

    assert app.error_under("How many are going out?") == "Only 8 in stock"
```

| Find by                         | When                                                         |
| ------------------------------- | ------------------------------------------------------------ |
| `text=`, `containing=`          | What's written on it: the way a user finds it                |
| `label=`, `tooltip=`, `icon=`   | Fields, icon buttons                                         |
| `key=`                          | Nothing readable (a search box, a card): give the control `key="search"` in your app |
| `within=`                       | Two buttons both say "Issue": look only inside the dialog, or one card |

Every action waits until the app stops sending changes, so there's no `sleep()` in a screen test. If a handler **raises**, Flet catches the exception (a real window shows a red *Error running app* screen) and AppTester turns it back into a test failure that shows the app's traceback. A crash can't pass quietly.

What it **can't** tell you: anything about how the screen **looks**. Colours, sizes, overlap, text cut off: the pretend client draws nothing. It also uses parts of Flet that aren't documented (`Session`, `Connection`), so a future Flet version may need a change to `apptest.py`. It's written for Flet 1.1.

### 1.9 Flet's own integration tests: `flet test`

Flet has an official way to test the **real** app, drawn by Flutter on a real desktop, phone or emulator: [`flet test`](https://docs.flet.dev/cli/flet-test/). It builds a test version of your app (like `flet build` in Module 19) and runs the pytest files in `tests/`, each with a `flet_app` fixture:

```python
# tests/test_app.py, run with:  flet test          (or: flet test android, flet test ios)
async def test_issue_too_many(flet_app):
    tester = flet_app.tester
    await tester.tap(await tester.find_by_text("Arduino Uno"))
    await tester.pump_and_settle()                          # wait for animations and changes
    await tester.tap(await tester.find_by_text("Issue"))
    await tester.pump_and_settle()
    assert (await tester.find_by_text_containing("in stock")).count >= 1
```

It can also take **screenshots** and compare them with saved "golden" ones (`flet test -u` saves new goldens), so it *does* notice when something looks different.

The cost: it needs the same tools as `flet build` (the Flutter SDK, which it downloads the first time, plus Xcode for macOS and iOS, Visual Studio for Windows, or the Android SDK), and every run starts by building, which takes minutes, not seconds. Use the fast tests for every change, and `flet test` for a few important journeys before a release. See [Flet: Integration testing](https://docs.flet.dev/getting-started/integration-testing/).

### 1.10 Debugging: finding out what went wrong

A failing test tells you **that** something is wrong. Finding **why** is debugging. Four tools, from quickest to most powerful:

**1. Read the traceback, bottom up.** The last line is the error; the lines above it are the calls that led there, most recent last. Find the **last line that is in your own code**: that's usually where to look. When a Flet handler crashes, the window shows *Error running app* and the terminal shows the whole traceback:

```text
Unhandled error in 'on_click' handler
Traceback (most recent call last):
  File ".../flet/messaging/session.py", line 488, in dispatch_event        Flet's code: skip
  File ".../flet/controls/base_control.py", line 524, in _trigger_event
  File "exercise/gym_app.py", line 64, in <lambda>
    action = ft.FilledButton(label, on_click=lambda e: on_book(gym_class))
  File "exercise/gym_app.py", line 95, in book                             ← yours: look here
    service.book(gym_class.id, member)
  File "exercise/gym/service.py", line 112, in book
    raise BookingClosed("This class has already started")
gym.errors.BookingClosed: This class has already started                   ← what happened
```

**2. Logging.** `print()` is fine for a quick look, but you delete it again, and it can't be turned up or down. `logging` stays in the code and stays quiet until you ask (Example 08):

```python
log = logging.getLogger(__name__)                 # at the top of each module: "inventory.service"
log.info("refused: issue %d of %s, only %d in stock", quantity, item.sku, item.quantity)
log.debug("command done, %d items listed", len(self.items))
```

Only the app's entry point decides what's shown (`logging.basicConfig(...)`). `flet run -v` also turns on Flet's own logging.

**3. Pause the app: `breakpoint()`.** Put `breakpoint()` on a line, start the app with `python app.py` (not `flet run`, so the debugger can read your keyboard), and do whatever reaches that line. The app freezes there, and the terminal shows `(Pdb)`:

| Type      | It does                                        |
| --------- | ---------------------------------------------- |
| `p tip`   | Print a variable (or any expression)           |
| `pp vars()` | Print every local variable                   |
| `l`       | Show the code around this line                 |
| `n`       | Run the next line                              |
| `s`       | Step **into** the function on this line        |
| `w`       | Where am I? (the traceback so far)             |
| `c`       | Continue running                               |
| `q`       | Quit                                           |

The window won't respond while it's paused: that's normal. `python -m pytest --pdb` does the same at the moment a test fails.

**4. The VS Code debugger.** Click left of a line number to set a red-dot breakpoint, open the app's file, and choose **Run ▸ Start Debugging ▸ Python Debugger: Python File**. When it stops, every variable is in the side panel, and you can step with the buttons at the top. Same idea as `breakpoint()`, with a mouse.

**The rule: a bug report becomes a test first.** Write a test that does what the user did and checks what *should* happen. Run it: it must **fail** (if it passes, it isn't testing the bug). Then fix the code, and run it again. The test stays, so the bug can't come back.

### 1.11 Known bugs: `xfail(strict=True)`

Sometimes you find a bug you can't fix today. Don't leave the test red (everyone learns to ignore red), and don't delete it. Mark it:

```python
@pytest.mark.xfail(strict=True, reason="BUG 3: the remainder cents are dropped")
def test_the_shares_add_up_to_the_total(): ...
```

pytest reports it as **xfailed** (`x`): expected to fail, not a red failure. When someone fixes the bug, the test passes, and `strict=True` turns that into a **failure** (`XPASS(strict)`) that says: delete the mark now. Without `strict`, a fixed bug would pass quietly, and the mark would hide it the next time it broke. `raises=ZeroDivisionError` says exactly **how** it fails today; failing some other way is a real failure.

### 1.12 Coverage, and testing the tests

**Coverage** measures which lines of your code ran during the tests:

```bash
cd examples
python -m coverage run -m pytest           # run the tests, recording every line
python -m coverage report                  # a table: % covered, and the missing line numbers
python -m coverage html                    # htmlcov/index.html: every line, green or red
```

```text
Name                         Stmts   Miss Branch BrPart  Cover   Missing
inventory/forms.py              47      0     14      0   100%
inventory/models.py             61      5     16      5    87%   84, 88, 90, 92, 99
inventory/ui/screens.py         79      5      8      0    94%   107-108, 143-144, 174
TOTAL                          627     18     92      9    96%
```

The **Missing** column is the useful part. `screens.py` lines 107–108 are `change_edit`: no screen test **edits** an item. That's a real gap, found in a second. Lines 84–92 of `models.py` are the "too long" and "can't be negative" checks: no test tries a 100-letter name or a negative reorder level.

But coverage only says a line **ran**, not that a test **checked** what it did. A test with no `assert` can reach 100% and catch nothing. So how do you test the tests? Break the code on purpose, and see whether a test notices. That's **mutation testing**: make a small change (a **mutant**), such as `<` to `<=` or `7` to `8`, run the tests, and hope they fail. If they pass, the mutant **survived**, and no test looks at that rule closely enough. The exercise's grader does exactly this, with 12 mutants. (Tools such as [mutmut](https://mutmut.readthedocs.io/) make thousands automatically.)

### 1.13 Running the tests automatically

Tests that nobody runs find nothing. Run them before every commit (`python -m pytest -q`: three seconds). On a team, **continuous integration** (CI) runs them on a server for every push, and shows a red ✗ on a change that breaks them. With GitHub Actions, a file in `.github/workflows/` at the top of the repository:

```yaml
name: tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -r requirements.txt
      - run: python -m pytest -q
        working-directory: 18-Testing-and-Debugging/examples
```

The headless tests (everything in this module except `flet test`) need no screen, so they run on a CI server as they are.

### 1.14 New tools in this module

| Tool                                                              | What it's for                                                      |
| ----------------------------------------------------------------- | ------------------------------------------------------------------ |
| `pytest`, `assert`, `-k`, `-x`, `-v`, `-s`, `--lf`, `--pdb`        | Write and run tests                                                |
| `@pytest.mark.parametrize(..., ids=...)`                          | One test, a table of cases                                         |
| `@pytest.fixture`, `conftest.py`, `yield`, `params=`              | A fresh world for every test; clean-up; contract tests             |
| `tmp_path`, `monkeypatch`, `capsys`, `caplog`                     | pytest's built-in fixtures                                         |
| `pytest.raises(Error, match="...")`                               | Check that code refuses, and says why                              |
| `@pytest.mark.skip`, `xfail(strict=True, raises=...)`            | Not now; a known bug                                               |
| `pytest-asyncio` (`asyncio_mode = auto`)                          | `async def` tests and fixtures                                     |
| `httpx.MockTransport(handler)`                                    | A pretend web server                                               |
| `AppTester`: `start`, `tap`, `enter_text`, `choose`, `back`, `find`, `exists`, `texts`, `snack`, `dialog`, `error_under` | This module's `apptest.py` |
| `flet test`, `flet_app.tester`                                    | Flet's integration tests on a real device                          |
| `logging.getLogger(__name__)`, `basicConfig`, `flet run -v`        | Logging                                                            |
| `breakpoint()`, `pdb`, the VS Code debugger                       | Pause and look inside                                              |
| `coverage run -m pytest`, `coverage report`, `coverage html`      | Which lines ran                                                    |

---

## 2. The examples

All the examples test **one app**: the inventory manager from Module 15, copied into `examples/inventory/` with three small additions (logging lines, a `key` on the search box, and `supplier.py`, an async price client).

| #   | File                                                                       | Topic                                                                  |
| --- | -------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| —   | [`examples/inventory_app.py`](examples/inventory_app.py)                   | The app under test (`flet run examples/inventory_app.py`)              |
| —   | [`examples/inventory/`](examples/inventory/)                               | Its layers: models, forms, service, repositories, state, ui, supplier  |
| —   | [`examples/apptest.py`](examples/apptest.py)                               | `AppTester`: run an app inside a test, with no window                  |
| —   | [`examples/pytest.ini`](examples/pytest.ini), [`tests/conftest.py`](examples/tests/conftest.py) | pytest's settings; the shared fixtures (`clock`, `service`, `stocked`...) |
| 01  | [`tests/test_01_first_tests.py`](examples/tests/test_01_first_tests.py)    | Tests, `assert`, reading a failure                                     |
| 02  | [`tests/test_02_parametrize.py`](examples/tests/test_02_parametrize.py)    | Tables of cases: the tests that found the `forms.py` bugs              |
| 03  | [`tests/test_03_fixtures.py`](examples/tests/test_03_fixtures.py)          | Fixtures, a fake clock, Arrange-Act-Assert on the service              |
| 04  | [`tests/test_04_repositories.py`](examples/tests/test_04_repositories.py)  | Contract tests for both repositories; `tmp_path`; `monkeypatch`        |
| 05  | [`tests/test_05_view_model.py`](examples/tests/test_05_view_model.py)      | The view model: `Outcome`, errors per field                            |
| 06  | [`tests/test_06_screens.py`](examples/tests/test_06_screens.py)            | Screen tests: tap, type, dialogs, SnackBars, the back arrow            |
| 07  | [`tests/test_07_async_network.py`](examples/tests/test_07_async_network.py) | Async tests; `MockTransport`; retries without waiting                 |
| 08  | [`examples/08_logging.py`](examples/08_logging.py)                         | The inventory app, logging what it does                                |
| 09  | [`examples/09_bug_hunt.py`](examples/09_bug_hunt.py) + [`tests/test_09_bug_hunt.py`](examples/tests/test_09_bug_hunt.py) | A bill splitter with four planted bugs, and `xfail(strict=True)` |

Run everything from the module folder:

```bash
python -m pytest examples              # 125 passed, 1 skipped, 11 xfailed (about 3 seconds)
```

---

### Example 01: First tests

- Run `python -m pytest examples/tests/test_01_first_tests.py -v`. Count the tests, and find the one marked `skipped`.
- Delete the `@pytest.mark.skip` line above `test_this_one_fails_on_purpose` and run again. Read the failure from the bottom: what values were compared? Put the line back.
- Change `quantity=4` to `quantity=3` in the first test. Does it still pass? Should it? What does that tell you about testing **on** the line?

### Example 02: Tables of cases

- Read the docstring: these tables found three bugs in Module 15. Run the file with `-v` and find the rows called `superscript-two` and `arabic-indic`.
- In `inventory/forms.py`, change `if not (text.isascii() and text.isdigit()):` back to `if not text.isdigit():`. Run the tests. Which rows fail, and **how** (a wrong answer, or a crash)? Undo it.
- Add a row of your own to `test_parse_money_refuses`: something strange that should be refused. Did the code already refuse it?

### Example 03: Fixtures and a fake clock

- Open `tests/conftest.py`. Which fixtures does `stocked` depend on, all the way down?
- `test_every_change_is_in_the_history_newest_first` expects the times `["14:05", "12:05", "12:00"]`. Where do those times come from? What would happen with `datetime.now`?
- `test_the_fixtures_are_fresh_for_every_test` checks that the item another test added is gone. Run the whole file, then only that test (`-k fresh`). Why is the result the same both ways?

### Example 04: Contract tests for repositories

- Run with `-v`: every contract test runs twice, `[memory]` and `[sqlite]`. Where does that come from?
- Where does the SQLite file go? (Print `tmp_path` in a test and run with `-s`.) What happens to it after the test?
- Read the test that makes the database read-only. Why test that a `StorageError` is raised **with** the SQLite error as its cause?

### Example 05: The view model

- These tests never start Flet, yet they test what the screens will show. Which test checks that a create form reports **every** problem at once?
- `test_a_bug_is_not_hidden_as_a_message`: why should a `ZeroDivisionError` crash, while an `InsufficientStock` becomes an `Outcome`?

### Example 06: Screen tests

- Read the `app` fixture: the real `App`, on the `state` fixture. Run the file with `-v`.
- In `inventory/ui/dialogs.py` or `screens.py`, break something a user would notice (the SnackBar's words, or the error shown under the field). Run the tests. Does a test catch it, and does its message help you find it?
- In a handler in `screens.py`, add `1 / 0`. Run the tests. What does the failure show you?
- Coverage says no test **edits** an item (1.12). Write that test: open Arduino Uno, tap **Edit** (`tooltip="Edit"`), change the name, save, and check the new name is on the screen.
- The last test checks `summary_card` with no app at all. Why is that the cheapest kind of screen test?

### Example 07: Async and the network

- Read `FakeServer`. It answers from a script and remembers each request. Which test checks what was **asked**, not only what came back?
- `test_two_server_errors_then_success` waits 0.5 s and then 1 s, yet the file runs in about 0.1 s. How?
- Read the docstring about `NaN`. Then look at the fix in `supplier.py` (`is_finite()`). Remove it, run the tests, and read the traceback.

### Example 08: Logging

- Run `flet run examples/08_logging.py`. Issue too many Arduinos, then issue 3. Read the terminal.
- Run it with `LOG_LEVEL=DEBUG` and do the same. Which new lines appear, and which logger wrote them?
- Run it with `LOG_FILE=inventory.log`, then open the file.
- Why does only `08_logging.py` call `logging.basicConfig`, and not `inventory/service.py`?

### Example 09: Bug hunt

`09_bug_hunt.py` is a bill splitter with **four planted bugs**, and `tests/test_09_bug_hunt.py` already describes the right behaviour, with each bug's tests marked `xfail(strict=True)`.

```bash
flet run examples/09_bug_hunt.py
python -m pytest examples/tests/test_09_bug_hunt.py -v
```

| Bug | The symptom                                     | Find it with                                    |
| --- | ----------------------------------------------- | ----------------------------------------------- |
| 1   | Type a total, then tap "−" until it crashes      | The traceback, bottom up                         |
| 2   | A $4.35 coffee is $4.34                          | The parametrize table; try `4.35 * 100` in Python |
| 3   | $100 split three ways adds up to $99.99          | A test of a **rule**: the shares add up to the total |
| 4   | Type $100, tap 20%: the total says $115.00       | The screen test, then `breakpoint()` in `on_tip`: what is `tip`? |

Fix one bug at a time. After each fix, its tests show `XPASS(strict)`: delete those marks. When no marks are left, you're done. (Bug 4 has a lesson in it: what should be kept in state, and what should be worked out during render?)

---

## 3. Common mistakes

| Symptom                                                          | Cause                                                              | Fix                                                                     |
| ---------------------------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| `ModuleNotFoundError: No module named 'inventory'`               | pytest can't see the package                                       | `pythonpath = .` in `pytest.ini`; run `python -m pytest` from the right folder |
| pytest finds no tests ("collected 0 items")                      | The file or function name doesn't start with `test_`              | `test_something.py`, `def test_something():`                           |
| A test passes alone but fails with the others (or the other way round) | Tests share something: a module-level list, a file, a database | Build it in a fixture, fresh for each test; files in `tmp_path`         |
| A test passes today and fails tomorrow (or after 6 pm)          | It uses the real clock                                             | Pass a `FakeClock` in                                                   |
| Every `async def` test fails: "async def functions are not natively supported" | pytest-asyncio isn't installed (or no `asyncio_mode = auto`) | `pip install pytest-asyncio`; set the mode in `pytest.ini` |
| `RuntimeWarning: coroutine ... was never awaited`                | A missing `await`                                                  | `await app.tap(...)`, `await client.quote(...)`                         |
| `assert 0.1 + 0.2 == 0.3` fails                                  | Floats aren't exact                                                | Keep money in whole cents; `pytest.approx` for real measurements        |
| `print()` shows nothing                                          | pytest captures output                                             | `-s`, or read it in the failure report                                  |
| A test with no `assert` "passes"                                 | It only checks that nothing crashed                                | Assert what should now be true                                          |
| `pytest.raises(Exception)` passes for the wrong reason           | Any error counts, even a typo's `NameError`                       | The exact error class, and `match=` on the message                      |
| `expected 1 control with text='Issue', found 2`                  | The screen and the dialog both have one                            | `within=app.dialog`, or a `key`                                         |
| A screen test fails with "The app crashed"                       | A handler raised; a real window shows *Error running app*          | Read the traceback in the failure; fix the handler                      |
| A fixed bug's test is still marked `xfail` and nobody noticed    | `xfail` without `strict=True`                                      | Always `strict=True`                                                    |
| The tests mock so much that they pass while the app is broken    | Testing the mocks, not the code                                    | Fakes that work (a memory repository); keep a few whole-app screen tests |
| `breakpoint()` never stops, or the terminal ignores what you type | Started with `flet run`, or the line never runs                    | `python app.py`; check the line is reached (a log line)                 |
| 100% coverage, and bugs anyway                                   | Coverage counts lines that **ran**, not checks                     | Assert outcomes; test boundaries; try mutants                           |

---

## 4. Exercise: Gym class bookings

**Goal:** a small gym's booking app is **finished**, and nobody trusts it. You'll write the tests that prove its rules work, and then reproduce and fix three bugs that members reported.

```text
  ┌──────────────────────────────┐
  │ Classes                      │
  │ ┌ Your name ───────────────┐ │
  │ │ Ana                      │ │
  │ └──────────────────────────┘ │
  │ 1 of 3 classes booked        │
  │ ┌──────────────────────────┐ │
  │ │ Spin                     │ │
  │ │ Fri 18 Dec 08:50 · 45 min│ │
  │ │ 5 of 12 spots left [Book]│ │   ← has started: tap Book and...
  │ ├──────────────────────────┤ │
  │ │ HIIT                     │ │
  │ │ Fri 18 Dec 17:00 · 30 min│ │
  │ │ Full · 1 waiting [Join..]│ │   ← join the waitlist and...
  │ ├──────────────────────────┤ │
  │ │ Pilates    You're booked │ │
  │ │ Sat 19 Dec 09:00 · 50 min│ │
  │ │ 5 of 8 spots left [Cancel]│ │
  │ └──────────────────────────┘ │
  └──────────────────────────────┘
```

```text
exercise/
├── gym/                  the rules: FINISHED, believed correct. Read it; don't change it.
│   ├── models.py         GymClass, Booking, same_member(), when()
│   ├── repository.py     MemoryRepository
│   ├── service.py        GymService: every rule, listed in its docstring
│   └── sample.py         a day of classes around "now"
├── gym_app.py            the app: three reported bugs live here
├── apptest.py            the screen-test helper from the examples
├── pytest.ini
├── grade.py              checks your work (below)
└── tests/
    ├── conftest.py       clock (Fri 18 Dec 2026 09:00), service, add_class
    ├── test_gym.py       Part A: 3 example tests and a TODO list
    └── test_gym_app.py   Part B: the app fixture, 1 example, the 3 bug reports
```

```bash
cd exercise
flet run gym_app.py          # try it
python -m pytest             # your tests
python grade.py              # the grader (about 20 seconds)
```

### Part A: Test the rules

The rules are in `gym/service.py`'s docstring: booking opens 7 days before and closes at the start; no booking the same class twice (names ignore case); a full class puts you on the waitlist; at most 3 upcoming **booked** classes (waitlist places and started classes don't count); a booked place can be cancelled up to 2 hours before, a waitlist place any time before the start; when a place is cancelled, the **first** person on the waitlist gets it.

Write tests in `tests/test_gym.py` until every rule is proved. The TODO list there (A1 to A6) is a guide. Use the fixtures:

```python
def test_booking_opens_exactly_7_days_before(service, add_class, clock):
    late = add_class(days=7, minutes=1)            # starts 7 days and 1 minute after NOW
    with pytest.raises(BookingClosed, match="Booking opens"):
        service.book(late.id, "Ana")
    clock.advance(minutes=1)                       # now it's exactly 7 days before
    ...
```

The grader's **Step 2** makes 12 broken copies of the `gym` package (mutants: one rule broken in each) and runs your tests on every copy. Your tests must notice at least **10** of the 12. When one survives, the grader tells you which rule it broke; write the test that would have caught it. Test **on** every line and one step past it (1.4).

### Part B: Three bug reports

Members wrote in about `gym_app.py`:

> **B1** "I booked yoga, then cancelled it. The SnackBar said *Cancelled Yoga*, but the card still says I'm booked and still shows 3 spots left."
>
> **B2** "I tapped **Join waitlist** on HIIT and it said *Booked HIIT*. I turned up and I wasn't on the list! It should tell me I'm on the waitlist, and which place I am."
>
> **B3** "I tapped **Book** on the spin class (it had already started) and the whole app turned into a red error screen."

For each report, in order:

1. **Reproduce it** with a screen test in `tests/test_gym_app.py`: do what the member did, and assert what **should** happen. Each card has `key="class-<id>"`: `app.find(key="class-yoga")`.
2. **Run it, and watch it fail.** If it passes, it isn't testing the bug.
3. **Find the cause.** Read the traceback (B3); set a `breakpoint()` in the handler; compare `book()` with `cancel()`.
4. **Fix `gym_app.py`**, and run the test again.

The grader's **Step 3** runs your screen tests against the *original* `gym_app.py`, where at least 3 must fail (proof that they test the bugs), and **Step 4** runs its own checks on your fixed app. For B3, try booking Boxing (not open yet), and booking with no name, too: they're the same bug.

### What to submit

1. The `exercise/` folder: your tests in `tests/`, your fixed `gym_app.py`, and `gym/` unchanged
2. The output of `python grade.py`: all four steps OK
3. A screenshot of the app after joining the HIIT waitlist (B2 fixed)
4. Short answers:
   - **a.** Pick one mutant your tests caught only after you added a test. What was the test, and why didn't your earlier tests catch it?
   - **b.** What caused B1? Why did the card come right again when you typed in the name field?
   - **c.** B3 was one line. Why was it not caught by trying the app by hand during development? What kind of test would have caught it before it shipped?
   - **d.** Your coverage of `gym/service.py` (the grader prints it). Which lines, if any, are missing, and do they matter?

### Grading checklist

- [ ] `python grade.py` Step 1: every test passes on the real code
- [ ] Step 2: at least 10 of 12 mutants caught
- [ ] Tests are named for what should happen, and use Arrange-Act-Assert
- [ ] Boundaries tested on the line and one step past it (7 days, 2 hours, capacity, 3 classes)
- [ ] At least one `parametrize` table, and refusals checked with `pytest.raises(..., match=...)`
- [ ] Step 3: three screen tests that fail on the original app
- [ ] Step 4: the three bugs fixed, and nothing else broken
- [ ] Written answers

**Stretch (optional):**
- **All 12:** catch every mutant, then invent a 13th of your own that your tests *don't* catch, and add the test that does.
- **A cancelled booking's promotion:** when Ana cancels and Ben moves up from the waitlist, show "Ben got your place" in the SnackBar. Test it first.
- **The limit and the waitlist:** what should happen when someone on the waitlist moves up but already has 3 classes booked? Decide, write the test (it will fail), and change the service.
- **Logging:** log every booking and cancellation, and test it with the `caplog` fixture.

---

## 5. Review questions

1. Name three things automated tests find that trying the app by hand usually doesn't. Name two things they can't tell you.
2. Why should most tests be in the lower layers? What is a screen test still good for?
3. What are the three parts of a test? Why does a test's name matter?
4. What does `parametrize` do? Why test "on the line and one step past it"?
5. Why must tests not depend on each other? How do fixtures help?
6. What does a fixture's `yield` do? What runs after it, and when?
7. What is a contract test, and how does a parametrized fixture make one?
8. Why does a test pass a fake clock in, instead of using `datetime.now`?
9. How does `httpx.MockTransport` let a test check retries without a server and without waiting?
10. What does AppTester do when a handler raises an exception? Why does that matter?
11. What can `flet test` check that this module's screen tests can't? What does it cost?
12. A traceback is 30 lines long. Where do you start reading, and which line do you look at first?
13. Why log instead of print? Who should call `logging.basicConfig`?
14. A user reports a bug. What are the four steps before it's fixed, and why write the test before the fix?
15. What does `xfail(strict=True)` do when the bug is fixed? Why is `strict` important?
16. What does 96% coverage tell you, and what doesn't it? How do mutants test the tests?

---

## 6. Key terms

| Term                       | Meaning                                                                                       |
| -------------------------- | --------------------------------------------------------------------------------------------- |
| **Automated test**         | Code that runs your code and checks the result, the same way every time                       |
| **Unit test**              | A test of one small piece (a function, a class), alone                                        |
| **Integration test**       | A test of several pieces working together (the service with SQLite; the whole app)           |
| **Regression**             | A bug that comes back after it was fixed                                                      |
| **Assertion**              | A statement of what must be true: `assert item.is_low`                                        |
| **Arrange-Act-Assert**     | Build the world, do one thing, check the result                                               |
| **Boundary**               | The edge of a rule (exactly 7 days); where bugs gather                                        |
| **Parametrize**            | Run one test once per row of a table of cases                                                 |
| **Fixture**                | A function that builds what a test needs, fresh for each test                                 |
| **Contract test**          | One set of tests that every implementation of an interface must pass                          |
| **Test double**            | Anything standing in for the real thing in a test                                             |
| **Fake**                   | A small working version of the real thing (a memory repository, a fake clock)                 |
| **Stub**                   | A stand-in that gives fixed answers                                                           |
| **Spy**                    | A stand-in that records how it was called                                                     |
| **Mock**                   | A general word for test doubles, especially ones made by a library                            |
| **Flaky test**             | A test that sometimes passes and sometimes fails, with no change to the code                  |
| **Headless**               | Running with no window                                                                        |
| **Golden screenshot**      | A saved picture a new screenshot is compared with                                             |
| **Traceback**              | The list of calls that led to an error, most recent last                                      |
| **Log level**              | How important a log line is: DEBUG, INFO, WARNING, ERROR, CRITICAL                            |
| **Breakpoint**             | A place where the program stops so you can look inside                                        |
| **Debugger**               | A tool for pausing a program, looking at its variables and running it line by line            |
| **xfail**                  | "Expected to fail": a test for a known bug                                                    |
| **Coverage**               | Which lines (and branches) of the code ran during the tests                                   |
| **Mutant**                 | A copy of the code with one small deliberate bug                                              |
| **Mutation testing**       | Checking that the tests fail on mutants                                                       |
| **Continuous integration** | A server that runs the tests on every change                                                  |

---

## 7. Completion checklist

- [ ] Ran the whole example suite, and made Example 01 fail on purpose
- [ ] Broke `forms.py` the old way and watched Example 02 catch it
- [ ] Found where the fake clock's times come from in Example 03, and the SQLite file in Example 04
- [ ] Broke a screen and a handler, and read Example 06's failures; wrote the edit-an-item test
- [ ] Removed the `NaN` fix in Example 07 and read the traceback
- [ ] Ran Example 08 at INFO and DEBUG, and into a file
- [ ] Fixed all four bugs in Example 09 and deleted every `xfail` mark
- [ ] Ran coverage on the examples and found the missing lines
- [ ] Exercise submitted

**Next:** [Module 19: Building and Deployment](../T19-Building-and-Deployment/). Your app works, and now you can prove it. Next: turn it into a standalone app that installs on a phone, without Python or `flet run`.

## References

- [pytest: Get started](https://docs.pytest.org/en/stable/getting-started.html)
- [pytest: How to parametrize](https://docs.pytest.org/en/stable/how-to/parametrize.html)
- [pytest: Fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html)
- [pytest: Built-in fixtures](https://docs.pytest.org/en/stable/reference/fixtures.html)
- [pytest: Skip and xfail](https://docs.pytest.org/en/stable/how-to/skipping.html)
- [pytest-asyncio](https://pytest-asyncio.readthedocs.io/en/stable/)
- [HTTPX: Transports (MockTransport)](https://www.python-httpx.org/advanced/transports/)
- [Flet: Integration testing](https://docs.flet.dev/getting-started/integration-testing/)
- [Flet: flet test](https://docs.flet.dev/cli/flet-test/)
- [Python: logging HOWTO](https://docs.python.org/3/howto/logging.html)
- [Python: pdb, the Python debugger](https://docs.python.org/3/library/pdb.html)
- [VS Code: Python debugging](https://code.visualstudio.com/docs/python/debugging)
- [Coverage.py](https://coverage.readthedocs.io/)
- [mutmut: mutation testing for Python](https://mutmut.readthedocs.io/)
- [GitHub Actions: Building and testing Python](https://docs.github.com/en/actions/use-cases-and-examples/building-and-testing/building-and-testing-python)
