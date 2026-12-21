import pytest
from fastapi.testclient import TestClient
from checkout import Stock

@pytest.fixture
def stock():
    return Stock(5)

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('LAB_DB_PATH', str(tmp_path / 'import.sqlite3'))
    from backend.main import create_app
    with TestClient(create_app(tmp_path / 'test.sqlite3')) as c:
        yield c
