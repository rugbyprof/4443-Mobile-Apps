# Design: Recall

*Week 1-2. Kept up to date while building: it describes the app as it IS.*

## Layers

```text
 ui/screens.py, ui/components.py, ui/dialogs.py   draw; pass on taps          (flet)
        │ reads fields, calls commands
 state.py  RecallState (@ft.observable)            Outcomes; the study session  (flet, for @observable only)
        │
 service.py  RecallService                         every rule
        │                    │
 repository.py (Protocol)    library.py LibraryClient   (httpx, async)
 ├─ MemoryRepository
 └─ sqlite_repository.py SqliteRepository           (sqlite3: ALL the SQL)
        │
 models.py  scheduler.py  forms.py  errors.py       plain Python, no imports from above
```

`main.py` is the **composition root**: it reads `config.py`, builds repository → service → state, and starts `App(state)`. Nothing else creates a layer.

## Screens and routes

| Route | Screen | Reads | Commands |
| --- | --- | --- | --- |
| `/` | Decks | `decks`, `stats.streak` | `create_deck` |
| `/decks/:id` | Deck | `deck()`, `cards()`, `summary()` | `add_card`, `edit_card`, `delete_card`, `edit_deck`, `delete_deck`, `start_study` |
| `/decks/:id/study` | Study | `session`, `choices()` | `reveal`, `answer`, `end_study` |
| `/library` | Library | `library`, `library_status`, `library_error`, `library_busy` | `load_library`, `add_from_library` |
| `/stats` | Statistics | `stats` | — |
| `/settings` | Settings | `settings` | `save_settings`, `set_theme` |

Routes are nested (study inside deck inside decks), so the back arrow always goes one level up.

## Data (SQLite, `recall.db` in the app's data folder)

```text
decks    id, name UNIQUE NOCASE, description, source
cards    id, deck_id → decks ON DELETE CASCADE, front, back, due (NULL = new), interval, ease, reps, lapses
reviews  id, card_id → cards CASCADE, deck_id → decks CASCADE, rating 1-4, at, interval, was_new
settings key, value                                  (migration 2, added in 1.1.0)
```

`PRAGMA user_version` counts migrations. An answer updates the card **and** adds the review in one transaction. A library deck and all its cards are added in one transaction.

## The rules (service.py and scheduler.py)

- Deck names: 1-40 characters after cleaning spaces; unique, ignoring case.
- A question can't appear twice in one deck.
- Today's queue: due cards, most overdue first; then new cards, at most *new per day* per deck (counted from today's reviews of new cards).
- Scheduling: see the table in `scheduler.py` (a simplified SM-2). An *Again* card comes back in the same session.
- A library deck can be added once (by its library id); if you already have a deck with that name, it becomes "Name (2)".
- A library card that breaks the card rules stops the whole import.

## Errors and states

| Where | What the user sees |
| --- | --- |
| A form field is wrong | The message under that field; nothing saved |
| A rule refuses (duplicate name) | The message under the field it's about |
| The library can't be reached / is slow / sends nonsense | The Library screen's error state, with **Try again** and **Settings** |
| A card is deleted during a session | It's skipped |
| The database can't be opened | "Recall can't start" with the reason; details in the log |
| A bug (a handler raises) | Logged with its traceback in `app.log`; About ▸ Show log |

## Decisions

- **Settings in SQLite, not SharedPreferences**: one storage, one backup, and the service can test them with a MemoryRepository.
- **The library is optional**: no address set, or no network, and everything else still works.
- **The deck list doesn't show answers**: it would spoil studying.
- **`usesCleartextTraffic` in the test build**: the course's library server is plain `http://`. A real library would be `https://`, and the setting would go.
