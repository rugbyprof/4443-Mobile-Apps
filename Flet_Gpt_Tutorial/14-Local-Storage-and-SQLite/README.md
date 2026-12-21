<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L14
name: L14
title: Persistence and Local Storage
description: JSON preferences, SQLite repositories, transactions and offline caching.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 14 — Persistence and Local Storage

<!-- progress:start -->
<p align="center"><img src="./images/progress-14.svg" width="600" alt="Tutorial series progress"></p>
<!-- progress:end -->

## 1. Setup

Allow 120–150 minutes. Use Python 3.12 and run commands from this lesson directory.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` instead. SQLite and JSON are included with Python. No database server is required.

## 2. What survives a restart?

A variable, a control and an in-memory dictionary disappear when their owning process exits. A file or committed database record can survive that process. Persistence is not the same as backup: deleting a file or losing a disk still destroys data.

![Storage architecture](images/architecture.svg)

| Data | Recommended location |
|---|---|
| Current search text | UI state |
| Theme preference | Client preferences |
| Last successful inventory | Client cache |
| Authoritative inventory | Server database |
| Authentication token | Platform secure storage, not plaintext JSON |

The word local refers to where Python runs. In a hosted Flet application, Python may run on a server rather than on the phone. The file examples in this lesson target a local desktop Python process. For packaged mobile apps use the platform's writable application data directory and supported storage APIs. Never assume the installed application directory is writable. Browser storage is a separate mechanism.

## 3. JSON preferences

Run:

```bash
flet run examples/01_preferences.py
```

Toggle dark mode, close the application, and reopen it. Inspect `data/client/preferences.json`.

```json
{"dark": true}
```

JSON represents strings, numbers, booleans, null, arrays and objects. It does not automatically preserve Python classes or datetime objects. Serialize those explicitly.

The helper in `examples/storage.py` reads missing or malformed files using a default. Permission errors are different from missing data and should be reported. A syntactically valid JSON value can still have the wrong schema, so the preference example checks the type.

![JSON replacement](images/json.svg)

Writing directly over an existing file risks leaving truncated JSON after interruption. Our helper writes a temporary file in the same directory, flushes it, calls `fsync`, then uses `os.replace`. This reduces partial-write risk but is not a complete power-loss durability guarantee or a solution to concurrent writers. Use one writer per preference file.

## 4. SQLite

SQLite is an embedded relational database. A database is usually stored in a file, and Python opens a connection to it. Unlike JSON, SQLite supports indexed queries, constraints and transactions.

```bash
python -m examples.02_sqlite
```

The demo creates, reads, updates and deletes a record in `data/demo.sqlite3`. It opens a second repository to demonstrate persistence. The final deletion is intentional.

The server schema is:

```sql
CREATE TABLE IF NOT EXISTS devices (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL CHECK(length(name) BETWEEN 1 AND 40),
    kind TEXT NOT NULL CHECK(kind IN ('Temperature','Humidity','Light','Battery')),
    online INTEGER NOT NULL CHECK(online IN (0,1))
);
```

The UUID is retained across edits and restarts. Boolean values are stored as integers and converted back to Python booleans. Database constraints complement application validation.

### Parameterized queries

```python
row = db.execute(
    'SELECT * FROM devices WHERE id = ?',
    (key,)
).fetchone()
```

The comma creates a one-element tuple. The database driver binds the value rather than interpreting it as SQL syntax. Do not interpolate user input into SQL. Parameters represent values, not table names or column names; whitelist identifiers when needed.

## 5. Transactions

![Transaction lifecycle](images/transaction.svg)

A transaction groups changes into an all-or-nothing unit. A checkout must not reduce inventory without also recording the checkout if both changes belong to the same business operation.

```python
with repo.transaction() as db:
    db.execute('INSERT INTO devices VALUES (?, ?, ?, ?)',
               ('example', 'Lab A', 'Light', 1))
    # Raising an exception here rolls back the insertion.
```

The repository uses the SQLite connection context manager for commit or rollback and `contextlib.closing` to close the connection. The context manager alone does not close a SQLite connection. SQLite starts write transactions implicitly in this example; explicit BEGIN is also possible.

For the equipment exercise, prevent overselling with a conditional update inside the same transaction as the checkout log insertion:

```sql
UPDATE equipment
SET available = available - ?
WHERE id = ? AND available >= ?;
```

Validate that quantity is a positive integer first. Check `rowcount`; if it is zero, reject the operation and do not insert a checkout log. A separate read followed by an unconditional update can race with another client.

SQLite supports concurrent readers but serializes writes. Keep transactions short; never wait for network I/O while holding a write transaction.

## 6. Repository pattern

![Repository boundary](images/repository.svg)

`backend/repository.py` exposes `add`, `get`, `select`, `edit`, and `remove`. The FastAPI routes no longer manipulate an in-memory dictionary. Each operation opens its own connection and closes it afterward. This avoids sharing a connection across FastAPI worker threads.

Filtering is performed in Python after reading rows to preserve the previous lesson's case-folding semantics. For large datasets, move filtering and pagination into SQL and design appropriate indexes.

## 7. Persistent FastAPI backend

Start the backend:

```bash
python -m uvicorn backend.main:app --reload
```

Open http://127.0.0.1:8000/docs. The database starts empty. Register a device with POST `/devices`:

```json
{"name":"Lab A","kind":"Temperature","online":true}
```

Copy the returned ID. Stop the server, restart it, and use GET `/devices/{key}` with that ID. The record should still exist. DELETE returns 204 with no body. Restart again to verify that deleted records do not magically resurrect.

The previous API routes and slow sensor endpoint are retained. The default database is `data/server.sqlite3`. Set `LAB_DB_PATH` before starting the backend to choose another file. Use a stable working directory or absolute path. Do not delete a database while a server is using it.

The API is unauthenticated and intended for local development. Do not expose it to the public internet. See Lesson 12 for LAN addresses and network troubleshooting.

## 8. Offline cache

![Cache policy](images/cache.svg)

In another terminal:

```bash
source .venv/bin/activate
flet run examples/03_offline_inventory.py
```

Press Refresh while the backend is running. Stop the backend and press Refresh again. The application displays the last saved snapshot with a timestamp and an offline label. Restart the backend and refresh to recover.

The cache stores the complete unfiltered list, including an empty successful list. It includes a schema version and UTC timestamp. A missing or invalid cache is different from a valid empty inventory. A cache is not authoritative; do not use stale stock counts to approve checkouts.

The client uses an asynchronous HTTPX request, with the refresh button disabled during the operation. Small file operations remain synchronous for clarity. Large file operations should be moved off the event loop. The cache is read-only offline: there is no queued mutation, conflict resolution or synchronization protocol. Use a separate `LAB_CLIENT_DIR` for each client or server identity to avoid mixing snapshots. Never cache credentials in this file.

## 9. Testing

```bash
python -m unittest discover -s tests -v
```

Tests use temporary directories, verify persistence across repository and API recreation, verify rollback and parameter binding, and exercise JSON defaults and cache schema validation. They do not require a running HTTP server or a Flet GUI.

| Manual experiment | Expected result |
|---|---|
| Restart preference app | Theme restored |
| Restart backend | Device IDs and records retained |
| Delete all records and restart | Empty inventory |
| Stop backend after refresh | Timestamped cached list |
| Stop backend without cache | Unavailable message |
| Restart backend and refresh | Live data |
| Corrupt cache JSON while app stopped | No usable cache |

## 10. Mini-lab — Persistent Equipment Checkout

Extend the previous equipment checkout project rather than starting over.

1. Implement a SQLite equipment repository with stable IDs and nonnegative quantities.
2. Implement checkout and return operations with positive quantities and transaction-protected logs.
3. Enforce availability on the server, not merely in the UI.
4. Preserve inventory and checkout history across server restarts.
5. Save at least one client preference using JSON.
6. Cache the last successful full inventory and label offline data clearly.
7. Disable offline mutations and refresh after reconnecting.
8. Test rollback, insufficient stock, restart, deletion, malformed cache and parameterized values.
9. Submit source, setup instructions and screenshots of live and offline states.

Challenge: implement a schema migration that adds a location column without losing existing records. `CREATE TABLE IF NOT EXISTS` does not modify an existing schema. Track schema versions and back up before migrating.

## 11. Review questions

- Why is a cache not a database of record?
- What is the difference between an empty cache and a missing cache?
- Why do we bind parameters instead of interpolating SQL?
- What happens when a transaction raises an exception?
- Why must inventory validation occur on the server?
- Where does Python actually execute in your chosen Flet deployment?
- Why is plaintext JSON inappropriate for passwords or tokens?

## 12. Further reading

- [Python sqlite3](https://docs.python.org/3/library/sqlite3.html)
- [Python json](https://docs.python.org/3/library/json.html)
- [SQLite transactions](https://www.sqlite.org/lang_transaction.html)
- [FastAPI](https://fastapi.tiangolo.com/)
- [Flet documentation](https://docs.flet.dev/)

Next: Lesson 15 — Application Architecture. We will consolidate models, repositories, services, state and views into a maintainable project structure.
