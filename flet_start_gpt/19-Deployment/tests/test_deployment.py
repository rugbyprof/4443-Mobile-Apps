import sqlite3
import httpx
import pytest
from scripts.backup import backup
from scripts.smoke import smoke

def test_backup(tmp_path):
    src, dst = tmp_path / "source.db", tmp_path / "backup.db"
    with sqlite3.connect(src) as db:
        db.execute("CREATE TABLE sample (n INTEGER)")
        db.execute("INSERT INTO sample VALUES (42)")
    backup(src, dst)
    with sqlite3.connect(dst) as db:
        assert db.execute("SELECT n FROM sample").fetchone() == (42,)
    with pytest.raises(FileExistsError):
        backup(src, dst)

def test_missing_source(tmp_path):
    dst = tmp_path / "backup.db"
    with pytest.raises(sqlite3.OperationalError):
        backup(tmp_path / "missing.db", dst)
    assert not dst.exists()

def test_smoke():
    def handler(request):
        return httpx.Response(200, json={"status":"ok"} if request.url.path == "/health" else [])
    smoke("http://test", httpx.MockTransport(handler))

def test_smoke_failure():
    with pytest.raises(httpx.HTTPStatusError):
        smoke("http://test", httpx.MockTransport(lambda req: httpx.Response(503)))

def test_persistence(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    monkeypatch.setenv("LAB_DB_PATH", str(tmp_path / "import.db"))
    from backend.main import create_app
    path = tmp_path / "server.db"
    with TestClient(create_app(path)) as c:
        response = c.post("/devices", json={"name":"Lab A","kind":"Light"})
        assert response.status_code == 201
        key = response.json()["id"]
    with TestClient(create_app(path)) as c:
        assert c.get(f"/devices/{key}").json()["name"] == "Lab A"
