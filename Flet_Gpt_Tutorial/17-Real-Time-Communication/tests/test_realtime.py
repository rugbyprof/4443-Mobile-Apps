import unittest, json
from fastapi.testclient import TestClient
from backend.main import app
from examples.protocol import Latest, backoff

class Tests(unittest.TestCase):
    def test_stream(self):
        with TestClient(app) as c, c.websocket_connect('/ws') as ws:
            self.assertEqual(ws.receive_json()['seq'],1)
    def test_broadcast(self):
        with TestClient(app) as c, c.websocket_connect('/live') as a, c.websocket_connect('/live') as b:
            event = c.post('/publish',json={'sensor':'light','value':123}).json()
            self.assertEqual(a.receive_json(),event)
            self.assertEqual(b.receive_json(),event)
    def test_validation(self):
        with TestClient(app) as c:
            self.assertEqual(c.post('/publish',json={'sensor':'bogus','value':1}).status_code,422)
    def test_duplicates(self):
        state=Latest(); msg={'stream':'a','seq':1,'sensor':'light','value':1,'unit':'lx','timestamp':'2026-01-01T00:00:00+00:00'}
        self.assertTrue(state.accept(json.dumps(msg)))
        self.assertFalse(state.accept(json.dumps(msg)))
        msg['stream']='b'; self.assertTrue(state.accept(json.dumps(msg)))
    def test_invalid(self):
        self.assertFalse(Latest().accept('bad'))
    def test_backoff(self):
        self.assertEqual([backoff(i) for i in range(7)],[1,2,4,8,16,30,30])
