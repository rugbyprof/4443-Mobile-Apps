# Recall

**Flashcards that come back just before you'd forget them.**

Write decks of question-and-answer cards, or download ready-made ones. Each day Recall shows the cards that are due; you say how well you knew each one, and it decides when to show it again: sooner if it was hard, later each time it was easy (spaced repetition). Works with no internet.

<p>
<img src="screenshots/01-decks.png" width="180"> <img src="screenshots/03-study.png" width="180">
<img src="screenshots/04-library.png" width="180"> <img src="screenshots/07-stats-web.png" width="180">
</p>

*The Module 20 capstone reference: a complete app built with everything in the course. Read [docs/proposal.md](docs/proposal.md), [docs/design.md](docs/design.md) and [docs/test-plan.md](docs/test-plan.md) as examples of the documents your own project needs.*

## Run it

```bash
pip install -r ../../requirements.txt          # Flet, httpx, FastAPI, pytest (from the module folder)
flet run src/main.py                            # the app
python server/library_server.py                 # the deck library (another terminal), for the Library screen
python -m pytest                                # 102 tests, about 4 seconds
```

In the app, set **Settings ▸ Library address** to `http://127.0.0.1:8000` (or start the app with `RECALL_LIBRARY=http://127.0.0.1:8000`). From the Android emulator, the address is `http://10.0.2.2:8000`.

| Variable | Default | |
| --- | --- | --- |
| `RECALL_STORAGE` | `sqlite` | `memory`: nothing is saved |
| `RECALL_DB` | `<data folder>/recall.db` | another database file |
| `RECALL_SAMPLES` | `1` | `0`: no sample decks on the first start |
| `RECALL_LIBRARY` | (none) | a library address until one is saved in Settings |

## Build it

```bash
flet build apk                                  # build/apk/recall.apk
adb install -r build/apk/recall.apk
```

Version and build number are in `pyproject.toml`; [CHANGELOG.md](CHANGELOG.md) says what each version changed.

## How it's built

```text
src/
├── main.py                  composition root: logging, config, layers, App
├── release.py               log file + About sheet (Module 19)
├── assets/                  icon.png, splash.png
└── recall/
    ├── models.py            Deck, Card, Review, Settings, Stats
    ├── scheduler.py         when a card comes back (pure functions)
    ├── forms.py             typed text -> values, an error per field
    ├── errors.py            RecallError and its kinds
    ├── repository.py        the storage contract + MemoryRepository
    ├── sqlite_repository.py SQLite with migrations
    ├── library.py           the deck library client (async httpx, retries)
    ├── service.py           the rules
    ├── state.py             the view model (@ft.observable)
    ├── config.py, sample.py
    └── ui/                  screens, components, dialogs
server/library_server.py     the deck library (FastAPI): not part of the app
tests/                       102 tests: every layer, and the screens
```

| Course module | Where it is in Recall |
| --- | --- |
| 05 State, 09 Routing | `state.py` (observable view model), six nested routes in `ui/screens.py` |
| 06 Forms, 11 Dialogs | `forms.py`, `ui/dialogs.py`: an error per field, the Add dialog that stays open, confirm before delete |
| 07 Themes, 08 Responsive | Light, dark or system (Settings); content no wider than 640 px, deck cards in two columns on a tablet |
| 10 Lists | Deck and card lists with keys, search |
| 12 Networking, 13 Async | `library.py`: async, retries with back-off, every failure a sentence |
| 14 SQLite, 15 Architecture | `sqlite_repository.py` with migrations; layers; dependency injection in `main.py` |
| 16 Device | Haptic feedback after each answer, on a phone |
| 18 Testing | 102 tests with fakes, contract tests, AppTester |
| 19 Building | `pyproject.toml`, icon, splash, `release.py`, can't-start screen, built and run on Android |
