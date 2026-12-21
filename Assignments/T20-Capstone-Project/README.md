<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T20-Capstone-Project
name: T20-Capstone-Project
title: Capstone Project
description: Design, build, test and ship a complete mobile application of your own.
  Choosing a problem worth solving and a scope that fits four weeks; the ten core
  requirements and the extensions; a proposal, a design and a test plan before the
  code; a walking skeleton on a phone in week 2; building a layer at a time with tests;
  cutting scope without cutting quality; release, documents, screenshots and a five-minute
  demo. Recall, a spaced-repetition flashcard app, is the complete reference; a layered
  starter project and capstone_check.py get yours going.
category: Assignments
date_due:
  month: 5
  day: 3
  year: 2027
  hour: 2359
```

</details>

# Module 20: Capstone Project

<center><img src="./images/progress-20.svg" width="600"></center>

**Practical application:** a complete mobile application, your own: a real problem, designed, built in layers, tested, and installed on a phone as a release. The reference, **Recall** (flashcards with spaced repetition), shows what "complete" means.

> **Time:** 4 weeks, about 10 to 15 hours a week
> **You need:** all of Modules 00 to 19. The ones you'll open most: Module 15 (layers), Module 18 (tests and AppTester) and Module 19 (building and release). The Android toolchain from Module 19 (or another platform you can build for and demo).

---

## Learning objectives

By the end of this module you can:

1. Choose a problem worth solving for a real person, and a scope you can finish in four weeks.
2. Write a one-page proposal and a design (layers, screens and routes, data, rules, errors) before you write code.
3. Build a walking skeleton (every layer, one thin feature, running on a phone) and grow it a feature at a time.
4. Keep the architecture clean as the app grows: rules in the service, SQL in the repository, nothing but drawing in the screens.
5. Test every rule and the main journeys through the screens, and write a test plan for what can only be checked by hand.
6. Handle the states real users meet: empty, loading, offline, wrong input, a failed start.
7. Cut scope when time runs short, without cutting tests or the release.
8. Ship a release: a version and build number, an icon, a log and an About sheet, a CHANGELOG, an app that installs on a phone.
9. Document a project so someone else can run, build and understand it, and demonstrate it in five minutes.

---

## 1. Background

### 1.1 What the capstone is

Every module so far taught one thing with a small app built for it. The capstone is **one app, yours, from the first sketch to an installed release**. Nothing new is taught. What's new is that you decide:

- **what** to build (and, harder, what not to),
- **how** it's put together, and
- **when** it's good enough to give to someone.

It's graded on two kinds of evidence: **software that works** (on a phone, in the demo) and **documents that show how you got there** (the proposal, design, test plan, tests and CHANGELOG). A beautiful app with no tests and a well-tested app that doesn't install both fall short.

### 1.2 Choosing a project

A good capstone:

| Has...                                                     | Because...                                                             |
| ---------------------------------------------------------- | ---------------------------------------------------------------------- |
| **A real person** with a problem (you, a friend, a club)   | You can ask them what's wrong with it. "Users" can't tell you anything |
| **Data the user creates** and keeps                        | That's what makes forms, validation, SQLite and migrations real        |
| **A small core** (3 to 5 things) you can say in a sentence | The core must work by week 3; everything else is extra                 |
| **A reason to be on a phone**                              | Used on the move, offline, with the camera, location, a buzz...        |
| **At least 4 screens**                                     | A list, a detail, a form or a task screen, settings or statistics      |

Some shapes that work, to start you thinking (make it yours: *who* is it for?):

- a tracker: workouts, plant watering, medication, practice minutes, a budget, a reading list;
- a collection: recipes with a shopping list, a field guide (birds, rocks, campus buildings) with photos and locations;
- a helper for a group you're in: a club's events and sign-ups, a team's practice drills, a lab's equipment loans;
- a study tool: Recall is one; a quiz on a course's past exams; a vocabulary builder.

**Too big:** a social network, anything needing accounts and a server you'd have to build and host, a game engine, "like Instagram but...". **Too small:** a single list with add and delete (that's Module 10), a calculator, a wrapper around one web API with no data of its own.

> If your app needs a server, keep the server tiny and **optional**, as Recall's deck library is: the app must still be useful with no network. Ask your instructor before building anything that needs logins.

### 1.3 The core requirements

Every capstone meets all ten. `capstone_check.py` (1.11) checks what a program can; the demo shows the rest.

| #       | Requirement                                                                                                                                                                                                                | From modules   |
| ------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------- |
| **R1**  | **A real problem** for a named kind of person, described in the proposal                                                                                                                                                   | —              |
| **R2**  | **At least 4 screens**, with routes (`ft.Router`), nested so Back goes one level up                                                                                                                                        | 09             |
| **R3**  | **Create, edit and delete** with forms: an error under the field that's wrong, nothing saved until it's right, a confirmation before anything is deleted                                                                   | 06, 11         |
| **R4**  | **Persistence**: SQLite behind a repository, with numbered migrations (`PRAGMA user_version`)                                                                                                                              | 14, 15         |
| **R5**  | **Layers**: models, errors, repository, service, state, ui; no SQL or network code in the screens or the state; `main.py` builds them                                                                                      | 15             |
| **R6**  | **The states real users meet**: empty, loading, error (with a way out), and a screen when the app can't start                                                                                                              | 10, 12, 13, 19 |
| **R7**  | **Responsive and themed**: usable on a phone and in a wide window; light and dark                                                                                                                                          | 07, 08         |
| **R8**  | **At least 25 automated tests**, all passing, including **at least 3 screen tests** with AppTester; a **test plan** for what's checked by hand                                                                             | 18             |
| **R9**  | **A release**: `pyproject.toml` (semantic version, build number, your own `org`, pinned `flet`), an icon and splash, a log file and an About sheet, a CHANGELOG, a **standalone build installed on a phone** (or emulator) | 19             |
| **R10** | **Documents**: README, proposal, design, test plan; at least 4 screenshots; a 5-minute demo                                                                                                                                | 20             |

### 1.4 Extensions: choose at least two

The extensions make the app *yours*. Choose **at least two**, and say which in the proposal.

| Extension                 | Some ideas                                                                      | Module | In Recall                |
| ------------------------- | ------------------------------------------------------------------------------- | ------ | ------------------------ |
| **Networking**            | Download or sync data from a web API or your own small server; retries, offline | 12, 13 | The deck library         |
| **Device**                | Camera or photo picker, location, haptics, sensors, share, notifications        | 16     | A buzz after each answer |
| **Real time**             | Live updates between two devices or users (PubSub, WebSockets)                  | 17     | —                        |
| **Charts and statistics** | Streaks, totals, trends, drawn with containers or a canvas                      | 10, 16 | Statistics               |
| **Import and export**     | CSV or JSON files in and out, backups                                           | 14, 16 | —                        |
| **Settings**              | Preferences that change how the app behaves, stored and migrated                | 07, 14 | Settings                 |
| **Accessibility**         | Screen-reader labels, text scaling, keyboard use, contrast, checked by hand     | 07, 08 | —                        |

Do two well rather than four badly. An extension that half works costs more points than one you didn't start.

### 1.5 The plan: four weeks

| Week  | Build                                                                                                   | Hand in                                                          |
| ----- | ------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------- |
| **1** | Nothing yet. Talk to your user; sketch the screens; list the data and the rules                         | `docs/proposal.md` (get it approved), the first `docs/design.md` |
| **2** | **The walking skeleton** (1.6): every layer, one feature, its tests, **built and installed on a phone** | The repository; a phone screenshot; `capstone_check.py` output   |
| **3** | The core (R2 to R6), a feature at a time, each with its tests (1.7)                                     | The repository; 15+ tests passing                                |
| **4** | Extensions, polish (R6, R7), the release (R9), documents, screenshots; rehearse the demo                | Everything (section 4); the demo                                 |

Two rules keep the plan honest:

- **The app is on a phone from week 2.** Things that work in `flet run` and break in a build (a missing package, a file path, plain `http://`, the keyboard covering a field) are cheap to fix in week 2 and expensive in week 4.
- **The tests pass at the end of every day.** A failing test you'll "fix later" hides the next bug.

### 1.6 The walking skeleton

A **walking skeleton** is the thinnest version of the app that goes through **every layer** and **runs where it will be used**. For Recall it would be: a `Deck` model, a `deck_fields` form, a `create_deck` rule, the repository with migration 1, `RecallState.create_deck`, one screen with a list and a "New deck" dialog, `main.py`, a test at each layer, and an APK on the emulator.

Nothing in it is impressive. What it proves is that the **plumbing** works: the database opens in the phone's data folder, the build includes every module, the tests can reach every layer. Every later feature is the same path again: model → rule → repository → state → screen → test.

The starter (section 4) **is** a walking skeleton (a notes app). You can grow yours from it.

### 1.7 Building it, a layer at a time

For each feature, go from the bottom up, and test as you go (Module 15, 1.2 to 1.7; Module 18):

1. **Model and rule.** What's stored, and what's allowed? Write the rule in the service, and its test (with `MemoryRepository` and a `FakeClock`): the normal case, the edges (empty, too long, a duplicate), the error.
2. **Storage.** If the data is new, a new **migration** (never change an old one: someone's phone has already run it), and a repository contract test that runs on both repositories.
3. **State.** A command on the view model that calls the service and returns an `Outcome` (a message, or an error per field).
4. **Screen.** Reads the state, calls the command, shows the `Outcome`. Nothing else.
5. **Screen test.** One AppTester test for the journey: tap, type, see the result.
6. **On the phone**, every few features, and always before you say a feature is done.

> **Where does this code go?** If it would still be true with no screen (a deck name is at most 40 characters), it's a **rule**: service. If it's about *how* data is kept (a table, a query), it's **storage**: repository. If it's about *what the user sees* (an error under a field, a snack), it's **ui**. If you'd need to change two layers to change one decision, the decision is in the wrong place.

### 1.8 Scope: cutting without cutting quality

You'll run out of time. Everyone does. Plan for it:

- Sort every feature into **must** (the core: R1 to R10 can't be met without it), **should** (your extensions), **could** (nice ideas). Build in that order.
- When the plan slips, cut a **could**, then a **should**, then make a **must** smaller (fewer fields, one list instead of two). Never cut tests, the release or the documents: they're a third of the grade and the cheapest part to finish.
- "Done" means: works on a phone, has tests, handles its empty and error states. A feature that's 80% done is worth less than no feature, because the demo will find the missing 20%.
- Write the cut features in your design's **Decisions** section. Knowing what you left out, and why, is part of the design.

### 1.9 The documents

Each document has a reader and a job:

| Document            | Reader                                   | Job                                                                                                    | When                         |
| ------------------- | ---------------------------------------- | ------------------------------------------------------------------------------------------------------ | ---------------------------- |
| `docs/proposal.md`  | Your instructor, before you start        | The problem, the person, the core and extensions, sketches, risks. One page                            | Week 1                       |
| `docs/design.md`    | You, and anyone who reads your code next | Layers, screens and routes, tables, rules, errors and states, decisions. **What the app IS**           | Week 1, then kept up to date |
| `docs/test-plan.md` | Whoever checks a release                 | What each test file proves; what's checked by hand on a phone, step by step; what isn't tested and why | Week 3-4                     |
| `README.md`         | Someone who finds the project            | What it is (with screenshots), how to run, test and build it, how it's built                           | Week 4                       |
| `CHANGELOG.md`      | Users and testers                        | What changed in each version you gave anyone                                                           | Every release                |

The starter has a template for each, with `TODO` where your words go. `capstone_check.py` fails any document that still has a `TODO` in it. Recall's are filled-in examples: read them before you write yours.

### 1.10 The demo

Five minutes, on a phone (or the emulator, mirrored to the screen):

1. **The problem** (30 seconds): who it's for and what goes wrong for them without it.
2. **A real journey** (2 minutes): what that person would do on a normal day, start to finish. Start from a fresh install or a realistic amount of data, not an empty app and not your test data.
3. **The edges** (1 minute): a wrong input and its error, an empty list, the network off (if you use it), dark mode.
4. **Under the hood** (1 minute): the layers in one picture; run the tests; one decision you'd make differently now.
5. **Questions** (30 seconds and after).

Rehearse it twice, with a timer. Have the build already installed; never build during a demo.

### 1.11 `capstone_check.py`

[`exercise/capstone_check.py`](exercise/capstone_check.py) reads your project and reports **PASS**, **WARN** or **FAIL** for every requirement a program can check: the `pyproject.toml` values, the icon, the layers, no SQL outside the repository, the number of routes, migrations, tests (it runs pytest), the documents and screenshots, and no keystore in the folder.

```bash
python exercise/capstone_check.py examples/recall        # the reference: 0 FAIL
python exercise/capstone_check.py exercise/starter       # the starter: what's still to do
python exercise/capstone_check.py ~/capstone --no-tests  # quick, without pytest
```

It exits with 1 if anything fails, so you can run it before every commit. A **WARN** is a question ("is there really no loading state?"), not an error: answer it or explain it in the design. Passing everything means the app has the parts; it says nothing about whether the parts are good. That's what the rubric and the demo are for.

---

## 2. The example: Recall

[`examples/recall/`](examples/recall/) is a complete capstone, built the way section 1 describes. It's a flashcard app with **spaced repetition**: you write decks of question-and-answer cards (or download ready-made ones), and each day it shows the cards that are due. You say how well you knew each one (Again, Hard, Good, Easy) and it decides when to show it again.

|                              Decks                               |                             Studying                             |                            The library                             |                                  Offline                                   |
| :--------------------------------------------------------------: | :--------------------------------------------------------------: | :----------------------------------------------------------------: | :------------------------------------------------------------------------: |
| <img src="examples/recall/screenshots/01-decks.png" width="170"> | <img src="examples/recall/screenshots/03-study.png" width="170"> | <img src="examples/recall/screenshots/04-library.png" width="170"> | <img src="examples/recall/screenshots/05-library-offline.png" width="170"> |

### 2.1 Run it

From `examples/recall/`:

```bash
pip install -r ../../requirements.txt     # once, from the module folder
python -m pytest                          # 102 tests, about 4 seconds
flet run src/main.py                      # the app: two sample decks on the first start
python server/library_server.py           # the deck library, in another terminal (port 8000)
```

Then **Settings ▸ Library address**: `http://127.0.0.1:8000`, and open **Library**. To try the error states, stop the server and press Refresh, or start it with `--delay 10` (slow) or `--fail-rate 0.5` (half the requests fail; the client retries).

On the Android emulator (Module 19, 1.6):

```bash
flet build apk                            # about 2 minutes once the toolchain is installed
adb install -r build/apk/recall.apk
```

The library address on the emulator is **`http://10.0.2.2:8000`** (the emulator's name for your computer; `127.0.0.1` is the emulator itself). On a real phone, use your computer's address on the same Wi-Fi, and start the server with `--host 0.0.0.0`.

> **Plain `http://` and Android.** A built Android app refuses plain `http://` unless it says otherwise. Recall's `pyproject.toml` sets `usesCleartextTraffic = "true"` under `[tool.flet.android.manifest_application]` **because the course's library server is plain http**. A real server would use `https://`, and that setting would go.

### 2.2 Read it in this order

Recall is about 2,400 lines. Don't read it top to bottom; follow one answer through the layers:

| Step | File                                 | What to notice                                                                                                                                                                        |
| ---- | ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | `docs/proposal.md`, `docs/design.md` | What was planned, and what the app is. The layer picture and the routes table are the map for the rest                                                                                |
| 2    | `src/recall/models.py`               | Frozen dataclasses: `Deck`, `Card`, `Review`, `Settings`. No Flet, no SQL                                                                                                             |
| 3    | `src/recall/scheduler.py`            | The spaced-repetition rule as **pure functions**: a card and a rating in, an interval out. `tests/test_scheduler.py` is a table of cases                                              |
| 4    | `src/recall/service.py`              | `answer()`: finds the card, asks the scheduler, saves the card **and** a review in one call. `study_queue()`: due cards first, then new ones up to the daily limit                    |
| 5    | `src/recall/sqlite_repository.py`    | `record_answer` in one transaction. `MIGRATIONS`: version 2 added the settings table in 1.1.0, and `test_repository.py` proves a 1.0.0 database upgrades and keeps its decks          |
| 6    | `src/recall/state.py`                | `RecallState.answer()`: an *Again* card goes back in the session's queue; a card deleted meanwhile is skipped; `refresh()` after every answer so the counts are right on every screen |
| 7    | `src/recall/ui/screens.py`           | `StudyScreen`: reads `state.session`, calls `reveal` and `answer`, and does nothing else. The haptic buzz only on a phone                                                             |
| 8    | `src/main.py`                        | The composition root: log, config, repository, service, state, `App`. "Recall can't start" if the database can't open                                                                 |
| 9    | `tests/test_screens.py`              | A whole study session through AppTester, and `main()` on a fresh install                                                                                                              |

Then the network path: `library.py` (async httpx, retries with back-off, a sentence for every failure) → `state.load_library` (`loading`, `ready`, `error`) → `LibraryScreen` (a spinner, the list, or "The library isn't available" with **Try again** and **Settings**) → `tests/test_library.py`, whose last test runs the **real server and the real client together**, in memory, with `httpx.ASGITransport`.

### 2.3 Ideas worth taking

- **`Outcome`**: every command returns `Outcome(message, errors)`. The screen shows the message in a snack, or each error under its field. One shape for every form in the app.
- **The Add dialog stays open**: after adding a card it clears and says "3 added. Type the next one, or press Done." Adding ten cards is ten Enters, not thirty taps.
- **Settings in SQLite**, not `SharedPreferences`: one store to back up, migrate and test.
- **The library is optional**: no address, no network, a broken server, and the rest of the app doesn't notice.
- **Sample data on the first start** (`sample.py`), so the first screen someone sees isn't empty, and an empty state for when they delete it all.
- **No answers in the card list**: it would spoil studying. A small decision a user found, written in the design.

### 2.4 Where each module shows up

The last table in [Recall's README](examples/recall/README.md#how-its-built) maps every course module to the code that uses it. Make the same table for your project: if a module you meant to use isn't in it, that's a feature you cut (write it down) or forgot.

---

## 3. Common mistakes

| Symptom                                                            | Cause                                                             | Fix                                                                                         |
| ------------------------------------------------------------------ | ----------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| Week 3 and nothing runs on a phone                                 | The build was left "for the end"                                  | Walking skeleton on a phone in week 2 (1.6)                                                 |
| Everything is 80% done in week 4                                   | Features built side by side, none finished                        | One feature at a time, done = tested + on a phone; cut from the bottom (1.8)                |
| `screens.py` has `sqlite3.connect` or `httpx.get` in it            | The quickest path at 2 a.m.                                       | A repository or client method, called by the service; `capstone_check.py` finds it          |
| A rule changes and three files must change                         | The rule is in the screen (or in two places)                      | Rules in the service; screens only show `Outcome`s                                          |
| The app is fine for you and crashes for a tester after an update   | An old migration was edited, or the table was changed without one | Never edit a migration; add the next one; test the upgrade (Recall's `test_repository.py`)  |
| A screen test can't find a control that's plainly there            | State was changed directly in the test, not through a tap         | `await app.settle()` after changing state directly, before `find`                           |
| `flet run` ignores your `FLET_APP_STORAGE_DATA`                    | `flet run` sets that variable itself (to `src/.flet/...`)         | Your own variable for the database path (Recall: `RECALL_DB`)                               |
| The phone can't reach your server at `localhost`                   | `localhost` on the phone is the phone                             | `10.0.2.2` on the emulator; your computer's Wi-Fi address on a phone, with `--host 0.0.0.0` |
| The network works in `flet run` but not in the APK                 | Android blocks plain `http://`                                    | `https://`; for a course server only, `usesCleartextTraffic` (2.1)                          |
| After stopping `flet run --web`, the port is still busy            | A child process still holds it                                    | Stop what's listening on the port (`lsof -i :8550`), not just the parent                    |
| The demo starts with an empty list and test data ("asdf", "test2") | It was never rehearsed with realistic data                        | Sample data, or a prepared phone; rehearse twice (1.10)                                     |
| `capstone_check.py` passes, the grade is low                       | The checker sees the parts, not whether they're good              | Read the rubric (4.4); show a real person your app                                          |

---

## 4. Exercise: The capstone

Design, build, test and ship your own app, meeting R1 to R10 with at least two extensions.

### 4.1 Start from the starter (or not)

[`exercise/starter/`](exercise/starter/) is a walking skeleton: a working **notes app** with every layer (`src/app/`: models, errors, repository + SQLite with migrations, service, state, ui), two screens, `release.py` (log and About), AppTester, 14 passing tests, a `pyproject.toml` full of `TODO`s, the document templates, and `tools/make_icon.py`.

```bash
cp -R exercise/starter ~/capstone          # your own folder, outside the course
cd ~/capstone
git init && git add . && git commit -m "Starter"
python -m pytest                           # 14 passed
flet run src/main.py
python path/to/exercise/capstone_check.py .   # 12 FAIL: your to-do list
```

Then change the notes into your app: rename `Note` and its rule, add your own models, migrations and screens. Or start from an empty folder and copy only the parts you want (`release.py` and `tests/apptest.py` at least). Either way, you must be able to explain every line you hand in.

### 4.2 Week by week

1. **Week 1.** Fill in `docs/proposal.md` and get it approved. Start `docs/design.md`: the layers, the routes table, the tables, the rules.
2. **Week 2.** The walking skeleton with **your** first feature. Your own `org`, `product` and icon (`python tools/make_icon.py src/assets --text Ab --color "#00897B"`). Build it and install it on a phone or the emulator. Run `capstone_check.py`.
3. **Week 3.** The core, a feature at a time (1.7). 15 tests or more by the end of the week.
4. **Week 4.** Extensions, empty/loading/error states, dark mode, a wide window. Version **1.0.0**, a CHANGELOG entry, the release build. `docs/test-plan.md`, then do every by-hand step in it on the phone. Screenshots, `README.md`. `capstone_check.py`: 0 FAIL. Rehearse the demo.

### 4.3 What to submit

1. Your project folder (or its git repository), **without** `build/`, `dist/`, `.venv/`, your database or your keystore
2. The output of `python capstone_check.py <your project>` (0 FAIL; a sentence for each WARN)
3. The release build you demo, and its version and build number
4. Screenshots in `screenshots/`: at least 4, including one from a phone or emulator and one in dark mode
5. The demo (1.10), live or recorded (5 minutes)
6. A short reflection at the end of `docs/design.md`, under **Looking back**:
   - **a.** Which feature did you cut, and how did you decide?
   - **b.** Which test caught a real bug? What would have happened without it?
   - **c.** One thing that worked in `flet run` and broke on the phone. How did you find it?
   - **d.** If you started again tomorrow, what would you design differently?

### 4.4 Rubric (100 points)

| Points | Area                                      | Full marks when...                                                                                                                                |
| -----: | ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
|     10 | **Problem and design** (R1)               | A real person and problem; the proposal was approved; the design matches the app as built                                                         |
|     20 | **Core features** (R2-R4)                 | Every core feature works on the phone; forms refuse bad input with clear errors; deletes are confirmed; data survives a restart and an update     |
|     10 | **Architecture** (R5)                     | Clean layers; rules in the service; no SQL or HTTP above the repository and client; migrations                                                    |
|     10 | **Real-world states and polish** (R6, R7) | Empty, loading and error states with a way out; usable on a phone and a wide window; light and dark; nothing overlaps or hides under the keyboard |
|     10 | **Extensions** (2+)                       | Two extensions that fully work, including their failures (no network, permission denied)                                                          |
|     15 | **Tests** (R8)                            | 25+ passing tests that test rules (not just that code runs); 3+ screen journeys; a test plan with by-hand steps that were actually done           |
|     10 | **Release** (R9)                          | Installs as a standalone app; your bundle id, version, build number, icon; log and About work; CHANGELOG                                          |
|      5 | **Documents** (R10)                       | A README someone else could follow; screenshots; no TODO left                                                                                     |
|     10 | **Demo and reflection**                   | A real journey in 5 minutes, the edges shown, questions answered; honest answers to 4.3.6                                                         |

### 4.5 Grading checklist

- [ ] Proposal approved in week 1; design kept up to date
- [ ] `capstone_check.py`: 0 FAIL, each WARN explained
- [ ] At least 4 screens with nested routes
- [ ] Create, edit, delete, with field errors and confirmations
- [ ] SQLite with migrations behind a repository; no SQL or HTTP in `ui/` or `state.py`
- [ ] Empty, loading and error states; a can't-start screen
- [ ] Usable on a phone and in a wide window; light and dark
- [ ] 25+ tests passing, 3+ with AppTester; a test plan whose by-hand steps were done on a phone
- [ ] Version 1.0.0 or more, your own `org`, a build number, an icon, a log and About; CHANGELOG
- [ ] Built and installed on a phone or emulator
- [ ] At least two extensions, fully working
- [ ] README, proposal, design, test plan; 4+ screenshots
- [ ] Demo, and the reflection

**Stretch (optional):**
- **A second platform:** build for the web (`flet build web`), iOS or desktop as well, and say in the README what's different there.
- **A user test:** give the APK to two people who aren't in the course, watch them use it without helping, and write what you changed in the CHANGELOG.
- **CI:** a GitHub Actions workflow that runs the tests and `capstone_check.py --no-tests` on every push (Module 18, 1.13).
- **Signed release:** sign it with your own upload key (Module 19, 1.7), and ship 1.0.1 over 1.0.0 with the data intact.
- **Improve the checker:** add a check to `capstone_check.py` that your project needed (a `print(` left in, a permission the code never uses, a screen with no test).

---

## 5. Review questions

1. What makes a problem good for a capstone? Name two signs that a project is too big, and two that it's too small.
2. What's in a proposal, and why is it written before any code?
3. What does a design document describe: the app you planned, or the app you have? Why?
4. What is a walking skeleton? Why should it run on a phone in week 2?
5. In what order do you build a feature through the layers, and where does each test go?
6. A rule: "a deck name can't be used twice". Which layer enforces it, which layer turns it into a message under the field, and which test proves it?
7. Why must you never edit a migration that's already been released? What do you do instead?
8. Your plan has slipped a week. What do you cut first, and what do you never cut?
9. What does "done" mean for a feature?
10. Name the states every screen that loads data must handle. What does Recall show for each?
11. Why can a phone not reach a server at `localhost`? What address does the emulator use for your computer?
12. What does `capstone_check.py` check, and what can't any program check?
13. What goes into a test plan besides the automated tests?
14. Who reads a CHANGELOG, and what goes into each entry?
15. What should a 5-minute demo show, and what should it never do?

---

## 6. Key terms

| Term                      | Meaning                                                                                      |
| ------------------------- | -------------------------------------------------------------------------------------------- |
| **Capstone**              | A final project that uses everything a course taught, in one piece of work                   |
| **Scope**                 | What the project will do, and (as important) what it won't                                   |
| **Core**                  | The few features without which the app doesn't solve its problem                             |
| **Extension**             | A feature beyond the core that makes the app yours (networking, device, charts...)           |
| **Proposal**              | A one-page plan, approved before building: problem, person, core, sketches, risks            |
| **Design document**       | How the app is built: layers, screens and routes, data, rules, errors, decisions             |
| **Test plan**             | What the automated tests prove, and the steps checked by hand before each release            |
| **Walking skeleton**      | The thinnest version of the app that goes through every layer and runs where it will be used |
| **Milestone**             | A point in the schedule with something specific to hand in                                   |
| **Must / should / could** | A way to sort features, so you know what to build first and cut first                        |
| **Definition of done**    | What must be true before a feature (or the project) counts as finished                       |
| **Spaced repetition**     | Showing a fact again just before you'd forget it, at growing intervals (Recall's rule)       |
| **Sample data**           | Data the app adds on the first start, so a new user doesn't face an empty screen             |
| **Demo**                  | A short, rehearsed showing of the app doing real work                                        |
| **Reflection**            | What you learned from the project, written down: what worked, what you'd change              |

---

## 7. Completion checklist

- [ ] Ran Recall's tests, the app and the library server; studied a deck and added one from the library
- [ ] Stopped the library server and saw Recall's error state
- [ ] Ran `capstone_check.py` on Recall and on the starter, and read every line
- [ ] Proposal approved
- [ ] Walking skeleton on a phone in week 2
- [ ] Capstone submitted, and demonstrated

**That's the course.** From `flet run` on a "hello" in Module 00 to an app of your own on a phone: controls and layouts, state and components, forms, themes, routing, lists, dialogs, the network, async, SQLite, layers, device features, real time, tests and releases. Keep building: the next app is faster.

## References

- [Flet documentation](https://flet.dev/docs/)
- [Flet: Packaging an app for Android](https://flet.dev/docs/publish/android/)
- [Flet CLI: flet build](https://flet.dev/docs/cli/flet-build/)
- [Android: Android Debug Bridge (adb)](https://developer.android.com/tools/adb)
- [Android: Network security configuration (cleartext traffic)](https://developer.android.com/privacy-and-security/security-config)
- [Android: Set up the emulator's network (10.0.2.2)](https://developer.android.com/studio/run/emulator-networking)
- [Material Design 3](https://m3.material.io/)
- [Python: sqlite3](https://docs.python.org/3/library/sqlite3.html)
- [pytest](https://docs.pytest.org/)
- [HTTPX: Transports (MockTransport, ASGITransport)](https://www.python-httpx.org/advanced/transports/)
- [FastAPI](https://fastapi.tiangolo.com/)
- [Keep a Changelog](https://keepachangelog.com/)
- [Semantic Versioning](https://semver.org/)
- [Alistair Cockburn: Walking skeleton](https://wiki.c2.com/?WalkingSkeleton)
- [Wikipedia: Spaced repetition](https://en.wikipedia.org/wiki/Spaced_repetition)
- [SuperMemo: the SM-2 algorithm](https://super-memory.com/english/ol/sm2.htm)
