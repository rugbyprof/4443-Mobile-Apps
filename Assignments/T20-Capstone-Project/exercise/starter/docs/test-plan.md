# Test plan: TODO app name

*What is tested, where, and how. Example: [Recall's test plan](../../../examples/recall/docs/test-plan.md). Run all of it with `python -m pytest`.*

## Automated tests (TODO: the number pytest reports)

| File | Layer | What it proves |
| --- | --- | --- |
| `test_service.py` | rules | TODO: every rule in design.md, including the edges |
| `test_repository.py` | storage | TODO: the contract on both repositories; data survives closing; migrations |
| `test_screens.py` | screens | TODO: at least 3 journeys through the app with AppTester |
| TODO | TODO | TODO |

Fakes: TODO (a FakeClock? a fake server? MemoryRepository?)

## By hand, on a phone or the emulator, before each release

| # | Do | Expect |
| --- | --- | --- |
| 1 | Fresh install, open | TODO |
| 2 | TODO | TODO |
| 3 | Close the app (swipe away), open | Everything is still there |
| 4 | Phone in dark mode | TODO |
| 5 | TODO: turn off the network / deny the permission | TODO |
| 6 | About ▸ Show log | TODO |
| 7 | Install the next build over this one (`adb install -r`) | Everything is still there; About shows the new version |

## Not tested automatically, and why

- TODO: How it looks (AppTester draws nothing), device features, platforms you couldn't try.
