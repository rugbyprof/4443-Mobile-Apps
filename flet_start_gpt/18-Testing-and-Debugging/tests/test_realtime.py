from fastapi.testclient import TestClient
from realtime.server import app

def test_broadcast():
    with TestClient(app) as client:
        with client.websocket_connect('/live') as a, client.websocket_connect('/live') as b:
            event = client.post('/publish', json={'sensor':'light','value':620}).json()
            assert a.receive_json() == event
            assert b.receive_json() == event
