<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L18
name: L18
title: Testing and Quality Assurance
description: Unit and integration testing, fixtures, asynchronous tests, coverage and CI.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 18 — Testing and Quality Assurance

<!-- progress:start -->
<p align="center"><img src="./images/progress-18.svg" width="600" alt="Tutorial series progress"></p>
<!-- progress:end -->

## 1. Setup and objectives

Allow 120–180 minutes. Use Python 3.12 from this directory.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -v
```

The suite needs no running server, GUI, broker or physical phone. It uses the Lesson 15 application, Lesson 16 simulated provider, Lesson 17 WebSocket server, and a small checkout domain model. These are separate teaching targets, not a merged production system.

By the end, you should be able to design boundary tests, isolate dependencies, test async operations and API contracts, verify rollback, diagnose regressions, measure coverage and configure CI.

## 2. What should we test?

![Testing pyramid](images/pyramid.svg)

| Level | Example |
|---|---|
| Unit | Checkout quantity validation |
| Integration | FastAPI and SQLite working together |
| Contract | JSON response fields and types |
| System | Running Flet client and backend |
| Acceptance | User completes checkout and return |

The pyramid is a heuristic, not a required ratio. Test observable behavior rather than private implementation details. Regression tests reproduce a previously discovered defect.

## 3. Arrange, Act, Assert

![Arrange Act Assert](images/aaa.svg)

Read `checkout.py`. Its invariant is `0 <= checked_out <= total`. A rejected operation must not change state.

```python
def test_checkout(stock):
    stock.checkout(2)
    assert stock.available == 3
    assert stock.checked_out == 2
```

The fixture arranges a fresh Stock(5). The method call acts; assertions verify the outcome. Run `python -m pytest tests/test_checkout.py -v`.

## 4. Fixtures and parameterization

`tests/conftest.py` defines shared fixtures. By default a fixture is function-scoped: each test receives fresh state. `tmp_path` supplies an isolated temporary directory; `monkeypatch` restores changed attributes and environment variables after a test.

```python
@pytest.fixture
def stock():
    return Stock(5)
```

```python
@pytest.mark.parametrize('quantity', [0, -1, 6, 1.5, True, '2'])
def test_invalid_checkout(stock, quantity):
    with pytest.raises(ValueError):
        stock.checkout(quantity)
    assert stock.available == 5
```

Boundary cases include 0, 1, available, available+1, negative values and invalid types. Python bool is a subclass of int; decide whether it belongs in your domain. The supplied model rejects it explicitly.

## 5. Dependency substitution

![Dependency substitution](images/isolation.svg)

A stub supplies predetermined answers; a fake implements a simplified working dependency; a mock can verify interactions. Terminology varies. Prefer testing observable behavior unless interaction order itself is part of the contract.

The ViewModel receives an InventoryService with MemoryRepository and a temporary cache path. No Flet import or real network is needed. In `test_offline`, monkeypatch the repository list method with an async function raising `httpx.ConnectError`. Verify that cached records remain available and writes are blocked.

## 6. Async tests and cancellation

Install pytest-asyncio (included). Strict mode requires explicit markers on async tests.

```python
@pytest.mark.asyncio
async def test_create_search(vm):
    await vm.refresh()
    assert await vm.create(' Lab A ', 'Light')
    vm.query = 'lab'
    assert [d.name for d in vm.visible] == ['Lab A']
```

Read `test_busy_and_cancel` in `tests/test_state.py`. An asyncio.Event signals when a fake request starts; the test checks the busy guard, cancels the task, awaits cancellation and verifies cleanup. Avoid arbitrary sleeps to synchronize tests. A bounded wait prevents a missing signal from hanging the test indefinitely.

## 7. API integration and temporary databases

FastAPI TestClient runs the ASGI application in-process. It does not test real TCP, TLS, DNS or mobile networking. The client fixture sets LAB_DB_PATH before importing the backend (which constructs a default app), then creates a separate app with a temporary database.

```python
response = client.post('/devices', json={
    'name': 'Lab A', 'kind': 'Light', 'online': True
})
assert response.status_code == 201
key = response.json()['id']
assert client.get('/devices/' + key).json()['name'] == 'Lab A'
```

The full test covers create, read, update, delete and missing records. Parameterized invalid-name tests check 422 and absence of side effects. The restart test opens a new repository against the same file.

### Rollback experiment

`test_rollback` explicitly issues BEGIN before creating a table and inserting a row, then raises an exception. Under sqlite3 legacy transaction control, DDL alone may not implicitly start a transaction. Without BEGIN the table can survive rollback even though the inserted row does not. A connection context manager commits or rolls back an existing transaction; it does not necessarily start one. This is a useful distinction to investigate.

## 8. WebSocket and device tests

`tests/test_realtime.py` opens two WebSocket subscribers with TestClient, publishes a sample, and verifies both receive the same event. The server is copied from Lesson 17 and retains process-local state; this example has one broadcast test. For larger suites refactor it into an app factory with isolated state. A missing broadcast can block receive_json; use an external CI job timeout or a test timeout plugin when expanding the suite.

`tests/test_devices.py` verifies permission transitions and unavailable sensors using the simulated provider. These tests do not verify native permission dialogs or hardware drivers.

## 9. Coverage

```bash
python -m pytest --cov=checkout --cov=lab_monitor --cov=backend --cov=devices --cov=realtime --cov-report=term-missing --cov-report=html
```

Open `htmlcov/index.html`. Coverage reports executed statements, not correctness. Add `--cov-branch` to examine branch coverage. A 100% covered function can still have incorrect assertions or missing input cases. GUI files remain largely uncovered because this suite deliberately avoids GUI execution.

## 10. Bug hunt: red, green, refactor

The exercise implementation in `exercises/broken.py` is deliberately defective. The normal test suite excludes it using pytest.ini.

```bash
python -m pytest exercises/test_broken.py -v
```

Expect a failure. Add tests for negative checkout, over-return, invalid types and unchanged state after rejection. Fix the implementation only after reproducing each defect. Run the tests again. Refactor while preserving passing behavior. Compare with checkout.py after completing the exercise.

## 11. Continuous integration

![CI workflow](images/ci.svg)

Copy `.github/workflows/tests.yml` to the **course repository root** `.github/workflows/` directory. The supplied workflow assumes this lesson is stored at `18-Testing/` relative to that root. If the lesson itself is a standalone repository, remove the working-directory setting. Adjust the path for your actual course layout. GitHub only discovers workflows at the repository root. The workflow runs on pushes and pull requests. Inspect the Actions tab and read failure logs. Do not commit secrets, caches or generated databases.

## 12. Manual GUI acceptance matrix

Run the backend with `python -m uvicorn backend.main:app` and the client with `flet run main.py` in separate terminals.

| Scenario | Expected behavior |
|---|---|
| Register valid device | New record appears |
| Empty name | Validation feedback |
| Search nonexistent device | Empty state |
| Stop backend and refresh | Cached data labeled stale; writes blocked |
| Restart backend and refresh | Live state restored |
| Narrow phone viewport | Controls usable and readable |
| Cancel removal dialog | No record removed |

Record OS, Python/Flet versions, steps, expected and actual outcomes. A passing headless suite does not establish mobile UI correctness.

## 13. Mini-lab: equipment checkout quality assurance

Extend your semester project, not the supplied Lab Monitor demonstration.

- Write at least eight meaningful unit cases, including boundaries and rejected operations.
- Test API success, invalid input and missing IDs against temporary databases.
- Test rollback when history insertion fails; assert both stock and history remain unchanged.
- Test simultaneous checkout attempts for the last item; exactly one may succeed.
- Simulate network failure, cancellation and denied device permission.
- Test real-time notifications after successful commits, not after rollback.
- Add a regression test for a discovered defect.
- Generate a coverage report and explain three uncovered branches.
- Configure CI and submit a passing run link plus a manual GUI test matrix.

Rubric: domain and boundary tests 25; integration and transaction tests 30; async/failure tests 20; regression and CI 15; documentation 10.

## 14. Review questions

1. Why is a test that only checks a return value sometimes insufficient?
2. What distinguishes a fake from a mock?
3. Why use temporary databases?
4. Why does cancellation need to be awaited?
5. What does 100% statement coverage fail to establish?
6. Why is a WebSocket notification not the authoritative inventory?
7. Why might a SQLite DDL statement survive rollback without an explicit BEGIN?

## 15. References and limitations

- [pytest documentation](https://docs.pytest.org/)
- [pytest-asyncio](https://pytest-asyncio.readthedocs.io/)
- [FastAPI testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [Python sqlite3](https://docs.python.org/3/library/sqlite3.html)
- [GitHub Actions](https://docs.github.com/en/actions)

Dependencies are unpinned. The supplied CI workflow is a template, not a verified remote run. Native device, real network and GUI testing remain manual activities. The backend is a local teaching application without authentication.
