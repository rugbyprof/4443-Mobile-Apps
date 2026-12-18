# Design: TODO app name

*Week 1-2. Keep it up to date while you build: it describes the app as it IS, not as you once planned it. Example: [Recall's design](../../../examples/recall/docs/design.md).*

## Layers

TODO: Your layers, top to bottom, with the file each lives in and what it imports. Start from the starter's and add yours (a network client, a device wrapper...).

```text
 ui/screens.py                draw; pass on taps          (flet)
        │
 state.py   AppState          Outcomes                    (flet, for @observable only)
        │
 service.py NoteService       every rule
        │
 repository.py (Protocol)
 ├─ MemoryRepository
 └─ sqlite_repository.py      (sqlite3: ALL the SQL)
        │
 models.py  errors.py         plain Python
```

`main.py` is the composition root: it builds repository → service → state and starts `App(state)`.

## Screens and routes

| Route | Screen | Reads | Commands |
| --- | --- | --- | --- |
| `/` | TODO | TODO | TODO |
| TODO | TODO | TODO | TODO |
| TODO | TODO | TODO | TODO |
| TODO | TODO | TODO | TODO |

TODO: Which routes are nested, so the back arrow goes one level up?

## Data (SQLite)

TODO: Each table, its columns, keys and what happens to children on delete. Which migration added it?

```text
TODO
```

## The rules

TODO: Every rule the service enforces, one line each: lengths, what must be unique, what happens at the edges (empty, too many, a deleted item). Each rule should have a test.

- TODO

## Errors and states

| Where | What the user sees |
| --- | --- |
| A form field is wrong | TODO |
| A rule refuses | TODO |
| A list is empty | TODO |
| Loading (network, slow work) | TODO |
| The network/device isn't there | TODO |
| The database can't be opened | TODO |
| A bug (a handler raises) | Logged with its traceback in `app.log`; About ▸ Show log |

## Decisions

TODO: At least three choices you made, and why: what you chose, what you didn't.

- TODO
