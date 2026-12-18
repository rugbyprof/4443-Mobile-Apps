<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L15
name: L15
title: Application Architecture
description: Separation of concerns, MVVM, repositories, services and dependency injection.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 15 — Application Architecture

<!-- progress:start -->
<p align="center"><img src="./images/progress-15.svg" width="600" alt="Tutorial series progress"></p>
<!-- progress:end -->

## 1. Setup and objectives

Allow 120–180 minutes. Work from this directory using Python 3.12.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.

Start the backend in one terminal:

```bash
python -m uvicorn backend.main:app --reload
```

In a second activated terminal:

```bash
flet run main.py
```

The database begins empty. Register a device, search for it, remove it, and restart the server. Stop the server and refresh the client to observe offline caching. The backend is for local development only; it has no authentication.

## 2. Why architecture?

A monolithic callback can validate input, construct SQL, send HTTP requests, update controls, and save a file. It works until one of those responsibilities changes. Testing it then requires everything else to work too.

Architecture defines boundaries between responsibilities. Cohesion means related behavior stays together. Coupling describes dependencies between components. Aim for high cohesion and limited coupling, not the maximum possible number of files.

| Pattern | Main idea |
|---|---|
| MVC | Model holds data and rules; controller handles input; view presents data. |
| MVP | Presenter coordinates a view through an explicit interface. |
| MVVM | ViewModel exposes presentation state and commands for the view. |

These patterns have variants. Our implementation is MVVM-inspired: the view explicitly renders state after commands, rather than relying on automatic data binding.

![Layer responsibilities](images/layers.svg)

## 3. Packages and dependencies

| File | Responsibility |
|---|---|
| `main.py` | Composition root: constructs dependencies |
| `lab_monitor/config.py` | Environment configuration |
| `lab_monitor/models.py` | Immutable device records |
| `lab_monitor/repositories.py` | Remote and memory data access |
| `lab_monitor/services.py` | Validation and cache orchestration |
| `lab_monitor/storage.py` | JSON file operations |
| `lab_monitor/state.py` | Presentation state and commands |
| `lab_monitor/components.py` | Reusable Flet controls |
| `lab_monitor/views.py` | Event handlers and rendering |
| `backend/` | Existing persistent FastAPI server |

The model must not import Flet. The repository must not manipulate controls. The service must not show dialogs. The ViewModel exposes state instead of directly updating widgets. The view owns the controls and the dialog lifecycle.

Python packages contain modules. `__init__.py` identifies our regular package. Relative imports such as `from .models import Device` resolve within it. Run the entry point from the lesson root rather than running individual package modules as scripts.

## 4. Domain model and repository contract

Open `models.py`. The frozen dataclass represents a device independently of its presentation. Its parser checks the shape of remote data. A device's UUID is its identity; its position in a sorted list is not.

Open `repositories.py`:

```python
class Repository(Protocol):
    async def list(self) -> list[Device]: ...
    async def create(self, name: str, kind: str, online: bool) -> Device: ...
    async def remove(self, key: str) -> None: ...
```

A protocol describes a structural contract for type checkers. Implementations need not inherit it explicitly. It does not automatically validate runtime behavior.

`RemoteRepository` uses HTTPX. `MemoryRepository` uses a dictionary. Both expose the same asynchronous operations. The memory implementation is a useful test double, not a full simulation of network behavior.

## 5. Services and configuration

`InventoryService` validates names and types, delegates network operations, and saves or loads cache snapshots. The backend independently validates incoming requests. Client validation is not a security boundary.

File operations use `asyncio.to_thread` so synchronous disk operations do not block the event loop. The remote repository uses an async HTTP client with a timeout and no automatic write retries.

Configuration is read once at the composition root:

```bash
export LAB_API_URL=http://127.0.0.1:8000
export LAB_CLIENT_DIR=data/client
export LAB_DB_PATH=data/server.sqlite3
```

These paths refer to the Python execution environment. Packaged mobile apps need appropriate writable directories. Use HTTPS and authentication for real deployments; do not store secrets in the repository or JSON cache.

## 6. Dependency injection

![Composition root](images/injection.svg)

Dependency injection means supplying a dependency from outside an object instead of constructing it inside that object.

```python
config = Config.from_env()
repo = RemoteRepository(config.api_url)
service = InventoryService(repo, config.cache_path)
vm = InventoryViewModel(service)
await mount(page, vm)
```

No dependency injection framework is necessary. Constructors are sufficient. To test without a server, substitute `MemoryRepository` at this boundary. This is an example of dependency inversion: higher-level behavior depends on a contract rather than a particular storage mechanism.

## 7. ViewModel and state

`InventoryViewModel` owns the records, search query, busy flag, live flag and feedback message. `visible` derives a sorted filtered list without mutating the authoritative snapshot.

| State | Meaning |
|---|---|
| busy | An operation is in progress |
| live | Last refresh succeeded; not a guarantee of current connectivity |
| records | Last displayed snapshot |
| query | Local search text |
| message | Feedback including cache timestamp or errors |

Commands reject overlapping operations and offline writes. A failed write may have succeeded remotely; refresh before retrying. Successful writes trigger a refresh. A failed refresh preserves records or loads a cache. The cache is read-only and can be stale.

![Event to render flow](images/flow.svg)

The view renders controls from the ViewModel. It owns input drafts and confirmation dialogs. Cancelling a dialog does not mutate records. The example uses explicit rendering rather than an observer framework. It rebuilds the visible list, which is suitable for small inventories.

## 8. Refactoring lab

Start with this intentionally coupled pseudocode:

```python
async def clicked(e):
    # Read controls, validate, send HTTP, write JSON,
    # filter records, rebuild cards, show status.
    ...
```

Move one responsibility at a time. First extract the device model. Then extract HTTP operations into a repository. Move validation and cache orchestration into a service. Move presentation state into a ViewModel. Extract reusable cards last. Run tests after every step.

Do not create a class merely because a file is short. Keep a single direction of dependencies and avoid importing the composition root from a lower layer.

## 9. Testing through substitution

![Testing dependencies](images/testing.svg)

```bash
python -m unittest discover -s tests -v
```

Tests use temporary cache paths and a memory repository. `BrokenRepository` simulates a connection failure. No running server or Flet installation is needed for these tests, though HTTPX is required.

```python
repo = MemoryRepository([Device('a', 'Lab A', 'Light', True)])
vm = InventoryViewModel(InventoryService(repo, cache_path))
await vm.refresh()
assert vm.live
```

Unit tests verify refresh, filtering, create/remove, validation, offline fallback and the busy guard. They do not prove that controls render correctly. Integration tests should exercise the actual HTTP contract; GUI acceptance tests should exercise the view.

| Manual acceptance test | Expected behavior |
|---|---|
| Register a valid device | Appears after refresh |
| Register a blank name | Validation message; no record created |
| Search for missing name | No matches; original records preserved |
| Cancel removal | Record remains |
| Confirm removal | Record disappears after refresh |
| Stop server and refresh | Cached data labeled stale; writes disabled |
| Restart server and refresh | Live state restored |
| Resize to phone width | Controls remain usable; note any clipping |

## 10. Mini-lab: Equipment Checkout architecture

Refactor your existing checkout application. Start with `exercises/starter.py` if needed. Preserve existing checkout rules and stable identifiers. Implement a repository protocol and two implementations (remote and memory), a service for validation, a ViewModel for presentation state, and a Flet view. Keep authoritative quantity checks and transactions on the server. Add configuration and read-only offline caching. Do not silently retry checkout writes.

Deliver a package tree, a dependency diagram, at least six unit tests, a README with setup commands, and screenshots showing live, offline and validation states.

Suggested grading: boundaries 25%, correct behavior 30%, dependency substitution and tests 25%, documentation and usability 20%.

## 11. Review questions

1. Why should the model not import Flet?
2. How does a protocol differ from a concrete implementation?
3. Where should authoritative checkout validation occur?
4. Why is a cached record not necessarily current?
5. How does constructor injection make testing easier?
6. What happens if a write succeeds but its response is lost?
7. Why does explicit rendering still qualify as MVVM-inspired?
8. When would adding another architectural layer be unnecessary?

## 12. Limitations and next steps

The example consolidates earlier concepts but is not a complete production application. The UI exposes list, create and remove; the backend still supports update. Navigation, periodic polling and theme preferences are extension exercises rather than integrated features. Each remote operation creates and closes its own HTTP client for simple lifecycle management. The cache is a single snapshot for a local development session; multi-user deployments need isolated storage. Dependencies are unpinned. Test the Flet GUI on your installed version and target platform.

Next: Lesson 16 — Device APIs.

References: [Flet documentation](https://flet.dev/docs/), [Python typing](https://docs.python.org/3/library/typing.html), [HTTPX](https://www.python-httpx.org/), [FastAPI](https://fastapi.tiangolo.com/).
