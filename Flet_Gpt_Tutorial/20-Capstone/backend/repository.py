from contextlib import closing, contextmanager
import sqlite3
from pathlib import Path
from uuid import uuid4
from .inventory import Device, KINDS

class Repository:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS devices (
                id TEXT PRIMARY KEY, name TEXT NOT NULL CHECK(length(name) BETWEEN 1 AND 40),
                kind TEXT NOT NULL CHECK(kind IN ('Temperature','Humidity','Light','Battery')),
                online INTEGER NOT NULL CHECK(online IN (0,1)))""")

            db.execute("CREATE TABLE IF NOT EXISTS revision (id INTEGER PRIMARY KEY CHECK(id=1), value INTEGER NOT NULL)")
            db.execute("INSERT OR IGNORE INTO revision VALUES (1,0)")
            for operation in ('INSERT', 'UPDATE', 'DELETE'):
                db.execute(f"CREATE TRIGGER IF NOT EXISTS rev_{operation} AFTER {operation} ON devices BEGIN UPDATE revision SET value=value+1 WHERE id=1; END")

    def revision(self):
        with self.transaction() as db:
            return db.execute('SELECT value FROM revision WHERE id=1').fetchone()[0]

    @contextmanager
    def transaction(self):
        with closing(sqlite3.connect(self.path, timeout=5)) as db:
            db.row_factory = sqlite3.Row
            with db:
                yield db

    @staticmethod
    def device(row):
        return Device(row['id'], row['name'], row['kind'], bool(row['online']))

    @staticmethod
    def validate(name, kind, online):
        name = name.strip()
        if not 1 <= len(name) <= 40 or kind not in KINDS or not isinstance(online, bool):
            raise ValueError('Invalid device')
        return name

    def add(self, name, kind, online=True):
        name = self.validate(name, kind, online)
        d = Device(uuid4().hex, name, kind, online)
        with self.transaction() as db:
            db.execute('INSERT INTO devices VALUES (?, ?, ?, ?)', (d.id, d.name, d.kind, d.online))
        return d

    def get(self, key):
        with self.transaction() as db:
            row = db.execute('SELECT * FROM devices WHERE id = ?', (key,)).fetchone()
        if row is None:
            raise KeyError(key)
        return self.device(row)

    def select(self, query='', status='all'):
        with self.transaction() as db:
            rows = db.execute('SELECT * FROM devices').fetchall()
        devices = [self.device(row) for row in rows]
        return sorted((d for d in devices if query.strip().casefold() in f'{d.name} {d.kind}'.casefold()
                       and (status == 'all' or (status == 'online' and d.online) or (status == 'offline' and not d.online))),
                      key=lambda d: (d.name.casefold(), d.id))

    def edit(self, key, name, kind, online):
        name = self.validate(name, kind, online)
        with self.transaction() as db:
            cursor = db.execute('UPDATE devices SET name=?, kind=?, online=? WHERE id=?', (name, kind, online, key))
            if cursor.rowcount == 0:
                raise KeyError(key)
        return Device(key, name, kind, online)

    def remove(self, key):
        with self.transaction() as db:
            if db.execute('DELETE FROM devices WHERE id=?', (key,)).rowcount == 0:
                raise KeyError(key)
