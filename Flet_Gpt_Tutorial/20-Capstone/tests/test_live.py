from fastapi.testclient import TestClient
from lab_monitor.live import live_url

def test_url():
    assert live_url('https://example.org') == 'wss://example.org/live'

def test_committed_revision(tmp_path, monkeypatch):
    monkeypatch.setenv('LAB_DB_PATH', str(tmp_path / 'import.db'))
    from backend.main import create_app
    path = tmp_path / 'test.db'
    with TestClient(create_app(path)) as client:
        with client.websocket_connect('/live') as ws:
            assert ws.receive_json() == {'revision': 0}
            assert client.post('/devices', json={'name':'Lab A','kind':'Light'}).status_code == 201
            assert ws.receive_json() == {'revision': 1}
        assert client.post('/devices', json={'name':'','kind':'Light'}).status_code == 422
    with TestClient(create_app(path)) as client:
        with client.websocket_connect('/live') as ws:
            assert ws.receive_json() == {'revision': 1}
