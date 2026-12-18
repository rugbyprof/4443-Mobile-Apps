# Test plan: Recall

*What is tested, where, and how. Run all of it with `python -m pytest` (about 4 seconds).*

## Automated tests (102)

| File | Layer | What it proves |
| --- | --- | --- |
| `test_scheduler.py` | rules (pure) | Every rating for new and studied cards; ease floor; 365-day cap; Easy always beats Good; interval text |
| `test_repository.py` | storage | The contract on **both** repositories: ids, name uniqueness, NotFound, cascade delete, all-or-nothing import and answer, settings; SQLite: data survives closing, **a version-1 database upgrades and keeps its data**, a broken file is a StorageError |
| `test_service.py` | rules | Name and question rules (40 and 41 characters), search, the daily new-card limit and its reset tomorrow, due order, answers saved with reviews, streak and retention, the library deck rules, settings validation, the samples |
| `test_library.py` | network | A pretend server (MockTransport): retries with back-off (no real waiting), no retry on 404, timeouts, four kinds of nonsense, huge decks; **the real server and the real client agree** (ASGITransport) |
| `test_state.py` | view model | Every problem reported at once, errors under the right field, a whole study session, a card deleted mid-session, the library loading, failing and the Settings address winning |
| `test_screens.py` | screens | AppTester: the deck list, a full study session, adding cards (dialog stays open), field errors, edit and delete, delete confirmation, the library (and the library being down), settings and theme, statistics; `main()` on a fresh install and with a broken setting |

Fakes: `FakeClock` (any day, no waiting), `MemoryRepository`, `FakeLibrary`, `httpx.MockTransport`.

## By hand, on the Android emulator (Module 19), before each release

| # | Do | Expect |
| --- | --- | --- |
| 1 | Fresh install, open | Two sample decks, "16 cards to study" |
| 2 | Study 3 cards: Again, Good, Good | The Again card comes back; a buzz on each answer |
| 3 | Close the app (swipe away), open | Same counts; streak 1 day |
| 4 | Settings: library `http://10.0.2.2:8000`, Save; Library | Five decks |
| 5 | Add SQL basics | "Added SQL basics: 11 cards"; it's in the deck list |
| 6 | Stop the server; Library ▸ Refresh | "The library isn't available", Try again |
| 7 | Phone in dark mode, app on System | The app is dark |
| 8 | About ▸ Show log | The start, the sample decks, the library deck |
| 9 | Install the next build over this one (`adb install -r`) | Everything is still there; About shows the new version |

## Not tested automatically, and why

- **How it looks** (colours, overlap, long text): AppTester draws nothing. Checked by eye, on a phone and in a 1200-pixel-wide window.
- **Haptics**: only a real phone can tell. Checked on the emulator's log.
- **iOS**: no Mac with Xcode available.
